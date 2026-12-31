# 50ohm site generator

This repository builds amateur-radio learning websites from a separate content
repository. It parses DARCdown, an extended Markdown format, and renders course
pages, questions, Reveal.js slides, solution pages and search indexes. A LaTeX
renderer is also available for tools using the renderer API.

Content, translated interface text and distribution-specific presentation
resources belong to the content repository. The generator combines those
inputs with its shared renderers, templates and browser assets.

## Requirements

- Python **3.14**, selected by `.python-version` and the Docker image.
- [uv](https://docs.astral.sh/uv/) for installing the locked dependencies.
- A prepared content checkout or export, including its question catalogs and
  external presentation resources.

Node.js is needed only for the JavaScript development tests, not for building
or hosting the site. TeX compilation is not part of the website build; provide
ready-to-use drawings and photos in the input.

## Install and configure

Run commands from this repository's root:

```bash
uv sync --locked
cp config/config.json.example config/config.json
```

Edit `config/config.json` to set `input` to the prepared content directory,
`questions` to its question catalog filename and `output` to the destination.
Set `language` and `languages` to the languages actually being published.
The local configuration file is ignored by Git.

Use `OHM_CONFIG=path/to/config.json` to select a different configuration, for
example `config/publication.json.example` for shuffled answers, hidden editorial
rationale and missing questions, and selected toolbar buttons. See the configuration reference for the parameters and defaults.

The input must provide the files referenced by its tables of contents:

```text
<input>/
├── toc/
│   └── HB.json
├── contents/
│   ├── sections/
│   ├── slides/
│   ├── snippets/
│   ├── questions/
│   │   ├── <configured catalog>.json
│   │   └── metadata-ch.json
│   ├── drawings/
│   └── photos/
└── generator_extra_content/
    └── <language>/
        ├── labels.json
        └── templates/
```

Additional content directories are used when referenced, for example HTML
includes, static files and solutions. Missing required templates are errors;
the generator does not provide empty replacement pages. See the
[configuration reference](doc/CONFIGURATION.md) for resource lookup, defaults
and the complete settings table.

## Build and preview

The Swiss course entry point reads `toc/HB.json` and builds the `A`, `NE` and
`NEA` editions. Their translated titles are supplied by `course_titles` in the
content resources; the existing licence mapping is N/E → HB3 and A → HB9.

```bash
uv run --locked python build.py
```

The generated site is written to `output` (`./build` by default). With the
default output directory, preview it using:

```bash
uv run --locked python -m http.server 8000 --directory build
```

Open [http://localhost:8000/](http://localhost:8000/). Serve the output over HTTP
rather than opening files directly: search and review comparisons load JSON
or Markdown through browser requests. Building does not publish the site.
Use separate output directories for different languages or releases.

The edition-oriented command-line entry point is also available:

```bash
uv run --locked python main.py --help
```

It accepts input/output overrides and edition selection. A ZIP archive is
created only when explicitly enabled through that entry point.

## Optional site features

Configuration controls language switching, release identification, the beta
notice, browser answer shuffling, live build status and review controls.
Review services and comparison files are external dependencies: enabling the
controls does not deploy a backend or isolate its review data.

See [Configuration](doc/CONFIGURATION.md),
[Rendering](doc/RENDERING.md) and [Development](doc/DEVELOPMENT.md).
Slide authoring syntax is described in [Slides](doc/Slides.md).

## Contributing and contact

Use Issues for bugs and feature requests, and pull requests for code changes.
Keep each change focused and preserve the existing code conventions.
Submit educational-content changes to the corresponding content repository.

The Swiss content repository is
[USKA-FOS/50ohm-contents-ch](https://github.com/USKA-FOS/50ohm-contents-ch).
The upstream project is [DARC-e-V/50ohm](https://github.com/DARC-e-V/50ohm),
with German content in
[DARC-e-V/50ohm-contents-dl](https://github.com/DARC-e-V/50ohm-contents-dl).
Contact [50ohm@uska.ch](mailto:50ohm@uska.ch) for the Swiss project or
[50ohm@darc.de](mailto:50ohm@darc.de) for the DARC project.
The community also uses the
[50ohm Contribution Matrix room](https://matrix.to/#/#50ohm-contribution:darc.de).
