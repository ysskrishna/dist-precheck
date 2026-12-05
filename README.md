# dist-precheck


[![Python Version](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](https://github.com/ysskrishna/dist-precheck/blob/main/LICENSE)
[![Tests](https://github.com/ysskrishna/dist-precheck/actions/workflows/test.yml/badge.svg)](https://github.com/ysskrishna/dist-precheck/actions/workflows/test.yml)
[![GitHub Marketplace](https://img.shields.io/badge/Marketplace-PyPI%20dist%20precheck-blue?logo=github)](https://github.com/marketplace/actions/pypi-dist-precheck)
[![PyPI](https://img.shields.io/pypi/v/dist-precheck)](https://pypi.org/project/dist-precheck/)
[![PyPI Downloads](https://static.pepy.tech/personalized-badge/dist-precheck?period=total&units=INTERNATIONAL_SYSTEM&left_color=GREY&right_color=BLUE&left_text=downloads)](https://pepy.tech/projects/dist-precheck)
[![Author site](https://img.shields.io/badge/author-ysskrishna.space-informational)](https://ysskrishna.space)
[![Context7](https://img.shields.io/badge/Context7-docs-18181B)](https://context7.com/ysskrishna/dist-precheck)
[![Ask DeepWiki](https://img.shields.io/badge/DeepWiki-ask-18181B)](https://deepwiki.com/ysskrishna/dist-precheck)

Fail a Python release before upload when PyPI would reject it.

## Features

- **Name check for first uploads**: PyPI's own rules for a new project (valid name, not a stdlib module, not taken, not "too similar to an existing project"), run locally
- **Free alternatives**: a refused or taken name comes with up to five names that pass the same rules
- **Archive checks**: the wheel and sdist problems PyPI started rejecting on 18 Nov 2026 (ZIP data descriptors, `linux_x86_64` tags, V7 and sparse tar members, and more)
- **CLI and GitHub Action**: run it on your machine or as the step before `pypa/gh-action-pypi-publish`
- **Zero dependencies**: only the Python standard library, Python 3.9+
- **Offline mode**: `--no-name-check` runs the archive checks without network access

## Why dist-precheck?

A 404 from `pypi.org/simple/<name>/` does not mean PyPI will let you register the name. PyPI also refuses stdlib module names and any name that is "too similar to an existing project", and you only find out with a `400` at upload time. `RedStar` was free on the simple index and still got refused, because `red-star` exists.

The similarity rule is Warehouse's `ultranormalize_name`: drop `.`, `_` and `-`, read `l` and `i` as `1` and `o` as `0`, lowercase, then compare against every project on PyPI. dist-precheck downloads the PEP 691 simple index once a day (about 10 MB) and runs the same comparison locally.

`twine check` validates metadata only. PyPI has been tightening what it accepts in the archive itself ([blog, 18 Nov 2026](https://blog.pypi.org/posts/2026-11-18-stricter-checks-for-uploaded-sdists/), [docs.pypi.org/archives](https://docs.pypi.org/archives/)), and dist-precheck checks those rules too.

Checked against 25 names PyPI really refused in Oct to Dec 2026 (25 of 25 flagged) and the 40 newest accepted projects on 5 Dec 2026 (0 flagged). See `tests/validate_real.py`.

## Installation

```bash
pip install dist-precheck
```

Or run it without installing:

```bash
pipx run dist-precheck --help
```

## Usage Examples

### Check a name before you build

```bash
dist-precheck name RedStar puremath json dist-precheck
```

```
TOO_SIMILAR PyPI will refuse 'RedStar' as too similar to existing 'red-star' (same name once . _ - are dropped, l/i read as 1 and o as 0). Pick another name, or ask in pypi/support for a name-similarity review
            free alternatives (same rules): redstar-py, redstar-kit, redstar-tool, redstar-lib, redstar-sdk
TOO_SIMILAR PyPI will refuse 'puremath' as too similar to existing 'pure-math' (same name once . _ - are dropped, l/i read as 1 and o as 0). Pick another name, or ask in pypi/support for a name-similarity review
            free alternatives (same rules): puremath-py, puremath-kit, puremath-tool, puremath-lib, puremath-sdk
STDLIB      'json' matches a Python standard-library module; PyPI refuses it
            free alternatives (same rules): json-sdk, json-core, json-dev, json-hq
FREE        'dist-precheck' is free and passes PyPI's public name rules (admin-prohibited names can't be checked)
```

The exit code is 1 when any name would be refused. Add `--no-suggest` to skip the alternatives.

### Check built distributions

```bash
python -m build
dist-precheck dist/*
```

```
OK   dist_precheck-1.0.1-py3-none-any.whl
OK   dist_precheck-1.0.1.tar.gz
NAME dist-precheck: FREE 'dist-precheck' is free and passes PyPI's public name rules (admin-prohibited names can't be checked)
```

Each file gets `OK` or `FAIL` with its problems listed. The name check runs only when the project is not on PyPI yet. Add `--no-name-check` to skip it and stay offline.

## Use as a GitHub Action

Also listed on the [GitHub Marketplace](https://github.com/marketplace/actions/pypi-dist-precheck). Add the action between the build step and the publish step:

```yaml
jobs:
  release:
    runs-on: ubuntu-latest
    environment: pypi
    permissions:
      id-token: write
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with:
          python-version: "3.13"
      - run: python -m pip install build && python -m build
      - uses: ysskrishna/dist-precheck@v1
      - uses: pypa/gh-action-pypi-publish@release/v1
```

The step fails, and the upload never runs, when PyPI would reject a file or the name.

| Input | Default | Description |
|-------|---------|-------------|
| `path` | `dist` | Directory with the built `.whl` and `.tar.gz` files |
| `name-check` | `true` | On a first upload, check the project name against PyPI's rules. Set `false` on runners without network access |

The action runs with the runner's `python3` (3.9 or newer) and installs nothing.

## What it checks

| Check | Level |
|---|---|
| First upload: invalid name, stdlib module name, taken, too similar to an existing project | ERROR |
| ZIP data descriptors (`400 ... ZIP contains a data descriptor`) | ERROR |
| Trailing or prepended bytes, member comments, duplicate entries, non-UTF-8 or control-character names, central-directory gaps | ERROR |
| `linux_x86_64`-style platform tags (`400 ... unsupported platform tag`) | ERROR |
| V7 tar headers, GNU and pax sparse members, pax vendor extensions (`SCHILY.*`, `LIBARCHIVE.*`) | ERROR |
| Archive-level ZIP comment, GNU-format tarball | WARN (PyPI says it will reject these next) |

If the project already exists on PyPI, the name check is skipped: dist-precheck cannot tell whether you own it, and an upload to someone else's project fails with 403 anyway. Admin-prohibited names are not public, so they cannot be checked. That includes some deleted names.

## CLI Reference

| Command | Description |
|---------|-------------|
| `dist-precheck <files>...` | Check wheels and sdists, then the project name on a first upload. Exit 1 on any ERROR. |
| `dist-precheck <files>... --no-name-check` | Archive checks only. No network access. |
| `dist-precheck name <project>...` | Check one or more names against PyPI's rules. Exit 1 if any would be refused. |
| `dist-precheck name <project>... --no-suggest` | Same, without free alternatives. |
| `dist-precheck --help` / `--version` | Print usage or the version. |

The simple index is cached for a day in `$XDG_CACHE_HOME/dist-precheck` (default `~/.cache/dist-precheck`).

## Learn More

- [PyPI blog: Stricter checks for uploaded distributions (18 Nov 2026)](https://blog.pypi.org/posts/2026-11-18-stricter-checks-for-uploaded-sdists/)
- [PyPI docs: archive requirements](https://docs.pypi.org/archives/)
- [Warehouse project name checks](https://github.com/pypi/warehouse/blob/main/warehouse/packaging/services.py)
- [PEP 691: JSON-based Simple API](https://peps.python.org/pep-0691/)

## Acknowledgments

- [stdlib-list](https://github.com/pypi/stdlib-list) (MIT), the source of the stdlib name list, the same one Warehouse uses
- [Warehouse](https://github.com/pypi/warehouse), for the name rules this tool mirrors

## Contributing

We welcome contributions! Please see our [Contributing Guide](https://github.com/ysskrishna/dist-precheck/blob/main/CONTRIBUTING.md) for details.

## Built and maintained by

dist-precheck is built and maintained by:

| | Name | GitHub | Role |
|---|------|--------|------|
| <img src="https://github.com/ysskrishna.png?size=120" width="60" height="60" alt="Y. Siva Sai Krishna"> | **Y. Siva Sai Krishna** | [@ysskrishna](https://github.com/ysskrishna) | Creator |

## Changelog

See [CHANGELOG](CHANGELOG.md) for release history.

## Support

If you find this tool helpful:

- ⭐ Star the repository
- 🐛 [Report issues](https://github.com/ysskrishna/dist-precheck/issues)
- 🔀 Submit pull requests
- 💝 [Sponsor on GitHub](https://github.com/sponsors/ysskrishna)

## License

MIT © [Y. Siva Sai Krishna](https://github.com/ysskrishna) - see [LICENSE](LICENSE) for details.

---

<p align="left">
  <a href="https://github.com/ysskrishna">Author's GitHub</a> •
  <a href="https://linkedin.com/in/ysskrishna">Author's LinkedIn</a> •
  <a href="https://ysskrishna.space">Author's site</a> •
  <a href="https://pypi.org/project/dist-precheck/">Package on PyPI</a> •
  <a href="https://github.com/ysskrishna/dist-precheck/issues">Report Issues</a>
</p>
