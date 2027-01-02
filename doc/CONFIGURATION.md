# Generator configuration

Run the generator from the repository root. Settings are read from
`config/config.json` by default. Select another file with `OHM_CONFIG` or the
embedding argument `Config(config_file=...)` (the argument takes precedence).
An explicitly selected missing file is an error. JSON keys take precedence over
`OHM_<UPPERCASE_KEY>` environment variables. Relative paths, including those in
an alternate file, remain relative to the working directory.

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
| `show_rationale` | `true` | Include editorial rationale in generated question HTML. Set false for public sites; canonical/catalog data is retained unchanged. Solution question summaries do not display rationale. |
| `hide_missing_questions` | `false` | Omit questions absent from the primary catalog, retired questions and empty text-only questions from cards, slides, search and solution pages. |
| `buttons` | `{}` | Optional per-button boolean overrides; omitted entries preserve the existing behavior. |
| `review_workflow` | `false` | Show the section/chapter review controls and comparison page. Requires the corresponding review service and comparison worktrees. |

Boolean settings accept JSON booleans or `true/false`, `yes/no`, `on/off`,
`1/0` environment values. `input`, `output` constructor overrides are available
as `Config(content_path=..., build_path=...)` for embedding and tests.

## Missing question presentation data

Adding a page reference to a question does not require its presentation record
to exist first. Missing or malformed individual metadata records and image fields
produce warnings and a visible `⚠` marker with the question number and field names.
Undefined image fields fall back to the corresponding catalog image reference,
then to no image. An explicitly defined empty image reference is retained;
existing metadata references are not replaced by different catalog references.
An empty or absent `layout` uses the normal one-column web layout.

A missing SVG produces a warning and a visible placeholder containing its image
identifier. Other questions and pages continue to render. Missing answer fields
are left empty with a question warning. Unknown question references retain the
existing missing-question placeholder, or are omitted when
`hide_missing_questions` is enabled. These fallbacks affect generated output only;
they do not repair source content or approve it for publication.

The selected metadata file must still exist and contain a valid JSON object.
Missing or invalid whole input files, configuration and required templates remain
build errors. The fallbacks above cover question references and presentation
data; they do not catch arbitrary parser or programming exceptions.

## Publication and review configurations

The complete `config/publication.json.example` enables browser answer shuffling
and hides editorial rationale for a public site. Adjust the input/output paths,
language, release identifier and feedback endpoint to the deployment. A null
feedback URL leaves feedback unconfigured; replace it with the actual endpoint
when feedback is required. The example does not install or publish any content.

```bash
OHM_CONFIG=config/publication.json.example uv run --locked python build.py
```

For editorial review, use a separate file/output with `shuffle_answers: false`,
`show_rationale: true` and, when the review service is installed,
`review_workflow: true`. `generator_status` requires a publishing workflow that
supplies its status file; keep it false for ordinary static publication.
These settings are independent; shuffling does not itself select a site type.

## Question visibility and toolbar buttons

`hide_missing_questions: true` filters before rendering and indexing. Questions
with an empty statement and a question image remain available, including legacy
images declared in `metadata3b.json`. Image/metadata errors on otherwise valid
questions are not a reason to hide them. Source catalogs and Markdown are never
modified. Existing generated solution pages for omitted questions are removed.
Start from a clean output directory when changing publication profiles.

A filtered build writes `omitted-questions.json` in its output root when the
question index is generated. It lists each omitted number once, its reason
(`missing`, `retired` or `empty`) and the contexts where it was encountered.
Archive this diagnostic outside the published tree if it should not be public.
With filtering disabled, the existing missing/deleted placeholders remain.

`buttons` accepts the following boolean keys. Unknown keys and non-boolean
values are errors. `OHM_BUTTONS` accepts a JSON object.

| Button | Default when omitted | Scope |
| --- | --- | --- |
| `video` | Visible when a video URL exists | Chapter and section toolbar. |
| `slides` | Visible | Chapter and section toolbar. |
| `download_tools` | Visible | Existing `/hm` link. |
| `edit` | Existing repository/review conditions | GitHub editing button. |
| `review_feedback` | Visible when a repository URL exists | Section and solution GitHub Issue buttons. |
| `diff` | Existing review condition | Markdown comparison button. |
| `quiz_mode` | Hidden | Browser toggle between question-only and complete page views. |

A true value does not bypass a missing video, repository or disabled review
service. These switches control existing toolbar buttons only: they do not
change workflow reservations, the public release feedback form, or the quiz
answer shuffle. The `data-quiz-shown` HTML attribute is unchanged.

When enabling `quiz_mode`, add `quiz_mode_show_questions`, `quiz_mode_show_all`
and `quiz_mode_no_questions` to the content language labels. Existing German
browser fallbacks remain available for older content installations.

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
node --test test/language-switch.test.cjs test/latex-unit-macros.test.cjs test/answer-shuffle.test.cjs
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
All three solution buttons are omitted when review mode is disabled. The
`buttons.edit`, `buttons.review_feedback` and `buttons.diff` settings control
these buttons individually, with existing defaults retained when omitted.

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


## Canonical question presentation inputs

The file selected by `questions` (or `OHM_QUESTIONS`) owns question text, answers,
image references and the web `layout`. Select the catalog for the site's
language, for example `question_pool_ch-de.json` or `question_pool_ch-fr.json`.
No separate metadata file is read. In particular, `metadata3b.json` and
`metadata-ch.json` do not supply missing fields and cannot override catalog images.

Each question record may contain:

```json
{
  "number": "AC516",
  "question": "Question text",
  "answer_a": "Correct answer",
  "answer_b": "Other answer",
  "answer_c": "Other answer",
  "answer_d": "Other answer",
  "picture_question": 362,
  "layout": "1"
}
```

`picture_a` through `picture_d` use the same identifiers for answer images. Omit
an image field or use an empty string when no image is intended. `layout` uses
the existing CSS layout codes; an explicit empty string selects the standard
arrangement. Update the catalog before deploying this generator.

An absent or invalid layout produces a question-level warning and the standard
arrangement. Invalid image references are omitted with a warning; a valid
reference to an absent SVG creates a visible placeholder. Missing questions
remain visible diagnostics unless `hide_missing_questions` is enabled. These
protections do not hide global configuration, catalog JSON or template errors.

The generator does not read `question_layout-ch.json` or apply its LaTeX slide
scaling factors to HTML. A separate slide consumer may use that file.
