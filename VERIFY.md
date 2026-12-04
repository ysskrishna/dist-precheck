# VERIFY: dist-precheck 0.2.0

Re-tested on my computer on 5 Dec 2026, about 05:00 IST (Python 3.13). Ready to push as github.com/ysskrishna/dist-precheck (a CLI, a PyPI package and a GitHub Action).

## Changed since the 24 Nov draft
- I added 5 real refusals reported on 1–4 Dec to `tests/validate_real.py`:
  - `promptdeck` vs `prompt-deck` ([JasonKong/promptdeck#7](https://github.com/JasonKong/promptdeck/issues/7))
  - `video-digest` vs `videodigest` ([scotthavird/video-digest#1](https://github.com/scotthavird/video-digest/issues/1))
  - `lastpng-image-plugin` vs `LastPNGImagePlugin` ([pypi/support#13391](https://github.com/pypi/support/issues/13391))
  - `exi` ([selcuko/exi-gateway#2](https://github.com/selcuko/exi-gateway/issues/2))
  - `incolume.py.utils` vs `incolumepy.utils` ([incolume.py.utils#57](https://github.com/development-incolume/incolume.py.utils/issues/57))
- New `.github/workflows/test.yml` runs unit tests on Python 3.9 to 3.14 (plus macOS and Windows) and the action test. It also runs the action on its own dists.
- New `.github/workflows/publish.yml` is the same tag-triggered trusted-publishing flow as osc7501 and osc7577 (uv build, PEP 740 attestations, uv publish, changelog-release-action).
- I updated the counts in README and LAUNCH-KIT to 25/25 and 0/40.

## Tested on my computer (all pass)
| Check | Result |
|---|---|
| `python3 -m unittest discover -s tests` | 29/29 pass |
| `python3 tests/validate_real.py` (the live PyPI simple index plus the newest-packages RSS) | 25/25 real refusals flagged TOO_SIMILAR; 0 of the 40 newest accepted projects flagged |
| `python -m build`, then `twine check --strict dist/*` | PASSED for the wheel and the sdist |
| `bash tests/action-test.sh` (action.yml's step, run as the runner would) | 5/5 pass |
| PyPI name `dist-precheck` | free on 5 Dec (returns 404) |

## Not tested
- A real GitHub Actions run, including the new workflows. The Windows and macOS unit-test rows have never run.
- A real PyPI upload.
- Admin-prohibited names (for example `trusted-router-py`) are not public, so they can't be checked. This known miss is stated in the README.

## Your steps (about 25 min)
1. `tar xzf dist-precheck.tar.gz && cd dist-precheck`, then `gh repo create ysskrishna/dist-precheck --public --source . --push`. (3 min)
2. On pypi.org, add a pending trusted publisher: project `dist-precheck`, repo `ysskrishna/dist-precheck`, workflow `publish.yml`, environment `pypi`. In the GitHub repo settings, create the environment `pypi`. (5 min)
3. In the CHANGELOG, set the date on 0.2.0. Then run `git tag v0.2.0 && git push --tags` to publish to PyPI, and `git tag v0 && git push origin v0` for the Action's major tag. (7 min)
4. Optional: list it on GitHub Marketplace from the release page (same flow as changelog-release-action), and use the text in LAUNCH-KIT.md. (10 min)

Nothing was pushed, published or posted.
