# dist-precheck

Fail a Python release **before** `twine upload` / `pypa/gh-action-pypi-publish` runs, when PyPI would reject it. Two kinds of rejection it catches:

1. **The name, on a first upload.** PyPI refuses a new project whose name is a stdlib module or is "too similar to an existing project". Checking that `pypi.org/simple/<name>/` returns 404 is not enough:

   ```
   $ dist-precheck name RedStar puremath biop-ai dist-precheck
   TOO_SIMILAR PyPI will refuse 'RedStar' as too similar to existing 'red-star' ...
   TOO_SIMILAR PyPI will refuse 'puremath' as too similar to existing 'pure-math' ...
   TOO_SIMILAR PyPI will refuse 'biop-ai' as too similar to existing 'biopal' ...
   FREE        'dist-precheck' is free and passes PyPI's public name rules
   ```

   For a refused or taken name it also prints up to five alternatives that pass the same rules (`--no-suggest` to turn that off), so you don't have to guess-and-retry the way [TokenCut](https://github.com/Masooma-Ali/TokenCut/pull/22) did ("`tokencut` and `tokencut-cli` were taken / too similar").

   The rule is Warehouse's `ultranormalize_name`: drop `.`, `_` and `-`, read `l`/`i` as `1` and `o` as `0`, lowercase, then compare against every project on PyPI. dist-precheck downloads the PEP 691 simple index once a day (~10 MB) and runs the same comparison locally.

2. **The archive.** PyPI has been tightening what it accepts ([blog, 18 Nov 2026](https://blog.pypi.org/posts/2026-11-18-stricter-checks-for-uploaded-sdists/), [docs.pypi.org/archives](https://docs.pypi.org/archives/)), and `twine check` validates metadata only.

| Check | Level |
|---|---|
| First upload: invalid name, stdlib module name, taken, too similar to an existing project | ERROR |
| ZIP data descriptors (`400 … ZIP contains a data descriptor`) | ERROR |
| Trailing / prepended bytes, member comments, duplicate entries, non-UTF-8 or control-char names, central-directory gaps | ERROR |
| `linux_x86_64`-style platform tags (`400 … unsupported platform tag`) | ERROR |
| V7 tar headers, GNU/pax sparse members, pax vendor extensions (`SCHILY.*`, `LIBARCHIVE.*`) | ERROR |
| Archive-level ZIP comment, GNU-format tarball | WARN (PyPI says it will reject these next) |

## Use

```bash
pipx run dist-precheck name my-new-package      # before you even build
pipx run dist-precheck dist/*                    # after python -m build
```

GitHub Actions:

```yaml
- uses: actions/setup-python@v5
- run: python -m pip install build && python -m build
- uses: ysskrishna/dist-precheck@v0
- uses: pypa/gh-action-pypi-publish@release/v1
```

Inputs: `path` (default `dist`), `name-check` (default `true`; set `false` for offline runners).

Checked against 25 names PyPI really refused in Oct–Dec 2026 (25/25 flagged, including `membaseai`, refused even though its owners also own `membase-ai`) and the newest accepted projects (0 false alarms in 40 on 5 Dec); see `tests/validate_real.py`.

If the project already exists on PyPI, the name check is skipped (it can't tell whether you own it; uploading to someone else's project fails with 403 anyway). Admin-prohibited names aren't public, so they can't be checked; that includes some deleted names (e.g. [trusted-router-py](https://github.com/Lore-Hex/trusted-router-py/pull/35) couldn't be recreated even though it passes the public rules).

Stdlib only, Python 3.9+. MIT. The stdlib name list is generated from [stdlib-list](https://github.com/pypi/stdlib-list) (MIT), the same source Warehouse uses.
