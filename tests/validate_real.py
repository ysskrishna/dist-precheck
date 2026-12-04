"""Network validation (not part of the unit suite): run the name rules against real PyPI outcomes.
Usage: python tests/validate_real.py   (downloads the simple index once, ~10 MB)"""
import os, re, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import dist_precheck as dp

# Names PyPI refused as "too similar" (from public issues/PRs, Oct-Dec 2026)
REFUSED = {
    "RedStar": "https://github.com/yong5eon/RedStar/issues/62",
    "nexus-sim": "https://github.com/breuerpeter/nexus/issues/296",
    "puremath": "https://github.com/guilhermegor/guilhermegor/pull/7",
    "biop-ai": "https://github.com/pypi/support/issues/13051",
    "gtiv": "https://github.com/pypi/support/issues/13195",
    "causalengine": "https://github.com/pypi/support/issues/12872",
    "xmali": "https://github.com/pypi/support/issues/12772",
    "agentframe": "https://github.com/malcmiller/agentframe/pull/131",
    "agent-tap": "https://github.com/nareshh74/agent-tap/pull/1",
    "openfix": "https://github.com/markusweldon/openfix/pull/12",
    "meli-sdk": "https://github.com/camilordz1/meli-sdk/pull/12",
    "nudi": "https://github.com/standardnormal-ai/nudi/pull/2",
    # added 22 Nov 2026 (refusals reported on 21 Nov)
    "trusted-router": "https://github.com/Lore-Hex/trusted-router-py/pull/34",
    "tokencut-cli": "https://github.com/Masooma-Ali/TokenCut/pull/22",
    # added 23 Nov 2026 (refusals reported on 22 Nov)
    "flmcp": "https://github.com/geezoria/FLStudioMCP/pull/12",
    "flmcp-server": "https://github.com/geezoria/FLStudioMCP/pull/12",
    "membaseai": "https://github.com/membaseai/membase/pull/35",
    "skilldoctor": "https://github.com/Dongdarealest/skilldoctor/pull/13",
    # added 24 Nov 2026 (refusals reported on 23-24 Nov)
    "incur": "https://github.com/wevm/incur/pull/312",
    "fakes3": "https://github.com/AkaraChen/fakes3/pull/17",
    # added 5 Dec 2026 (refusals reported on 1-4 Dec)
    "promptdeck": "https://github.com/JasonKong/promptdeck/issues/7",
    "video-digest": "https://github.com/scotthavird/video-digest/issues/1",
    "lastpng-image-plugin": "https://github.com/pypi/support/issues/13391",
    "exi": "https://github.com/selcuko/exi-gateway/issues/2",
    "incolume.py.utils": "https://github.com/development-incolume/incolume.py.utils/issues/57",
}
# Known limit, reported for honesty: trusted-router-py (deleted, could not be recreated;
# https://github.com/Lore-Hex/trusted-router-py/pull/35) is not "too similar" by Warehouse's
# rule; most likely an admin prohibition, which is not public. Expected: FREE (a miss).
LIMITS = ["trusted-router-py"]
index = dp.load_index(cache_dir=os.environ.get("DPC_CACHE"))
print(f"index: {len(index)} projects")
hit = 0
for name, src in REFUSED.items():
    v, msg = dp.check_name(name, index)
    ok = v in ("TOO_SIMILAR", "TAKEN")
    hit += ok
    print(f"{'PASS' if ok else 'MISS'} {name:<14} {v:<11} {msg[:110]}  [{src}]")
print(f"refused names caught: {hit}/{len(REFUSED)}")
for name in LIMITS:
    print(f"LIMIT {name:<14} {dp.check_name(name, index)[0]} (not checkable: admin-prohibited/deleted names are not public)")

# Newest projects PyPI accepted: none should collide with a *different* existing project.
rss = urllib.request.urlopen(urllib.request.Request("https://pypi.org/rss/packages.xml", headers={"User-Agent": "dist-precheck-validate"}), timeout=30).read().decode()
newest = re.findall(r"<item>\s*<title>(.*?) added to PyPI</title>", rss)
by_ultra = {}
for p in index:
    by_ultra.setdefault(dp.ultranormalize(p), set()).add(dp.normalize(p))
fp = [(n, sorted(by_ultra[dp.ultranormalize(n)] - {dp.normalize(n)})) for n in newest
      if dp.ultranormalize(n) in by_ultra and by_ultra[dp.ultranormalize(n)] - {dp.normalize(n)}]
print(f"newest accepted projects: {len(newest)}; would have been flagged: {len(fp)} {fp[:5]}")
