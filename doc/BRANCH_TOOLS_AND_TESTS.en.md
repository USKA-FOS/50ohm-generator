# Generator tools, tests and integration checks

This document describes the tools and checks included in the integration
candidate. Functional changes are listed in
[Generator changes](BRANCH_CHANGES_FOR_MAIN_MERGE.en.md).

## 1. Local build helper

`build_local_review_site.sh [de|fr|it|all]` selects a language configuration,
copies it to `config/config.json` and runs the builder.

The helper requires `../sites/app/config/<language>.json` and its configured
input directories. It replaces the active local configuration and writes build
outputs. It does not prepare those inputs or participate in GitHub CI.

Implementing commits: `d19021d`, `f31cee7`.

## 2. Python tests

The integration adds **15 test functions / 48 collected cases**:

| File | Functions | Cases | Coverage | Commits |
| --- | ---: | ---: | --- | --- |
| `test_rationale.py` | 1 | 1 | Optional, string and list rationale | `e366905` |
| `test_release_presentation.py` | 7 | 19 | Configuration, rendered build status, arbitrary languages, release/review controls and shuffle setting | `1009f32`, `bcfe2ed`, `913b3d7`, `487465a`, `19af725`, `c5900b0`, `69bec73` |
| `test_convert_latex.py` | 3 | 15 | Quotation boundaries and preserved math/quantity conversion | `3cea91e`, `01c6ebc`, `d9dcae2` |
| `test_nonbreaking_spaces.py` | 1 | 6 | Unicode spacing around ellipses in HTML/LaTeX | `825686d` |
| `test_main_sync.py` | 3 | 7 | Optional comparison catalog, localized titles and miniature DE/FR/IT builds for A/NE/NEA | `69bec73` |
| **Total** | **15** | **48** | | |

Existing tests are adapted to the current interfaces:

- `test_quote.py` expects Swiss angle quotation marks (`d9dcae2`).
- Caption and numbering tests receive explicit German labels from
  `test/conftest.py`. Photo/picture expectations resolve their label token.
  Numbering and caption assertions remain intact (`474ee83`).
- The external-data acceptance modules load `Config` only inside their data
  helpers. Collection needs neither a local site config nor a sibling content
  repository (`474ee83`). The existing three skipped cases remain skipped.

## 3. JavaScript checks

| File | Scenarios | Coverage | Commit |
| --- | ---: | --- | --- |
| `test/language-switch.test.cjs` | 5 | Page/query/anchor and deployment prefix, scroll storage, modified clicks | `bcfe2ed` |
| `test/latex-unit-macros.test.cjs` | 1 | Quantities and unit macros with bundled KaTeX | `19af725` |

Both files run with Node's test runner; no browser is required.

## 4. Code-quality checks

Ruff 0.15.12 checks Python code and formatting using `pyproject.toml`.
Formatting/import ordering, tuple parameter names, explicit fixture zip
strictness and removal of an unused value satisfy the existing rules; none
is disabled (`6f38e89`).

Question-data selection and metadata fallback are extracted into
`Build.__question_data` to keep complexity within the configured limit.
Rendered output is identical for six cases: current, new, deleted, pruned-only,
missing metadata and unknown question.

## 5. Running the checks

From the generator repository root:

```bash
uv run --locked python -m pytest -q
uv run --locked ruff check
uv run --locked ruff format --check
node --test test/language-switch.test.cjs test/latex-unit-macros.test.cjs
```

These checks do not require production data, deployment credentials or a local
`config/config.json`. The acceptance tests that require external files remain
skipped. Local dependencies and Python version follow `uv.lock` and
`.python-version`.

## 6. Verified integration state

Current local checks: **101 passed, 3 skipped**, both JavaScript suites pass,
and Ruff check/format pass. Resource loading and page rendering have also
been checked against the current DE/FR/IT content resources. The full-build
and GitHub results below refer to their explicitly recorded earlier revisions,
not to the uncommitted functional corrections.

| Check | Result |
| --- | --- |
| Python suite, including a clean checkout without local configuration | 91 passed, 3 skipped |
| Ruff check and format | Passed |
| JavaScript checks | Passed |
| GitHub Pytest, Ruff and JUnit report | Passed on validation PR #37 |
| Full local build against the production input snapshot | Passed |
| HTML filename set compared with `main` | Same 1,184 pages |
| Search validation | Passed; relative index fetch paths |
| Diagnostics compared with `main` | Same 144 distinct messages; no new diagnostic |

GitHub verification: [PR #37](https://github.com/USKA-FOS/50ohm-generator/pull/37).
The full local build compares generator runtime `6f38e89` with `main` at
`b5d5ea6`, using Python 3.14.4 for both. Inputs are content `review/de/main` at
`963503973`, its server-provided `fragenkatalog_ch.json` and
`fragenkatalog_4pre.json`, and external DE resources from content `081abbcf0`.
The homepage, review widgets, comparison page and both search indexes are
present. Backend authentication and visual browser rendering are not covered
by this build check.

### Required build inputs and review configuration

The content checkout must provide:

```text
<input>/
├── toc/
├── contents/
└── generator_extra_content/
    └── de/
        ├── labels.json
        └── templates/
```

Additional languages use sibling `fr/` and `it/` resource directories.
Without the DE resources, generation fails on the missing header template.
For the existing German review site, its CI configuration must explicitly set:

```json
{
  "review_workflow": true
}
```

Ordinary learner releases keep the default `false`. These input/configuration
requirements must be met before the current deployment adopts the generator.
No production workflow or deployment was changed by the validation.
