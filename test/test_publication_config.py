import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from jinja2 import Environment, FileSystemLoader

from src.build import Build
from src.config import Config


def test_selected_configuration_file_precedence_and_missing_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "config").mkdir()
    (tmp_path / "config/config.json").write_text(json.dumps({"input": "default"}))
    env_file = tmp_path / "public.json"
    env_file.write_text(json.dumps({"input": "public", "shuffle_answers": True, "show_rationale": False}))
    explicit = tmp_path / "review.json"
    explicit.write_text(json.dumps({"input": "review", "show_rationale": True}))
    assert Config().show_rationale is True
    monkeypatch.setenv("OHM_CONFIG", str(env_file))
    assert Config().p_data == Path("public")
    assert Config().shuffle_answers is True
    assert Config().show_rationale is False
    assert Config(config_file=str(explicit)).p_data == Path("review")
    assert Config(config_file=str(explicit)).show_rationale is True
    with pytest.raises(FileNotFoundError, match="Configuration file not found"):
        Config(config_file="missing.json")


@pytest.mark.parametrize("show", [False, True])
def test_rationale_visibility_in_rendered_questions_preserves_source(tmp_path, show):
    metadata_file = tmp_path / "metadata.json"
    metadata_file.write_text(json.dumps({"AA101": {"layout": "", "picture_a": ""}}))
    builder = Build.__new__(Build)
    builder.config = SimpleNamespace(
        p_data_metadata=metadata_file,
        p_data_solutions=tmp_path,
        show_rationale=show,
    )
    question = {
        "question": "Question?",
        "answer_a": "Correct",
        "answer_b": "Wrong B",
        "answer_c": "Wrong C",
        "answer_d": "Wrong D",
        "HB.rationale": ["Editorial note"],
    }
    builder.questions = {"AA101": question}
    builder.questions_upstream = {"AA101": dict(question)}
    builder.rationales_for_pruned = {}
    builder.env = Environment(loader=FileSystemLoader(Path(__file__).resolve().parents[1] / "templates"))
    builder.env.filters["diff"] = lambda current, previous: current
    builder.env.globals["ui"] = lambda key: key
    html = builder._Build__build_question("AA101")
    assert ("Editorial note" in html) is show
    assert ('class="rationale"' in html) is show
    assert question["HB.rationale"] == ["Editorial note"]
    assert 'answer(this, true' in html
    assert html.index("Correct") < html.index("Wrong B")
    solution = builder._Build__build_question("AA101", template_file="html/solution_question.html")
    assert "Editorial note" not in solution


def test_publication_example_loads_with_expected_presentation(monkeypatch):
    root = Path(__file__).resolve().parents[1]
    config = Config(config_file=str(root / "config/publication.json.example"))
    assert config.shuffle_answers is True
    assert config.show_rationale is False
    assert config.review_workflow is False
    assert config.generator_status is False
    assert config.hide_missing_questions is True
    assert config.buttons["edit"] is False


@pytest.mark.parametrize('template', ['section', 'chapter'])
def test_toolbar_controls_are_independent_and_keep_feature_requirements(template):
    env = Environment(loader=FileSystemLoader(Path(__file__).resolve().parents[1] / 'templates'))
    env.globals.update(ui=lambda key: 'Translated ' + key, review_workflow=True, lang='fr')
    context = dict(
        edition='NE',
        name='Course',
        number=1,
        markdown='section.md',
        chapter={'ident': 'chapter', 'title': 'Chapter', 'sections': [], 'video_url': 'https://example.invalid/video'},
        section={
            'class': 'N',
            'ident': 'section',
            'title': 'Section',
            'content': 'Content',
            'video_url': 'https://example.invalid/video',
        },
        section_id=1,
        chapter_id=1,
        class_map={'N': 'HB3'},
        repo='https://example.invalid/repo',
    )
    page = env.get_template(f'html/{template}.html')
    ordinary = page.render(**context)
    disabled = {key: False for key in Config.BUTTON_NAMES}
    hidden = page.render(**context, buttons=disabled)
    assert 'https://example.invalid/video' in ordinary
    assert 'https://example.invalid/video' not in hidden
    assert 'id="github-edit-button"' in ordinary
    assert 'id="github-edit-button"' not in hidden
    assert 'diff.html?file=' in ordinary
    assert 'diff.html?file=' not in hidden
    assert 'NE_slide_chapter.html' not in hidden
    assert 'href="/hm"' not in hidden
    assert 'quiz-mode-toggle' not in ordinary
    assert 'btn btn-info' not in hidden
    for key, marker in [
        ('edit', 'id="github-edit-button"'),
        ('diff', 'diff.html?file='),
        ('video', 'https://example.invalid/video'),
        ('slides', 'NE_slide_chapter.html'),
        ('download_tools', 'href="/hm"'),
        ('quiz_mode', 'quiz-mode-toggle'),
    ]:
        rendered = page.render(**context, buttons={**disabled, key: True})
        assert marker in rendered
    quiz = page.render(**context, buttons={'quiz_mode': True})
    assert 'Translated quiz_mode_show_questions' in quiz
    env.globals['review_workflow'] = False
    rendered = page.render(**context, buttons={'edit': True, 'diff': True})
    assert 'id="github-edit-button"' not in rendered
    assert 'diff.html?file=' not in rendered
