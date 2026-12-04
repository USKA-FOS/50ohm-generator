# Generator configuration

Run the generator from the repository root. Settings are read from
`config/config.json`. JSON keys take precedence over `OHM_<UPPERCASE_KEY>`
environment variables. Relative paths are relative to the working directory.

| Key | Default | Purpose |
| --- | --- | --- |
| `input` | Required | Directory containing `toc/`, `contents/` and `generator_extra_content/`. |
| `output` | `./build` | Generated site directory. Use a distinct destination for each published language. |
| `questions` | `fragenkatalog3b.json` | Primary catalog filename under `contents/questions/`. |
| `questions_upstream` | `null` | Comparison catalog under the same directory. If omitted, compare the primary catalog with itself. |
| `repo_base_url` | Required when used; `null` disables repository links | Content repository URL used for source links. |
| `default_language` | `de` | Resource fallback language; the default preserves existing German builds. |
| `languages` | Language directories under `generator_extra_content/`, or the fallback language if none exist | Published language codes for the language selector. Supply an array to restrict or order them. In an environment variable, use a JSON array. |
| `language` | Input directory name when among available languages; otherwise `default_language` | Language of this build. Set explicitly when the input directory is not named after its language. The current language is added to the selector if absent. |
| `release_id` | `null` | Optional release identifier in the presentation templates. |
| `beta` | `false` | Show the beta warning when a release identifier is also present. |
| `feedback_url` | `null` | Optional feedback link used by external presentation templates. |
| `generator_status` | `true` | Show the live build-status component. It reads `generator_status.json` beside the page; the publishing workflow supplies that file. Disable for static releases without live status updates. |
| `shuffle_answers` | `false` | Include browser answer shuffling in the generated asset. It runs on each page load. Independent of the ordinary random ordering of slide answers. |
| `review_workflow` | `false` | Show the section/chapter review controls and comparison page. Requires the corresponding review service and comparison worktrees. |

Boolean settings accept JSON booleans or `true/false`, `yes/no`, `on/off`,
`1/0` environment values. `input`, `output` constructor overrides are available
as `Config(content_path=..., build_path=...)` for embedding and tests.

## Content and presentation resources

Content belongs to the content repository. The generator reads labels from
`generator_extra_content/<default_language>/labels.json`, then overlays the
selected language's labels. The current course entry point requires a
`course_titles` object with keys `A`, `NE` and `NEA` in those resources.
The existing edition identifiers and licence mapping are unchanged.

Templates are resolved from the selected language's `templates/` directory,
then the default language's directory, then the generator's shared templates.
Templates use `ui(key)` for text labels and may use the existing Markdown
snippets supplied under `contents/snippets/`. Keep text content separate
from presentation markup.

The template context includes `lang`, `languages`, `generator_status`,
`release_id`, `beta`, `feedback_url`, `review_workflow` and `ui`.
Language links use `data-site-language` to preserve the current page, query,
anchor and, when session storage is available, scroll position. All configured
language versions must actually be published at sibling language paths.

## Development checks

Python 3.14 is the project runtime. Install the locked dependencies with
`uv sync --locked`. From the repository root:

```bash
uv run --locked python -m pytest -q
uv run --locked ruff check
uv run --locked ruff format --check
node --test test/language-switch.test.cjs test/latex-unit-macros.test.cjs
```

Node.js is used only for these JavaScript regression tests, using its built-in
test modules. It is not required for Python site generation or site hosting.
