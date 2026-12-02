# Swiss quotation rendering

## Source contract and output

Both explicitly delimited forms produce **«Text»**:

```latex
\glqq Text\grqq{}
\glqq{}Text\grqq{}
```

A space or tab separates the opening command from its text and is consumed.
The empty group is the alternative delimiter. Use the same convention before
punctuation, for example `\glqq ?\grqq{}` → **«?»**.

The converter:

- requires a space/tab or `{}` after `\glqq`;
- checks that `\grqq` is not part of a longer command name;
- leaves bare `\glqq?`, longer commands and incomplete pairs unchanged;
- preserves protected mathematical expressions and quantity conversion;
- emits Swiss U+00AB/U+00BB quotation marks.

Spaces consumed as command delimiters do not appear in output. Spaces after
an explicit `{}` remain ordinary text. Nested and multiline quotations are
outside this converter's scope; it is not a complete TeX parser.

## Rendering paths

`convert_latex.py` handles current/comparison question and answer text before
course and slide rendering. `renderer/fifty_ohm_html_renderer.py` emits the same
angle quotation marks for Markdown quotations. Literal quotations already in
source text are not rewritten.

Implementation commits: `3cea91e`, `01c6ebc`, `d9dcae2`.
HTML sites must be rebuilt to publish the rendering change. No source wording
or mathematical typography change is part of this correction.

## Regression checks

`test/test_convert_latex.py` and `test/test_quote.py` cover accepted delimiters,
rejected bare/longer/incomplete commands, protected math, quantities,
underlining and Swiss quotation output.

From the generator repository root:

```bash
uv run --locked python -m pytest -q test/test_convert_latex.py test/test_quote.py
```

The complete validation state is listed in
[Tools and tests](BRANCH_TOOLS_AND_TESTS.en.md).
