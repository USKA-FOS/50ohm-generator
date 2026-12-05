# Development and testing

Use Python 3.14 and install the locked development dependencies from the
repository root:

```bash
uv sync --locked
```

## Python checks

```bash
uv run --locked python -m pytest -q
uv run --locked ruff check
uv run --locked ruff format --check
```

The suite covers DARCdown rendering, question/catalog compatibility,
quotations, protected spacing, course navigation and badges, external course
titles, release controls, language-specific review URLs and generated assets.
Tests use explicit fixtures and do not require a production content checkout
or deployment credentials. Three inherited tests are explicitly skipped with
`Requires special files`; they depend on external acceptance inputs.

Code-quality settings are in `pyproject.toml`. Follow existing conventions and
inspect formatter diffs before applying changes. Keep unrelated formatting
out of functional patches.

Ruff lint runs on all Python sources. The formatter excludes six existing
modules listed in `pyproject.toml` so it does not impose a different layout.
Narrow per-file exceptions preserve their established long-line and import
layout; other lint rules remain enabled. The formatter preserves quotation
style in the files it checks.

## JavaScript checks

With Node.js installed:

```bash
node --test test/language-switch.test.cjs test/latex-unit-macros.test.cjs
```

These use built-in Node modules and the bundled KaTeX assets; no npm install
or browser is required. They check language-link navigation and scroll
restoration, plus quantity and unit macros. Node.js is not a site runtime
or Python build dependency.

## Site and service verification

Unit tests do not replace a build with the intended content and resources.
After a successful build, preview it over HTTP and check representative course
pages, questions, slides, search and language switching. The filename must
exist in every published language for a language link to work.

Review authentication, reservations, the widget-provided server URL, reference
worktrees and GitHub Issue forms require separate integration checks against
the configured services. Do not create Issues or change review state as part
of unattended unit tests. See [Configuration](CONFIGURATION.md) for endpoints
and publication prerequisites.

## Entry points and layout

- `build.py`: Swiss `HB.json` course build.
- `main.py`: edition-oriented command-line interface.
- `generate_status.py`: write a status JSON file for an external build workflow.
- `src/`: build orchestration and configuration.
- `renderer/`: DARCdown tokens and output renderers.
- `templates/`: shared presentation templates.
- `assets/`: browser scripts, styles and bundled libraries.
- `test/`: Python and JavaScript regression tests.
- `docker/Dockerfile`: container using the edition-oriented command.

`pyproject.toml` and `uv.lock` define the project environment.
`requirements.txt` supplies the pip-based container and CI installation.
Keep dependency declarations and exports consistent when changing dependencies.
