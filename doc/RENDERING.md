# Rendering conventions

## TeX and Markdown quotations

Both explicitly delimited TeX forms produce **«Text»**:

```latex
\glqq Text\grqq{}
\glqq{}Text\grqq{}
```

A space or tab separates the opening command from its text and is consumed.
The empty group is the alternative delimiter. Before punctuation, use for
example `\glqq ?\grqq{}` → **«?»**.

The converter requires a space/tab or `{}` after `\glqq`, checks that
`\grqq` is not part of a longer command name, and leaves bare `\glqq?`,
longer commands and incomplete pairs unchanged. Spaces after an explicit
`{}` remain ordinary text. Nested and multiline quotations are outside its
scope; this is not a complete TeX parser.

`convert_latex.py` handles question and answer text, including comparison
text, before course and slide rendering. The HTML renderer emits the same
Swiss U+00AB/U+00BB quotation marks for Markdown quotation tokens. Literal
quotations already present in source text are not rewritten. Protected
mathematical expressions and quantity conversion retain their own rendering.

## Quantities and mathematical expressions

The shared page loads KaTeX and `assets/latex.js`. The latter defines quantity
and unit macros and starts mathematical rendering in the browser. Supported
forms include `\qty`, `\unit`, `\gram`, `\minute` and `\farad`.
Use `\text{dBm}` for dBm. Unit command names are syntax, not text to translate.

KaTeX handles `$...$`, `$$...$$`, `\(...\)` and `\[...\]` delimiters.
The page's styles and KaTeX's inline/display modes determine presentation;
this documentation does not prescribe source rewrites or change mathematical
notation.

## Protected spaces

The DARCdown ellipsis renderer accepts U+00A0 and U+202F, including immediately
before closing angle quotation marks. HTML uses `&#160;` and `&#8239;`, while
LaTeX uses `~` and `\,`. Source text is not rewritten to implement spacing.

Regression checks are in `test/test_convert_latex.py`, `test/test_quote.py`,
`test/test_nonbreaking_spaces.py` and `test/latex-unit-macros.test.cjs`.
See [Development](DEVELOPMENT.md) for their execution.
