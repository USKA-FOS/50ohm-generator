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
| `generator_status` | `true` | Show the live build-status component. It reads `generator_status.json` beside the page; the publishing workflow supplies that file. Disable for static releases without live status updates. A release identifier takes precedence over the status. |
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

## Review feedback

The section feedback button opens the configured content repository's GitHub
Issue form `feedback-<language>.yml`. Its prefilled title contains
`[Review-Feedback] <language>/<markdown filename>`. The language and filename
are URL-encoded so that spaces, accents and query-string characters remain
part of the title. No Issue is created automatically.

Solution pages also provide edit, feedback and comparison buttons when
`review_workflow` is enabled. The edit button targets
`review/<language>/main/contents/solutions/<question>.md`; it edits the solution
explanation, not the question or its answers. Feedback uses the same language
Issue form, with title `[Review-Feedback] <language>/solutions/<question>.md`.
Edit and feedback buttons are omitted if `repo_base_url` is not configured.
All three solution buttons are omitted when review mode is disabled.

The content repository must publish one corresponding form for each language
used by these links. Make the forms available on its default branch before
publishing pages that link to them. The form files belong to the content
repository, not to the generator. Node.js is not involved in this mechanism.

## Review comparison files

The comparison page fetches Markdown from these two locations on the site host:

```text
/50ohm-diff-worktrees/<language>/original/contents/<content>/<filename>
/50ohm-diff-worktrees/<language>/review/contents/<content>/<filename>
```

`language` comes from the build configuration (`lang` in Jinja). `content` is
`chapters`, `sections` or `solutions` depending on the content type to be diffed. The
`diff.html?file=<content>/<filename>` link remains relative to the language site.
The browser compares the two fetched texts. Both requests use `cache: "no-store"`
to read the current files rather than reuse a cached review. The page labels
come from `diff_heading`, `diff_loading`, `diff_missing_file` and `diff_error`
in the content repository's language-specific `labels.json` files. The server
must expose the reference snapshot under `original` and the reviewed files under
`review`, separately for each language. The generator neither creates nor updates
those worktrees. Instead, updating the `review` worktree is part of the deployment
action and the `original` worktree is updated manually when neede when needed.

## Review workflow widgets

With `review_workflow: true`, the generated widgets request
`/review_workflow/<language>/api/widget/<section>` and
`/review_workflow/<language>/api/chapter-widget/<chapter number>`.
GitHub editing links target `review/<language>/main` in the content repository.
The service must serve the corresponding language's review state; a URL
prefix alone does not isolate a shared database.

Widget HTML supplies `data-wf-server`. Reloads, reservations and updates use
that URL. Configure the service's `root_path` and reverse proxy so this base
includes `/review_workflow/<language>`. Separate service instances must also
isolate persistent data, sessions and authentication configuration. Test login,
reservation, editing and reload together before enabling these controls in a
published language site.

The live build-status component appears in the header below the language
selector, keeping running and finalizing indicators visible near the top of
the page. The selector retains its normal alignment with the navigation icons.
Symmetric grid tracks preserve its vertical position, while the lower track
holds the compact two-line status without absolute positioning. When
`release_id` is provided, the release component remains in the footer and the
live status is hidden. Without it,
`generator_status` controls live-status visibility. Release headers without
live status retain their existing language-control alignment.
