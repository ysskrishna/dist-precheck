# Changelog

## 0.2.0 (unreleased)
- **Name check for first uploads.** If the project isn't on PyPI yet, dist-precheck applies the same rules Warehouse uses before it creates a project: valid name, not a stdlib module (including dotted submodules like `os.path`), not taken, and not "too similar to an existing project" (Warehouse's `ultranormalize_name`: drop `. _ -`, read `l`/`i` as `1` and `o` as `0`). A `/simple/<name>/` 404 is not enough: `RedStar` was free there and still got `400` because `red-star` exists.
- `dist-precheck name <project>` to check a name before you build anything.
- Free alternatives for a refused/taken name (same rules; `--no-suggest` to disable), also printed in the upload check.
- `--no-name-check` / action input `name-check: false` for offline runs.
- Packaged as `dist_precheck/` with a console script; action passes inputs through env.

## 0.1.0 (unreleased, 19 Nov 2026)
- Archive checks from PyPI's 18 Nov 2026 rules: ZIP data descriptors, trailing/prepended bytes, member comments, duplicate entries, bad names, `linux_x86_64` tags, V7/sparse/vendor-pax tar; WARN for archive comments and GNU tar.
