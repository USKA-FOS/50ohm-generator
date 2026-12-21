import json
import re
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from jinja2 import Environment, FileSystemLoader

from src.config import Config

GENERATOR_ROOT = Path(__file__).resolve().parents[1]


def test_release_configuration_defaults_to_inactive(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    config_root = tmp_path / "config"
    config_root.mkdir()
    (config_root / "config.json").write_text(
        json.dumps({"input": "input/de", "questions_upstream": "upstream.json"}),
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)

    config = Config()

    assert config.release_id is None
    assert config.beta is False
    assert config.feedback_url is None
    assert config.generator_status is True
    assert config.review_workflow is False
    assert config.shuffle_answers is False


def test_release_configuration_rejects_invalid_boolean() -> None:
    with pytest.raises(ValueError, match="Invalid boolean value"):
        Config._parse_bool("sometimes")


def test_release_inclusion_points_are_conditional() -> None:
    page = (GENERATOR_ROOT / "templates/html/page.html").read_text(encoding="utf-8")
    slide = (GENERATOR_ROOT / "templates/slide/slide.html").read_text(encoding="utf-8")

    assert "import beta_control, language_controls with context" in page
    assert "{{ beta_control() }}" in page
    assert "{{ language_controls() }}" in page
    assert "{% if generator_status and not release_id %}" in page
    assert '{% include "html/generator_status.html" %}' in page
    assert "assets/language-switch.js" in page
    assert "{% if release_id %}" in page
    assert '{% include "html/release-footer.html" %}' in page
    assert "{% if release_id %}" in slide
    assert '{% include "slide/release-overlay.html" %}' in slide


@pytest.mark.parametrize("enabled", [False, True])
@pytest.mark.parametrize("language", ["de", "fr", "it", "rm"])
def test_review_controls_are_explicitly_enabled(enabled: bool, language: str) -> None:
    env = Environment(loader=FileSystemLoader(GENERATOR_ROOT / "templates"))
    env.globals.update(ui=lambda key: '"Message"', review_workflow=enabled, lang=language)
    common = {
        "edition": "HB",
        "name": "Course",
        "number": 1,
        "chapter": {"ident": "chapter", "title": "Chapter", "sections": [], "video_url": None},
        "section": {"class": "N", "ident": "section", "title": "Section", "content": "Content", "video_url": None},
        "section_id": 1,
        "chapter_id": 1,
        "class_map": {"N": "HB3"},
        "markdown": "section.md",
        "repo": "https://example.invalid/repo",
    }
    comparison = env.get_template("html/diff.html").render()
    assert f'const BASE_A = "/50ohm-diff-worktrees/{language}/original/contents/";' in comparison
    assert f'const BASE_B = "/50ohm-diff-worktrees/{language}/review/contents/";' in comparison
    chapter = env.get_template("html/chapter.html").render(**common)
    section = env.get_template("html/section.html").render(**common)

    assert (f"/review_workflow/{language}/api/chapter-widget/1" in chapter) is enabled
    assert (f"/review_workflow/{language}/api/widget/section" in section) is enabled
    assert ('id="github-edit-button"' in chapter) is enabled
    assert (f"/edit/review/{language}/main/contents/chapters/chapter.md" in chapter) is enabled
    assert ('id="github-edit-button"' in section) is enabled
    assert (f"/edit/review/{language}/main/contents/sections/section.md" in section) is enabled
    assert ('href="diff.html?file=chapters/chapter.md"' in chapter) is enabled
    assert ('href="diff.html?file=sections/section.md"' in section) is enabled

    for filename in ("section.md", "section & ü.md"):
        html = env.get_template("html/section.html").render(**{**common, "markdown": filename})
        feedback = re.search(r'class="btn btn-info"[^>]*href="([^"]+)"', html)
        query = parse_qs(urlsplit(feedback.group(1)).query)
        assert query["template"] == [f"feedback-{language}.yml"]
        assert query["title"] == [f"[Review-Feedback] {language}/{filename}"]


@pytest.mark.parametrize("enabled", [False, True])
def test_browser_answer_shuffle_asset(tmp_path, enabled):
    from types import SimpleNamespace

    from src.build import Build

    assets = tmp_path / "source-assets"
    assets.mkdir()
    source = (GENERATOR_ROOT / "assets/script.js").read_text(encoding="utf-8")
    (assets / "script.js").write_text(source, encoding="utf-8")
    builder = Build.__new__(Build)
    builder.config = SimpleNamespace(
        p_assets=assets,
        p_build=tmp_path / "output",
        p_build_assets=tmp_path / "output/assets",
        shuffle_answers=enabled,
    )
    builder.build_assets()
    output = (builder.config.p_build_assets / "script.js").read_text(encoding="utf-8")
    expected = source if enabled else source.replace("    shuffleChildren(els[i]);\n", "")
    assert output == expected
    assert ("    shuffleChildren(els[i]);" in output) is enabled
    assert "initQuizMode();" in output
    assert (assets / "script.js").read_text(encoding="utf-8") == source


@pytest.mark.parametrize("enabled", [None, False, True])
@pytest.mark.parametrize("release", [None, "stable", "beta"])
def test_build_status_reaches_rendered_page(tmp_path, monkeypatch, enabled, release):
    from jinja2 import ChoiceLoader, DictLoader

    from src.build import Build

    (tmp_path / "config").mkdir()
    settings = {"input": str(tmp_path / "input")}
    if release:
        settings.update(release_id="preview", beta=release == "beta")
    if enabled is not None:
        settings["generator_status"] = enabled
    (tmp_path / "config/config.json").write_text(json.dumps(settings))
    questions = tmp_path / "input/contents/questions"
    questions.mkdir(parents=True)
    (questions / "fragenkatalog3b.json").write_text('{"sections": []}')
    monkeypatch.chdir(tmp_path)
    config = Config()
    config.p_templates = GENERATOR_ROOT / "templates"
    builder = Build(config)
    builder.env.loader = ChoiceLoader(
        [
            DictLoader(
                {
                    "html/header-language-controls.html": "{% macro beta_control() %}"
                    "{% if release_id and beta %}<div class='header-beta-slot' id='test-beta'>BETA</div>{% endif %}"
                    "{% endmacro %}{% macro language_controls() %}<nav id='test-languages'></nav>{% endmacro %}",
                    "html/release-footer.html": '<div class="site-footer-release" id="test-release">'
                    'Version: {{ release_id }}</div>',
                }
            ),
            builder.env.loader,
        ]
    )
    html = builder._Build__build_page("Example")
    status_visible = enabled is not False and not release
    assert ('id="generator_status"' in html) is status_visible
    assert ("id='test-beta'" in html) is (release == "beta")
    assert ('id="test-release"' in html) is bool(release)
    if status_visible:
        assert html.count('id="generator_status"') == 1
        assert html.index("fiftyohm-layout-outer-head") < html.index('id="generator_status"')
        assert html.index('id="generator_status"') < html.index("fiftyohm-layout-outer-content")
        assert html.index("id='test-languages'") < html.index('id="generator_status"')
        assert "header-with-status" in html


@pytest.mark.parametrize("language", ["en", "rm", "pt-BR"])
def test_language_is_configurable_independently_of_input_name(tmp_path, monkeypatch, language):
    (tmp_path / "config").mkdir()
    settings = {
        "input": "arbitrary-directory",
        "language": language,
        "default_language": "en",
        "languages": ["en", "rm", "pt-BR"],
    }
    (tmp_path / "config/config.json").write_text(json.dumps(settings))
    monkeypatch.chdir(tmp_path)
    config = Config()
    assert config.language == language
    assert config.p_generator_extra_content_language == Path("arbitrary-directory/generator_extra_content") / language
    assert config.p_generator_extra_content_default == Path("arbitrary-directory/generator_extra_content/en")
