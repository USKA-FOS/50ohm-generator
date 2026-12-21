from functools import partial

import mistletoe
import pytest

from renderer.fifty_ohm_html_renderer import FiftyOhmHtmlRenderer
from renderer.fifty_ohm_latex_renderer import FiftyOhmLaTeXRenderer
from test.util import paragraph


@pytest.mark.html
def test_photo_html(de_ui_labels):
    assertions = {
        "[photo:123:abc:Text]": FiftyOhmHtmlRenderer.render_photo_helper("123", "abc", "Text", "TODO", ""),
    }

    for assertion in assertions:
        renderer = partial(FiftyOhmHtmlRenderer, ui_labels=de_ui_labels)
        expected = paragraph(assertions[assertion]).replace("{FIGURE_LABEL}", de_ui_labels["figure_label"])
        assert mistletoe.markdown(assertion, renderer) == expected


@pytest.mark.latex
def test_photo_latex():
    assertions = {
        "[photo:123:abc:Text]": FiftyOhmLaTeXRenderer.render_photo_helper("123", "abc", "Text", "TODO"),
    }

    for assertion in assertions:
        assert mistletoe.markdown(assertion, FiftyOhmLaTeXRenderer) == "\n" + assertions[assertion] + "\n"
