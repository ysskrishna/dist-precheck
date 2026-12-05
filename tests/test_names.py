import io, os, sys, tarfile, tempfile, unittest, zipfile
from contextlib import redirect_stdout
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import dist_precheck as dp

INDEX = ["red-star", "pure-math", "biopal", "gtlv", "xmail", "requests", "osc7501", "agent-frame"]

class Ultra(unittest.TestCase):
    def test_matches_warehouse_sql(self):
        # migration d18d443f89f0: drop . _ -, l/L/i/I -> 1, o/O -> 0, lower()
        self.assertEqual(dp.ultranormalize("Red_Star"), "redstar")
        self.assertEqual(dp.ultranormalize("biop-ai"), dp.ultranormalize("biopal"))
        self.assertEqual(dp.ultranormalize("gtiv"), dp.ultranormalize("gtlv"))
        self.assertEqual(dp.ultranormalize("Foo.Bar-0"), "f00bar0")

class CheckName(unittest.TestCase):
    def v(self, n): return dp.check_name(n, INDEX)[0]
    def test_refused_as_similar(self):
        for n in ["RedStar", "puremath", "biop-ai", "gtiv", "xmali", "agentframe"]:
            self.assertEqual(self.v(n), "TOO_SIMILAR", n)
    def test_taken(self):
        self.assertEqual(self.v("Requests"), "TAKEN")
        self.assertEqual(self.v("OSC7501"), "TAKEN")
    def test_free(self):
        self.assertEqual(self.v("dist-precheck"), "FREE")
    def test_invalid(self):
        for n in ["-x", "a b", "x-", "naïve", ""]:
            self.assertEqual(self.v(n), "INVALID", n)
    def test_stdlib(self):
        for n in ["json", "os.path", "OS_Path", "asyncore", "distutils", "email.mime"]:
            self.assertEqual(self.v(n), "STDLIB", n)

class Suggest(unittest.TestCase):
    def test_alternatives_pass_every_rule(self):
        idx = INDEX + ["trustedrouter", "token-cut-cli", "tokencut", "tokencut-py"]
        for n in ["trusted-router", "tokencut-cli", "RedStar", "json"]:
            alts = dp.suggest_names(n, idx)
            self.assertTrue(alts, n)
            for a in alts:
                self.assertEqual(dp.check_name(a, idx)[0], "FREE", (n, a))
    def test_skips_similar_candidates(self):
        idx = ["tokencut", "tokencutpy", "tokencut-kit"]
        alts = dp.suggest_names("tokencut", idx)
        self.assertNotIn("tokencut-py", alts)   # ultranormalizes to existing tokencutpy
        self.assertNotIn("tokencut-kit", alts)  # taken
    def test_cli_prints_alternatives(self):
        buf = io.StringIO()
        with mock.patch.object(dp, "load_index", return_value=INDEX + ["trustedrouter"]), redirect_stdout(buf):
            rc = dp.main(["name", "trusted-router"])
        self.assertEqual(rc, 1)
        self.assertIn("free alternatives", buf.getvalue())
        buf = io.StringIO()
        with mock.patch.object(dp, "load_index", return_value=INDEX + ["trustedrouter"]), redirect_stdout(buf):
            dp.main(["name", "trusted-router", "--no-suggest"])
        self.assertNotIn("free alternatives", buf.getvalue())

def make_wheel(d, name):
    p = os.path.join(d, f"{name.replace('-', '_')}-1.0-py3-none-any.whl")
    with zipfile.ZipFile(p, "w") as z:
        z.writestr(f"{name.replace('-', '_')}/__init__.py", "")
        z.writestr(f"{name.replace('-', '_')}-1.0.dist-info/METADATA", f"Metadata-Version: 2.4\nName: {name}\nVersion: 1.0\n")
    return p

def make_sdist(d, name):
    p = os.path.join(d, f"{name.replace('-', '_')}-1.0.tar.gz")
    with tarfile.open(p, "w:gz", format=tarfile.PAX_FORMAT) as t:
        data = f"Metadata-Version: 2.4\nName: {name}\nVersion: 1.0\n".encode()
        ti = tarfile.TarInfo(f"{name.replace('-', '_')}-1.0/PKG-INFO"); ti.size = len(data)
        t.addfile(ti, io.BytesIO(data))
    return p

class FirstUpload(unittest.TestCase):
    def setUp(self): self.d = tempfile.mkdtemp()
    def run_main(self, files, exists):
        out = io.StringIO()
        with mock.patch.object(dp, "project_exists", return_value=exists), \
             mock.patch.object(dp, "load_index", return_value=INDEX), redirect_stdout(out):
            code = dp.main(files)
        return code, out.getvalue()
    def test_dist_name(self):
        self.assertEqual(dp.dist_name(make_wheel(self.d, "RedStar")), "RedStar")
        self.assertEqual(dp.dist_name(make_sdist(self.d, "RedStar")), "RedStar")
    def test_first_upload_similar_fails(self):
        code, out = self.run_main([make_wheel(self.d, "RedStar"), make_sdist(self.d, "RedStar")], exists=False)
        self.assertEqual(code, 1); self.assertIn("TOO_SIMILAR", out); self.assertIn("red-star", out)
    def test_existing_project_skips_name_check(self):
        code, out = self.run_main([make_wheel(self.d, "RedStar")], exists=True)
        self.assertEqual(code, 0); self.assertIn("not a first upload", out)
    def test_free_name_passes(self):
        code, out = self.run_main([make_wheel(self.d, "dist-precheck")], exists=False)
        self.assertEqual(code, 0); self.assertIn("FREE", out)
    def test_no_name_check_flag(self):
        code, out = self.run_main([make_wheel(self.d, "RedStar"), "--no-name-check"], exists=False)
        self.assertEqual(code, 0); self.assertNotIn("NAME", out)
    def test_help_exits_zero(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(dp.main(["--help"]), 0)
            self.assertEqual(dp.main([]), 2)
        self.assertIn("--no-name-check", out.getvalue())
    def test_offline_warns_not_fails(self):
        out = io.StringIO()
        with mock.patch.object(dp, "project_exists", side_effect=OSError("offline")), redirect_stdout(out):
            code = dp.main([make_wheel(self.d, "RedStar")])
        self.assertEqual(code, 0); self.assertIn("could not reach PyPI", out.getvalue())

if __name__ == "__main__":
    unittest.main()
