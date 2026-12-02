# Generator changes: behavior, motivation and commits

Current integration scope relative to `main` at `b5d5ea6` in
`USKA-FOS/50ohm-generator`. This document lists functional changes, their purpose
and implementing commits. Checks and build prerequisites are described in
[Tools and tests](BRANCH_TOOLS_AND_TESTS.en.md).

## 1. Language resources and localized output

| Change and purpose | Implementation | Commits |
| --- | --- | --- |
| Load interface labels and runtime templates from `generator_extra_content`. This separates translatable content from generator code and supports DE/FR/IT with one engine. | `src/config.py`, `src/build.py`, HTML renderer and templates | `359b5c7`, `2b3d868` |
| Use localized titles for the A, NE and NEA editions while retaining the N/E → HB3 and A → HB9 class mapping and disabled-course labels. | `build.py`, course templates and builder | `359b5c7`, `69bec73` |
| Obtain the legal-basis margin-box heading from `margin_law_label`, so translated pages do not retain the German heading. | `templates/html/page.html` | `563b902` |

Template lookup order is the selected language, German resources, then generator
templates. The input basename selects `de`, `fr` or `it`; other names select
German. Build inputs must supply the external resources: generator template
stubs do not contain replacement content.

## 2. Question-data compatibility

| Change and purpose | Implementation | Commits |
| --- | --- | --- |
| Recognize entries in `pruned` even when absent from both catalogs, and tolerate missing display metadata for them. Removed questions remain distinguishable from unresolved references. | `src/build.py` | `359b5c7` |
| Accept absent, null, string or list-valued `HB.rationale`; present nonempty list items joined with `; `. This avoids crashes and raw list output. | `src/build.py` | `e366905`, `69bec73` |
| Allow omitted or null `questions_upstream`. Without a comparison catalog, use the regular catalog as the comparison baseline. | `src/config.py`, `src/build.py` | `69bec73` |

## 3. Build behavior and runtime

| Change and purpose | Implementation | Commits |
| --- | --- | --- |
| Add `--seed` and a builder-owned random generator to make build-time answer order reproducible for reviews, including slides. | `build.py`, `src/config.py`, `src/build.py` | `d19021d` |
| Require an explicit `input` path, avoiding builds from an unintended implicit directory. | `src/config.py` | `0d029e0` |
| Use Python 3.14 for local and container execution, with a matching dependency lockfile. | `.python-version`, `pyproject.toml`, `uv.lock`, `docker/Dockerfile` | `0f6787a` |

## 4. Release presentation and browser behavior

| Change and purpose | Implementation | Commits |
| --- | --- | --- |
| Add `release_id`, `beta` and `feedback_url` to identify releases and attach feedback to the correct language and page. Release fragments appear only when `release_id` is supplied. | Configuration, builder globals, page/slide templates | `1009f32`, `bcfe2ed`, `913b3d7`, `2cfe32d` |
| Switch language while preserving page filename, deployment prefix, query and anchor. Restore the same pixel scroll position when browser storage is available. | `assets/language-switch.js`, page template | `bcfe2ed`, `913b3d7` |
| Fit language/BETA controls and release feedback into the header/footer, including mobile layouts, without overlapping controls. | `assets/style-fiftyohm.css`, page and status templates | `bcfe2ed`, `913b3d7`, `2cfe32d` |
| Make the live generator-status widget optional through `generator_status`, defaulting to `true`. Static releases can disable the widget and its requests. | Configuration and page template | `487465a` |
| Gate reservation widgets, GitHub editing, comparison controls and `diff.html` behind `review_workflow`, defaulting to `false`. This keeps review controls out of ordinary learner releases. | Configuration, builder, chapter/section templates | `19af725` |
| Enable browser-side answer shuffling through `shuffle_answers`, defaulting to `false`. Configure the generated asset and move complete answer elements, preserving correctness handlers and images. | Configuration, `src/build.py`, `assets/script.js` | `c5900b0` |

Language switching requires matching filenames in the language trees. Pixel
scroll restoration does not guarantee the same paragraph in different languages.
Browser-side shuffling is independent of the build-time seed.

## 5. Rendering corrections

| Change and purpose | Implementation | Commits |
| --- | --- | --- |
| Define KaTeX unit macros for `\minute` and `\farad`, preventing unresolved commands in supported input expressions. | `assets/latex.js` | `19af725` |
| Accept U+00A0 and U+202F spaces around DARCdown ellipses in HTML and LaTeX, preserving translated spacing without rewriting source text. | HTML and LaTeX renderers | `825686d` |
| Recognize explicitly delimited TeX quotations while preserving incomplete commands and protected mathematical expressions. | `convert_latex.py` | `3cea91e`, `01c6ebc` |
| Render TeX and Markdown quotations as Swiss **«…»**, consistently across the website's quotation paths. | `convert_latex.py`, HTML renderer | `d9dcae2` |

The quotation contract and regression checks are specified in
[Swiss quotation rendering](TEX_QUOTATION_RENDERING_FIX.md).
