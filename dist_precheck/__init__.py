#!/usr/bin/env python3
"""dist-precheck: catch the archive problems PyPI rejects *before* you upload.

Stdlib only.
Usage: dist-precheck dist/*            archive checks + first-upload name check (exit 1 on any ERROR)
       dist-precheck name <project>    is this name free *and allowed* on PyPI?
Rules follow https://docs.pypi.org/archives/ and the PyPI blog post of 2026-11-18
("Stricter checks for uploaded distributions on PyPI"). WARN = allowed today but
PyPI has said it will reject it later (GNU tarballs, any ZIP archive comment).
"""
import email.parser, gzip, io, json, os, re, struct, sys, tarfile, time, unicodedata, urllib.error, urllib.request, zipfile

UNSUPPORTED_PLATFORM = re.compile(r"^linux_(x86_64|i686|aarch64|armv7l|ppc64le|s390x|riscv64)$")
VENDOR_PAX = re.compile(r"^[A-Z][A-Z0-9]*\.")  # e.g. SCHILY., LIBARCHIVE., GNU.
STD_PAX = {"atime","charset","comment","gid","gname","hdrcharset","linkpath","mtime","path","size","uid","uname","ctime"}

def unprintable(name):
    # docs.pypi.org/archives says 0x00-0x20 and 0x7F, but PyPI accepts spaces in practice
    # (setuptools 84.2.1's wheel has 'launcher manifest.xml'), so space is allowed here.
    return any((ord(c) < 0x20) or ord(c) == 0x7F for c in name)

def check_wheel(path):
    out = []
    data = open(path, "rb").read()
    eocd = data.rfind(b"PK\x05\x06")
    if eocd < 0:
        return [("ERROR", "not a ZIP archive (no end-of-central-directory record)")]
    if data.count(b"PK\x05\x06") > 1 and data.find(b"PK\x05\x06") != eocd:
        out.append(("ERROR", "more than one end-of-central-directory record"))
    (_, disk, cd_disk, n_disk, n_total, cd_size, cd_off, clen) = struct.unpack("<IHHHHIIH", data[eocd:eocd+22])
    comment = data[eocd+22:eocd+22+clen]
    if disk or cd_disk or n_disk != n_total:
        out.append(("ERROR", "multi-disk ZIP"))
    if eocd + 22 + clen != len(data):
        out.append(("ERROR", f"{len(data)-(eocd+22+clen)} bytes of trailing data after the ZIP"))
    if clen:
        out.append(("WARN", f"archive-level ZIP comment ({clen} bytes); PyPI says it will reject all ZIP comments"))
    if cd_off + cd_size != eocd:
        out.append(("ERROR", "central directory size/offset does not line up with its end record"))
    names, p, ranges = {}, cd_off, []
    for _ in range(n_total):
        if data[p:p+4] != b"PK\x01\x02":
            out.append(("ERROR", "malformed central directory entry")); break
        (flags, csize, lho, nlen, xlen, mclen) = (struct.unpack("<H", data[p+8:p+10])[0], struct.unpack("<I", data[p+20:p+24])[0],
            struct.unpack("<I", data[p+42:p+46])[0], *struct.unpack("<HHH", data[p+28:p+34]))
        raw = data[p+46:p+46+nlen]
        try:
            name = raw.decode("utf-8")
        except UnicodeDecodeError:
            name = raw.decode("cp437"); out.append(("ERROR", f"filename is not UTF-8: {name!r}"))
        if unprintable(name):
            out.append(("ERROR", f"unprintable character in filename {name!r}"))
        if name in names:
            out.append(("ERROR", f"duplicate entry {name!r}"))
        names[name] = 1
        if mclen:
            out.append(("ERROR", f"member comment on {name!r}"))
        if flags & 0x08:
            out.append(("ERROR", f"{name!r} uses a data descriptor (PyPI: 'ZIP contains a data descriptor')"))
        if data[lho:lho+4] != b"PK\x03\x04":
            out.append(("ERROR", f"central directory points to no local header for {name!r}"))
        else:
            lflags = struct.unpack("<H", data[lho+6:lho+8])[0]
            lnlen, lxlen = struct.unpack("<HH", data[lho+26:lho+30])
            if lflags & 0x08 and not flags & 0x08:
                out.append(("ERROR", f"{name!r} local header uses a data descriptor"))
            end = lho + 30 + lnlen + lxlen + csize + (16 if lflags & 0x08 else 0)
            ranges.append((lho, end))
        p += 46 + nlen + xlen + mclen
    ranges.sort()
    if ranges and ranges[0][0] != 0:
        out.append(("ERROR", f"{ranges[0][0]} bytes of prepended data before the first entry"))
    pos = 0
    for a, b in ranges:
        if a > pos:
            out.append(("ERROR", f"{a-pos} unreferenced bytes at offset {pos} (file missing from central directory?)"))
        pos = max(pos, b)
    if ranges and pos < cd_off:
        out.append(("ERROR", f"{cd_off-pos} unreferenced bytes before the central directory"))
    m = re.match(r"^(?P<n>.+?)-(?P<v>[^-]+)(-\d[^-]*)?-(?P<py>[^-]+)-(?P<abi>[^-]+)-(?P<plat>[^-]+)\.whl$", os.path.basename(path))
    if not m:
        out.append(("ERROR", "wheel filename does not follow name-version-py-abi-platform.whl"))
    else:
        for plat in m["plat"].split("."):
            if UNSUPPORTED_PLATFORM.match(plat):
                out.append(("ERROR", f"platform tag {plat!r} is rejected by PyPI; use manylinux/musllinux (auditwheel repair)"))
    return out

def check_sdist(path):
    out = []
    raw = open(path, "rb").read()
    try:
        tar = gzip.decompress(raw)
    except Exception as e:
        return [("ERROR", f"not a gzip file: {e}")]
    off, kinds = 0, set()
    while off + 512 <= len(tar):
        h = tar[off:off+512]
        if h == b"\0" * 512:
            break
        magic, typ = h[257:265], h[156:157]
        name = h[0:100].split(b"\0")[0]
        size = int((h[124:136].split(b"\0")[0].strip() or b"0"), 8) if h[124] < 0x80 else int.from_bytes(h[125:136], "big")
        if magic == b"ustar\x0000": kinds.add("ustar")
        elif magic == b"ustar  \x00": kinds.add("gnu")
        else: kinds.add("v7")
        if typ in (b"L", b"K"): out.append(("WARN", f"GNU long-name header ({typ.decode()}) for {name[:60]!r}"))
        if typ == b"S": out.append(("ERROR", f"GNU sparse member {name[:60]!r}"))
        if typ in (b"x", b"g"):
            body = tar[off+512:off+512+size].decode("utf-8", "replace")
            for line in body.splitlines():
                m = re.match(r"^\d+ ([^=]+)=", line)
                if not m: continue
                k = m.group(1)
                if k.startswith("GNU.sparse"): out.append(("ERROR", f"pax sparse member key {k!r}"))
                elif VENDOR_PAX.match(k): out.append(("ERROR", f"pax vendor extension {k!r} (e.g. macOS bsdtar xattrs; set COPYFILE_DISABLE=1 / use a build backend)"))
        try:
            name.decode("utf-8")
        except UnicodeDecodeError:
            out.append(("ERROR", f"member name is not UTF-8: {name[:60]!r}"))
        off += 512 + ((size + 511) // 512) * 512
    if "v7" in kinds: out.append(("ERROR", "V7-format tar headers (PyPI rejects these since Nov 2026)"))
    if "gnu" in kinds: out.append(("WARN", "GNU-format tar (allowed today; PyPI plans to reject, see pypi/warehouse#21012). Use tar --format=pax or a build backend"))
    return out

__version__ = "1.0.0"

# ---------------------------------------------------------------- name checks
# Mirrors pypi/warehouse ProjectService.check_project_name (warehouse/packaging/services.py):
# 1) PROJECT_NAME_RE  2) stdlib module names  3) existing project (PEP 503 normalized)
# 4) admin-prohibited names (not public, can't be checked)  5) "too similar": ultranormalize_name()
# equal to an existing project's (migration d18d443f89f0: drop . _ -, l/L/i/I -> 1, o/O -> 0, lower).
PROJECT_NAME_RE = re.compile(r"^([A-Z0-9]|[A-Z0-9][A-Z0-9._-]*[A-Z0-9])\Z", re.IGNORECASE | re.ASCII)
SIMPLE_URL = "https://pypi.org/simple/"

def normalize(name):
    return re.sub(r"[-_.]+", "-", name).lower()

def ultranormalize(name):
    s = re.sub(r"[._-]", "", name)
    s = re.sub(r"[lLiI]", "1", s)
    s = re.sub(r"[oO]", "0", s)
    return s.lower()

_STDLIB_CACHE = None

def _stdlib_names():
    """Canonical names Warehouse blocks as stdlib modules (vendored list, see stdlib_prohibited.txt)."""
    global _STDLIB_CACHE
    if _STDLIB_CACHE is None:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stdlib_prohibited.txt")
        with open(path, encoding="utf-8") as f:
            _STDLIB_CACHE = {l.strip() for l in f if l.strip() and not l.startswith("#")}
        _STDLIB_CACHE |= {normalize(n) for n in getattr(sys, "stdlib_module_names", ())}
    return _STDLIB_CACHE

def load_index(cache_dir=None, max_age=86400, url=SIMPLE_URL):
    """All project names on PyPI (PEP 691 JSON simple index, ~10 MB gzip), cached for a day."""
    cache_dir = cache_dir or os.path.join(os.environ.get("XDG_CACHE_HOME", os.path.expanduser("~/.cache")), "dist-precheck")
    path = os.path.join(cache_dir, "simple-index.json")
    if os.path.exists(path) and time.time() - os.path.getmtime(path) < max_age:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.pypi.simple.v1+json",
                                               "Accept-Encoding": "gzip", "User-Agent": f"dist-precheck/{__version__}"})
    with urllib.request.urlopen(req, timeout=120) as r:
        raw = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            raw = gzip.decompress(raw)
    names = [p["name"] for p in json.loads(raw)["projects"]]
    os.makedirs(cache_dir, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(names, f)
    os.replace(tmp, path)
    return names

def check_name(name, index):
    """Return (verdict, message). verdict: TAKEN (exists; fine if it's yours), FREE, or one of the rejections."""
    if not PROJECT_NAME_RE.match(name):
        return "INVALID", f"{name!r} is not a valid project name (letters, digits, . _ -; must start and end with a letter or digit)"
    n = normalize(name)
    if n in _stdlib_names():
        return "STDLIB", f"{name!r} matches a Python standard-library module; PyPI refuses it"
    by_norm = {}
    by_ultra = {}
    for p in index:
        by_norm.setdefault(normalize(p), p)
        by_ultra.setdefault(ultranormalize(p), []).append(p)
    if n in by_norm:
        return "TAKEN", f"{by_norm[n]!r} already exists on PyPI (fine if it is your project)"
    similar = by_ultra.get(ultranormalize(name), [])
    if similar:
        return "TOO_SIMILAR", (f"PyPI will refuse {name!r} as too similar to existing {', '.join(repr(s) for s in similar[:5])} "
                               f"(same name once . _ - are dropped, l/i read as 1 and o as 0). Pick another name, "
                               f"or ask in pypi/support for a name-similarity review")
    return "FREE", f"{name!r} is free and passes PyPI's public name rules (admin-prohibited names can't be checked)"

SUFFIXES = ("py", "kit", "tool", "lib", "sdk", "cli", "core", "io", "dev", "hq")

def suggest_names(name, index, limit=5):
    """Free alternatives for a refused or taken name, checked with the same rules as check_name."""
    norms = {normalize(p) for p in index}
    ultras = {ultranormalize(p) for p in index}
    stdlib = _stdlib_names()
    base = normalize(name)
    cands = [f"{base}-{s}" for s in SUFFIXES] + [f"py-{base}", f"{base}2", f"{base}-ai"]
    out = []
    for c in cands:
        if (PROJECT_NAME_RE.match(c) and c not in stdlib and c not in norms
                and ultranormalize(c) not in ultras and c not in out):
            out.append(c)
        if len(out) >= limit:
            break
    return out

def dist_name(path):
    """Project name from a wheel's METADATA or an sdist's PKG-INFO."""
    try:
        if path.endswith(".whl"):
            with zipfile.ZipFile(path) as z:
                meta = next(m for m in z.namelist() if m.count("/") == 1 and m.endswith(".dist-info/METADATA"))
                text = z.read(meta).decode("utf-8", "replace")
        else:
            with tarfile.open(path) as t:
                m = next(m for m in t.getmembers() if m.name.count("/") == 1 and m.name.endswith("/PKG-INFO"))
                text = t.extractfile(m).read().decode("utf-8", "replace")
        return email.parser.Parser().parsestr(text, headersonly=True).get("Name")
    except Exception:
        return None

def project_exists(name, url=SIMPLE_URL):
    req = urllib.request.Request(url + normalize(name) + "/", headers={"Accept": "application/vnd.pypi.simple.v1+json",
                                                                         "User-Agent": f"dist-precheck/{__version__}"})
    try:
        with urllib.request.urlopen(req, timeout=30):
            return True
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return False
        raise

USAGE = """usage: dist-precheck <dist files>... [--no-name-check]
       dist-precheck name <project>... [--no-suggest]
       dist-precheck --version

Check built wheels and sdists against PyPI's upload rules, and on a first upload
check the project name. Exit 1 if PyPI would reject anything.

  --no-name-check  skip the first-upload name check (no network needed)
  --no-suggest     with 'name', do not print free alternative names"""

def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["--version"]:
        print(__version__); return 0
    if argv[:1] in (["-h"], ["--help"]):
        print(USAGE); return 0
    if argv[:1] == ["name"]:
        if len(argv) < 2:
            print("usage: dist-precheck name <project> [<project>...] [--no-suggest]"); return 2
        index = load_index()
        bad = 0
        for nm in [a for a in argv[1:] if not a.startswith("--")]:
            verdict, msg = check_name(nm, index)
            bad += verdict not in ("FREE", "TAKEN")
            print(f"{verdict:<11} {msg}")
            if verdict in ("TOO_SIMILAR", "TAKEN", "STDLIB") and "--no-suggest" not in argv:
                alts = suggest_names(nm, index)
                if alts:
                    print(f"{'':<11} free alternatives (same rules): {', '.join(alts)}")
        return 1 if bad else 0
    skip_name = "--no-name-check" in argv
    files = [f for f in argv if f.endswith((".whl", ".tar.gz"))]
    if not files:
        print(USAGE); return 2
    errors = 0
    for f in files:
        res = check_wheel(f) if f.endswith(".whl") else check_sdist(f)
        e = sum(1 for lvl, _ in res if lvl == "ERROR")
        errors += e
        print(f"{'FAIL' if e else 'OK  '} {os.path.basename(f)}")
        for lvl, msg in res:
            print(f"     {lvl}: {msg}")
    if not skip_name:
        names = sorted({n for n in (dist_name(f) for f in files) if n})
        for nm in names:
            try:
                if project_exists(nm):
                    print(f"NAME {nm}: already on PyPI, so this is not a first upload (name check skipped)")
                    continue
                verdict, msg = check_name(nm, load_index())
            except (urllib.error.URLError, OSError) as ex:
                print(f"NAME {nm}: WARN could not reach PyPI ({ex}); name not checked"); continue
            print(f"NAME {nm}: {verdict} {msg}")
            if verdict not in ("FREE", "TAKEN"):
                errors += 1
                alts = suggest_names(nm, load_index())
                if alts:
                    print(f"NAME {nm}: free alternatives (same rules): {', '.join(alts)}")
    return 1 if errors else 0

