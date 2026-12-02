# Tools and tests added in our generator branch

Snapshot: **23 November 2026**.
Repository: `USKA-FOS/50ohm-generator`.
Branch: `design/object-centric-canonical` at
after the formula experiment withdrawal (recovery checkpoint `c9d2e9d`).
Comparison: `origin/main` at `b5d5ea6e0b4f1b54b22bf74f9faa54a4f7b51938`.

This register documents supporting tools and automated checks, their purpose,
implementing commits and execution requirements.

## 1. Added tools

### Local review-build script

**File.** `build_local_review_site.sh`.

**Purpose.** Build a selected language, or all three languages, using the
corresponding local configuration and an optional fixed seed.

**Motivation.** Provide a repeatable way to inspect local language builds and
keep randomized answer order stable during comparisons.

**Commits.** `d19021d`: script and seed support; `f31cee7`: workspace-path
adjustment.

**Inputs and effects.** Accepts `[de|fr|it|all]` and an optional seed. Reads
language configurations from `../sites/app/config/<language>.json`, copies the
selected configuration to the generator's `config/config.json`, and runs the
builder. It writes build outputs and replaces the active local configuration.
The configured directories must exist before use. Its recorded paths reflect
its original workspace layout.

The experimental formula inventory/preview tool is retained only on
`fix/formula-presentation` at `fa6ca9f`. See
[withdrawal record](FORMULA_EXPERIMENT_WITHDRAWAL.en.md).

## 2. Added Python tests

The branch adds **13 test functions**, producing **38 collected cases** through
parameterization.

| File                                | Added functions | Added cases | Purpose                                                                                                                                       | Implementing commits                                                                          |
| ----------------------------------- | --------------: | ----------: | --------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------- |
| `test/test_rationale.py`            |               1 |           1 | String, list and absent rationale handling                                                                                                    | `e366905`                                                                                     |
| `test/test_release_presentation.py` |               5 |           7 | Configuration defaults, boolean validation, conditional release/review controls and generated shuffle setting                                 | `1009f32`, `bcfe2ed`, `913b3d7`, `487465a`, `19af725`, `c5900b0`; fixture update in `69bec73` |
| `test/test_convert_latex.py`        |               3 |          15 | Quotation-command delimiters, incomplete/other commands, protected math and existing conversion behavior                                      | `3cea91e`, `01c6ebc`, `d9dcae2`                                                               |
| `test/test_nonbreaking_spaces.py`   |               1 |           6 | Unicode nonbreaking and narrow nonbreaking spaces around ellipses in HTML and LaTeX                                                           | `825686d`                                                                                     |
| `test/test_main_sync.py`            |               3 |           9 | Optional comparison catalog, localized entrypoint titles and miniature course builds across languages and editions                            | `69bec73`                                                                                     |
| **Total**                           |          **13** |      **38** |                                                                                                                                               |                                                                                               |

The tests in `test_main_sync.py` actually exercise the builder and its templates:
small DE/FR/IT datasets are built for A, NE and NEA, checking numbering, badges,
section selection, disabled-course labels and legacy inline formula markup.

### Adapted existing Python tests

| File | Adjustment | Reason | Commits |
| --- | --- | --- | --- |
| `test/test_quote.py` | Update expected HTML quotations to Swiss angle quotation marks | Match the selected publication convention | `d9dcae2` |

These adaptations are not counted as additional test functions.

## 3. Added JavaScript and browser tests

The branch adds **5 cases** in two files.

| File | Cases | Purpose | Commit |
| --- | ---: | --- | --- |
| `test/language-switch.test.cjs` | 4 | Preserve page/query/anchor and deployment prefix, restore scroll position, respect modified clicks and handle unavailable storage | `bcfe2ed` |
| `test/latex-unit-macros.test.cjs` | 1 | Render representative canonical quantities and unit macros with the bundled KaTeX | `19af725` |
| **Total** | **5** | | |

## 4. Running the checks

From the orchestration workspace, keep caches and diagnostics in its ignored
`tmp/` directory.

### Python suite

```bash
mkdir -p tmp/generator-tests/pytest
pushd 50ohm-generator >/dev/null
TMPDIR=../tmp/generator-tests/pytest \
UV_CACHE_DIR=../tmp/uv-cache-generator \
uv run --locked python -m pytest -q \
  -o cache_dir=../tmp/generator-tests/pytest-cache
popd >/dev/null
```

### JavaScript checks without a browser

```bash
pushd 50ohm-generator >/dev/null
node --test test/language-switch.test.cjs \
  test/latex-unit-macros.test.cjs
popd >/dev/null
```

## 5. Historical test status — 23 November 2026

The complete Python run after withdrawal reports:

- **83 passed**;
- **8 failed**;
- **3 skipped**.

The same eight failures were recorded before the latest main synchronization.
They concern inherited caption tests whose label configuration or expected
output was not updated when interface text was externalized:

```text
test/test_hierarchical_numbering.py::test_hierarchical_picture_numbering
test/test_hierarchical_numbering.py::test_hierarchical_photo_numbering
test/test_hierarchical_numbering.py::test_hierarchical_table_numbering
test/test_hierarchical_numbering.py::test_mixed_figure_types_share_counter
test/test_hierarchical_numbering.py::test_slide_renderer_adds_s_suffix
test/test_hierarchical_numbering.py::test_fallback_numbering_without_context
test/test_photo.py::test_photo_html
test/test_picture.py::test_picture_html
```

Their correction has been deferred. They remain visible test debt rather than
being removed from the suite. The before/after comparison and latest test logs
are retained in the orchestration workspace under
`tmp/generator-main-sync-20261121/`. Withdrawal verification is retained in
`tmp/formula-withdrawal-20261123/`; the five remaining JavaScript checks also pass.


## 6. Isolated pre-merge test repair — 2 December 2026

Prepared on `test/premerge-validation`, based on `eaebf82`, separately from
the merge branch. This test repair leaves runtime renderer code and GitHub
workflows unchanged.

- `test/conftest.py` supplies a minimal explicit German UI-label fixture.
  Hierarchical picture/photo/table/slide tests pass those labels to the renderer.
  Existing numbering and caption assertions remain intact.
- Photo/picture tests also provide labels and resolve the helper's label token
  in their expected output. No dependency on a sibling content checkout is added.
- The two skipped external-data acceptance modules instantiate Config only
  inside their data-reading helpers, rather than during module import. They no
  longer require a local site configuration just to collect the test suite.
  The existing three skipped cases remain skipped; none was added or removed.

Full suite: **91 passed, 3 skipped**. The same result is verified from a fresh
checkout with the six edited test files, no `config/config.json`, and neither
`OHM_INPUT` nor `OHM_QUESTIONS_UPSTREAM` set. Python 3.14.4 / pinned pytest 8.4.1.
Ruff passes on the six changed test files. Repository-wide preparation is
described in section 7; GitHub CI results will be recorded after the remote run.
Evidence: orchestrator `tmp/generator-premerge-validation/`, including
`pytest-clean.xml`, `pytest-clean.log` and `unit-test-verification.json`.


## 7. Isolated Ruff preparation — 2 December 2026

In the same validation branch, apply the repository's pinned Ruff 0.15.12
formatting and safe import ordering. Use tuples for multiple parameter names,
make equal-length fixture zip strict, and remove an unused next_section value.
No lint rules are disabled and no unsafe autofix is used.

To satisfy C901, extract existing current/comparison/pruned question lookup and
metadata fallback into Build.__question_data, preserving its branches and return
values. Six end-to-end question-rendering scenarios (current, new, deleted,
pruned-only, missing metadata and unknown question) are byte-identical before
and after; diagnostics stay under orchestrator tmp/generator-premerge-validation.
The LaTeX regex content and renderer templates are unchanged.

Local verification: full Ruff check and format check pass; 91 Python tests pass
with the same three skips, including a checkout without local config; both
JavaScript test files pass. GitHub CI on draft PR #37 at 6f38e89 also passes:
Pytest run 46885494411, Ruff run 46885494466 and JUnit reporting. The downloaded
JUnit artifact confirms 91 passes, three skips, zero failures or errors.
Main, the original feature branch and deployment workflows remain unchanged.


## 8. Full production-input build comparison — 2 December 2026

This is a **local build comparison**, not a deployment or a full-site GitHub
Actions run. Generator runtime 6f38e89 is compared with main b5d5ea6 using the
same Python 3.14.4 environment to isolate code/input differences.

Inputs are an unmodified export of content review/de/main at
96350397332ab52780eb2cd122977181b1c71c62 (contents and toc), plus read-only copies
of the two exact server catalogs consumed by the existing CI:

| Catalog | SHA-256 |
| --- | --- |
| fragenkatalog_ch.json | 840cb0761f13ac568ce190502ae50fd7f8e8c4ea3b0973f827f8f9d2d8795c71 |
| fragenkatalog_4pre.json | d879e2ea93b462224d0011077ad107743564a5f3aea210d6b6f0f117068f813c |

The candidate with unchanged production inputs fails immediately because
html/header-language-controls.html is absent. This confirms a real generation
prerequisite, separate from the already fixed unit-test setup.

The prepared local input adds only generator_extra_content/de from content
commit 081abbcf04462e4a567f0d3ef34af8b8df0b320b. Its local build config also sets
review_workflow:true to preserve the current German review controls. No content
branch, server file, deployment route or production workflow is modified.

| Check | main | Prepared candidate |
| --- | --- | --- |
| Full build exit code | 0 | 0 |
| HTML pages | 1184 | 1184 |
| Question search-index entries | 1787 | 1787 |
| Text search-index entries | 93 | 93 |
| Existing search validation script | pass | pass |
| Diagnostic occurrences / distinct messages | 420 / 144 | 420 / 144 |

The HTML filename sets and diagnostic counters are identical. Diagnostics
concern source references/question metadata already present on main; no new
warning/error appears. The homepage contains Werde Funkamateur!, review widgets
and diff.html are present, and search uses the expected relative fetch paths.
Authenticated backend behavior and browser appearance are not validated here.

Before adopting this generator in the existing CI, supply the DE external
resources in its content checkout and explicitly enable review_workflow.
Do not merge and assume the current inputs/config alone are sufficient.
The original merge branch and production deployment remain unchanged.

Logs, exact local config, catalog hashes and comparison report are under
orchestrator tmp/generator-premerge-validation/site-build-verification.json.
Generated output is site-after/ there. No PDF, drawing rendering, translation
or remote site publication was performed.
