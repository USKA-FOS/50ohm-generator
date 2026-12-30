import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest
from jinja2 import Environment, FileSystemLoader
from mistletoe import Document

from renderer.fifty_ohm_html_slide_renderer import FiftyOhmHtmlSlideRenderer
from src.build import Build
from src.config import Config


@pytest.fixture
def builder(tmp_path):
    builder = Build.__new__(Build)
    metadata = tmp_path / 'metadata.json'
    metadata.write_text(json.dumps({'AA102': {'picture_question': '57'}}))
    assets = tmp_path / 'assets'
    assets.mkdir()
    solutions = tmp_path / 'solutions'
    solutions.mkdir()
    builder.config = SimpleNamespace(
        hide_missing_questions=True,
        p_data_metadata=metadata,
        p_data_solutions=solutions,
        p_build=tmp_path,
        p_build_assets=assets,
        language='de',
    )
    builder.questions = {
        'AA101': {'question': 'Valid'},
        'AA102': {'question': ''},
        'AA103': {'question': '  '},
        'AA104': {'question': None},
        'AA105': {'question': '', 'picture_question': '58'},
    }
    builder.questions_upstream = {'AA106': {'question': 'Former question'}}
    builder.rationales_for_pruned = {'AA107': 'Deleted'}
    builder.question_index = {}
    builder.question_token_pattern = re.compile(r"\[question:([A-Z0-9]+)\]")
    return builder


def test_filter_retains_image_only_questions_and_reports_unique_omissions(builder):
    for number in ('AA101', 'AA102', 'AA105'):
        assert not builder._hide_question(number, 'section')
    for number in ('AA103', 'AA104', 'AA106', 'AA107', 'AA108'):
        assert builder._Build__build_question(number) == ''
        assert builder._Build__build_question(number, 'slide/question.html') == ''
    builder._Build__collect_question_occurrences(
        'NE', 'Chapter', 'section', 'Section', '\n'.join(f'[question:AA10{i}]' for i in range(1, 9))
    )
    builder.build_question_index()
    assert set(builder.question_index) == {'AA101', 'AA102', 'AA105'}
    report = json.loads((builder.config.p_build / 'omitted-questions.json').read_text())
    assert report['hidden_question_count'] == 5
    assert [entry['reason'] for entry in report['questions']] == ['empty', 'retired', 'retired', 'retired', 'missing']
    assert len(report['questions'][0]['contexts']) == 3
    assert builder.questions['AA104']['question'] is None


def test_default_keeps_missing_question_placeholder(builder):
    builder.config.hide_missing_questions = False
    builder.config.show_rationale = True
    builder.env = Environment(loader=FileSystemLoader(Path(__file__).resolve().parents[1] / 'templates'))
    builder.env.filters['diff'] = lambda current, previous: current
    builder.env.globals['ui'] = lambda key: key
    assert not builder._hide_question('AA108', 'section')
    assert 'AA108' in builder._Build__build_question('AA108')
    builder.build_question_index()
    assert not (builder.config.p_build / 'omitted-questions.json').exists()


def test_hidden_solution_removes_stale_output_and_preserves_source(builder):
    source = builder.config.p_data_solutions / 'AA108.md'
    source.write_text('Source solution')
    output = builder.config.p_build / 'AA108.html'
    output.write_text('Old generated solution')
    builder.build_solutions()
    assert not output.exists()
    assert source.read_text() == 'Source solution'
    assert not builder._Build__has_solution('AA108')


def test_filtered_question_does_not_leave_empty_slide(builder):
    renderer = FiftyOhmHtmlSlideRenderer(
        question_renderer=lambda number: '' if builder._hide_question(number, 'slide') else 'Valid question'
    )
    result = renderer.render(Document('---\n[question:AA108]\n---\n[question:AA101]\n'))
    assert result.count('<section>') == 1
    assert 'Valid question' in result


@pytest.mark.parametrize('buttons', [[], {'unknown': True}, {'edit': 'false'}, {'video': 1}])
def test_invalid_button_configuration_is_rejected(tmp_path, buttons):
    path = tmp_path / 'config.json'
    path.write_text(json.dumps({'input': 'input', 'buttons': buttons}))
    with pytest.raises(ValueError, match='buttons'):
        Config(config_file=path)


def test_default_and_environment_button_configuration(tmp_path, monkeypatch):
    path = tmp_path / 'config.json'
    path.write_text(json.dumps({'input': 'input'}))
    config = Config(config_file=path)
    assert config.buttons == {}
    assert config.hide_missing_questions is False
    monkeypatch.setenv('OHM_BUTTONS', '{"edit": false, "quiz_mode": true}')
    assert Config(config_file=path).buttons == {'edit': False, 'quiz_mode': True}
