# Canonical question presentation inputs

The LaTeX slide builder reads two independently selectable inputs:

| Configuration | Preferred file | Legacy fallback | Directory below input |
| --- | --- | --- | --- |
| `question_metadata_file` | `metadata-ch.json` | `metadata3b.json` | `contents/questions/` |
| `question_layout_file` | `question_layout-ch.json` | `question_layout.json` | `contents/metadata/` |

Environment variables `OHM_QUESTION_METADATA_FILE` and
`OHM_QUESTION_LAYOUT_FILE` select explicit filenames. JSON configuration takes
precedence. Without an explicit setting, the preferred file wins when both are
present; legacy inputs remain usable alone. An explicit missing file is not
silently replaced by a legacy file.

The question-pool generates these files from `question.meta.json` presentation
records and structured historical compatibility records in `catalog.meta.json`.
Use the same frozen revision for question catalogs and both presentation files.
No changes to their JSON schemas or the existing rendering rules are required.

`type` selects the Beamer question macro. `qscale` and `ascale` request image
widths relative to the current `\linewidth`, for the statement and answer
images respectively. `sscale` is preserved but unused. Missing question-layout
entries retain `Question`, `qscale=1.0`, `ascale=1.0`. Image IDs still come from
the separate metadata mapping. This change does not activate automatic PDF
compilation or alter answer shuffling.
