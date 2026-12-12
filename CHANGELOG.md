# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.2] - 2026-12-13

### Changed

- Use the Title Case product name in the Action and package listings

## [1.0.1] - 2026-12-05

### Changed

- Shortened the Action description so it meets GitHub Marketplace limits

## [1.0.0] - 2026-12-05

### Added

- Name check for first uploads. When the project is not on PyPI yet, dist-precheck applies the rules PyPI uses before it creates a project: a valid name, not a stdlib module (including dotted submodules such as `os.path`), not taken, and not "too similar to an existing project" (drop `.`, `_` and `-`, read `l` and `i` as `1` and `o` as `0`)
- `dist-precheck name <project>` checks a name before you build anything
- Free alternatives for a refused or taken name, checked with the same rules. `--no-suggest` turns them off
- `--no-name-check` and the action input `name-check: false` for offline runs
- Archive checks from PyPI's 18 Nov 2026 rules: ZIP data descriptors, trailing or prepended bytes, member comments, duplicate entries, bad file names, `linux_x86_64` tags, and V7, sparse or vendor-pax tar members. Archive-level ZIP comments and GNU tarballs are warnings
- GitHub Action (`ysskrishna/dist-precheck@v1`) with `path` and `name-check` inputs
- `--help` and `--version`
- Zero runtime dependencies
- Python 3.9+

[1.0.2]: https://github.com/ysskrishna/dist-precheck/releases/tag/v1.0.2
[1.0.1]: https://github.com/ysskrishna/dist-precheck/releases/tag/v1.0.1
[1.0.0]: https://github.com/ysskrishna/dist-precheck/releases/tag/v1.0.0
