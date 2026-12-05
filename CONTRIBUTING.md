# Contributing to dist-precheck

Thank you for your interest in contributing to `dist-precheck`! This document provides guidelines and instructions for contributing.

## Getting Started

### Prerequisites

- Python 3.11 or higher
- [uv](https://github.com/astral-sh/uv)

### Setting Up the Development Environment

1. **Clone the repository**:
   ```bash
   git clone https://github.com/ysskrishna/dist-precheck.git
   cd dist-precheck
   ```

2. **Install dependencies**:
   ```bash
   uv sync --locked --dev
   ```

3. **Verify the setup**:
   ```bash
   uv run pytest
   ```

## Development Workflow

### Running Tests

Run the test suite to ensure everything works:

```bash
uv run pytest
```

Run a specific test file:

```bash
uv run pytest tests/test_names.py
```

### Code Style

- Follow [PEP 8](https://pep8.org/) style guidelines
- Keep the package on the Python standard library only (no runtime dependencies) and working on Python 3.9
- Keep functions simple and focused
- Add docstrings to all public functions

### Changing a check

Every check lives in `dist_precheck/__init__.py`: `check_wheel()` and `check_sdist()` for archives, `check_name()` and `suggest_names()` for names. The action in `action.yml` only calls the CLI.

1. Add a failing test in `tests/` for the archive or the name
2. Change the check
3. Run `uv run pytest`
4. If you touched `action.yml`, build the package with `uv build` and run `bash tests/action-test.sh` (it needs network for the name check)
5. Open a pull request into `main`

`python tests/validate_real.py` checks the name rules against names PyPI really refused. It downloads the PyPI simple index (about 10 MB) and is not part of the unit tests.

## Submitting Changes

### Pull Request Process

1. **Create a branch**:
   ```bash
   git checkout -b feature/your-feature-name
   # or
   git checkout -b fix/your-fix-name
   ```

2. **Make your changes**:
   - Write your code
   - Add tests for new functionality
   - Ensure all tests pass
   - Update documentation if needed

3. **Commit your changes**:
   ```bash
   git add .
   git commit -m "Description of your changes"
   ```

   Use clear, descriptive commit messages. Follow the format:
   - `feat: add new feature`
   - `fix: fix bug description`
   - `docs: update documentation`
   - `test: add tests for feature`
   - `refactor: improve code structure`

4. **Push to your fork**:
   ```bash
   git push origin feature/your-feature-name
   ```

5. **Create a Pull Request** into `main`:
   - Go to the repository on GitHub
   - Click "New Pull Request"
   - Select your branch
   - Fill out the PR description with:
     - Description of changes
     - Related issues (if any)
     - Testing instructions

### Pull Request Guidelines

- Keep PRs focused on a single feature or fix
- Ensure all tests pass
- Update documentation if you're adding new features
- Write clear commit messages
- Reference any related issues

## Reporting Issues

When reporting issues, please include:

- Python version
- Package version
- Operating system and version
- Steps to reproduce
- Expected behavior
- Actual behavior
- Any relevant error messages or stack traces

## Code of Conduct

- Be respectful and considerate
- Welcome newcomers and help them learn
- Focus on constructive feedback
- Be open to feedback and suggestions

## Questions?

If you have questions about contributing, feel free to:

- Open an issue on GitHub
- Check existing issues and discussions

Thank you for contributing to `dist-precheck`!
