import io, os, sys, tarfile, zipfile, gzip, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import dist_precheck as dp
T = tempfile.mkdtemp()
def wheel(name="pkg-1.0-py3-none-any.whl", comment=b"", stream=False, trailing=b"", prepend=b"", dup=False, fname="pkg/__init__.py"):
    p = os.path.join(T, name)
    buf = io.BytesIO()
    if stream:
        class NS(io.RawIOBase):
            def writable(self): return True
            def write(self, b): buf.write(b); return len(b)
        z = zipfile.ZipFile(NS(), "w", zipfile.ZIP_DEFLATED)
    else:
        z = zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED)
    if stream:
        with z.open(fname, "w") as f: f.write(b"x = 1\n" * 50)
    else:
        z.writestr(fname, b"x = 1\n" * 50)
    if dup:
        import warnings; warnings.simplefilter("ignore"); z.writestr(fname, b"y = 2\n")
    z.writestr("pkg-1.0.dist-info/METADATA", b"Metadata-Version: 2.1\nName: pkg\nVersion: 1.0\n")
    z.comment = comment; z.close()
    open(p, "wb").write(prepend + buf.getvalue() + trailing); return p
def sdist(fmt=tarfile.PAX_FORMAT, pax=None, v7=False, name="pkg-1.0.tar.gz"):
    p = os.path.join(T, name); raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w", format=fmt) as t:
        data = b"print(1)\n"; ti = tarfile.TarInfo("pkg-1.0/setup.py"); ti.size = len(data)
        if pax: ti.pax_headers = pax
        t.addfile(ti, io.BytesIO(data))
    b = bytearray(raw.getvalue())
    if v7:
        b[257:265] = b"\0" * 8; b[148:156] = b" " * 8
        b[148:156] = ("%06o\0 " % sum(b[0:512])).encode()
    open(p, "wb").write(gzip.compress(bytes(b))); return p
def errs(res): return [m for l, m in res if l == "ERROR"]
def warns(res): return [m for l, m in res if l == "WARN"]
class T_(unittest.TestCase):
    def test_good_wheel(self): self.assertEqual(dp.check_wheel(wheel()), [])
    def test_data_descriptor(self): self.assertTrue(any("data descriptor" in m for m in errs(dp.check_wheel(wheel(stream=True)))))
    def test_archive_comment_warns(self):
        r = dp.check_wheel(wheel(comment=b"built by zipper 1.2")); self.assertEqual(errs(r), []); self.assertTrue(warns(r))
    def test_trailing(self): self.assertTrue(any("trailing" in m for m in errs(dp.check_wheel(wheel(trailing=b"EVIL")))))
    def test_prepended(self): self.assertTrue(errs(dp.check_wheel(wheel(prepend=b"#!/bin/sh\n"))))
    def test_duplicate(self): self.assertTrue(any("duplicate" in m for m in errs(dp.check_wheel(wheel(dup=True)))))
    def test_unprintable(self): self.assertTrue(any("unprintable" in m for m in errs(dp.check_wheel(wheel(fname="pkg/a\tb.py")))))
    def test_linux_tag(self): self.assertTrue(any("platform tag" in m for m in errs(dp.check_wheel(wheel(name="pkg-1.0-cp315-cp315-linux_x86_64.whl")))))
    def test_manylinux_ok(self): self.assertEqual(errs(dp.check_wheel(wheel(name="pkg-1.0-cp315-cp315-manylinux_2_39_x86_64.whl"))), [])
    def test_good_sdist(self): self.assertEqual(dp.check_sdist(sdist()), [])
    def test_gnu_warns(self):
        r = dp.check_sdist(sdist(fmt=tarfile.GNU_FORMAT, name="g.tar.gz")); self.assertEqual(errs(r), []); self.assertTrue(warns(r))
    def test_v7(self): self.assertTrue(any("V7" in m for m in errs(dp.check_sdist(sdist(v7=True, name="v.tar.gz")))))
    def test_vendor_pax(self): self.assertTrue(any("vendor" in m for m in errs(dp.check_sdist(sdist(pax={"LIBARCHIVE.creationtime": "1"}, name="x.tar.gz")))))
    def test_sparse_pax(self): self.assertTrue(any("sparse" in m for m in errs(dp.check_sdist(sdist(pax={"GNU.sparse.major": "1"}, name="s.tar.gz")))))
if __name__ == "__main__": unittest.main(verbosity=1)
