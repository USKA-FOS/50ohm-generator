import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from jinja2 import Environment, FileSystemLoader
from mistletoe import Document

from hb_beta import diff_filter
from renderer.fifty_ohm_html_renderer import FiftyOhmHtmlRenderer
from src.build import Build
from src.config import Config


@pytest.fixture
def builder(tmp_path):
    pictures = tmp_path / 'drawings'
    pictures.mkdir()
    (pictures / '36.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg"><text>Oscilloscope</text></svg>')
    build = Build.__new__(Build)
    build.config = SimpleNamespace(
        p_data_solutions=tmp_path / 'solutions',
        p_data_pictures=pictures,
        p_build_pictures=tmp_path / 'output/pictures',
        show_rationale=True,
        hide_missing_questions=False,
    )
    question = {
        'question': 'Oscilloscope?',
        'answer_a': '2 ms',
        'answer_b': '4 ms',
        'answer_c': '1.5 ms',
        'answer_d': '3 ms',
        'picture_question': 36,
        'layout': '2',
    }
    build.questions = {'EI305': question, 'EI306': {**question, 'question': 'Frequency?'}}
    build.questions_upstream = {number: dict(value) for number, value in build.questions.items()}
    build.rationales_for_pruned = {}
    build.ui_labels = {}
    build.env = Environment(loader=FileSystemLoader(Path(__file__).resolve().parents[1] / 'templates'))
    build.env.filters['diff'] = diff_filter
    build.env.filters['shuffle_answers'] = lambda values: [
        {'content': value, 'correct': index == 0} for index, value in enumerate(values)
    ]
    build.env.globals['ui'] = lambda key: key
    return build


@pytest.mark.parametrize('template', ['html/question.html', 'html/solution_question.html', 'slide/question.html'])
def test_catalog_is_the_only_image_and_layout_source(builder, template):
    original = json.dumps(builder.questions, sort_keys=True)
    html = builder._Build__build_question('EI305', template)
    assert 'pictures/36.svg' in html
    assert 'Oscilloscope?' in html
    assert 'question-data-warning' not in html
    assert (builder.config.p_build_pictures / '36.svg').is_file()
    assert json.dumps(builder.questions, sort_keys=True) == original


def test_statement_layout_comes_from_catalog(builder):
    assert 'layout-2' in builder._Build__build_question('EI305')


@pytest.mark.parametrize('value', [None, [], {}, True, '../outside'])
@pytest.mark.parametrize('field', ['layout', 'picture_question', 'picture_a'])
def test_invalid_presentation_field_warns_and_continues(builder, field, value, capsys):
    builder.questions['EI305'][field] = value
    html = builder._Build__build_question('EI305')
    assert 'Oscilloscope?' in html
    assert field in capsys.readouterr().out
    assert 'question-data-warning' in html


def test_missing_layout_uses_standard_arrangement_with_warning(builder):
    del builder.questions['EI305']['layout']
    html = builder._Build__build_question('EI305')
    assert 'pictures/36.svg' in html
    assert 'layout-"' in html
    assert 'layout' in html


def test_explicit_empty_image_does_not_read_old_metadata(builder, tmp_path):
    for filename in ('metadata3b.json', 'metadata-ch.json'):
        (tmp_path / filename).write_text('{invalid JSON')
    builder.questions['EI305']['picture_question'] = ''
    builder.questions['EI305']['layout'] = ''
    html = builder._Build__build_question('EI305')
    assert '<img ' not in html
    assert 'question-data-warning' not in html


def test_partial_answer_images_keep_their_answer_positions(builder):
    builder.questions['EI305'].update({'picture_b': 36, 'answer_a': '', 'answer_b': ''})
    html = builder._Build__build_question('EI305')
    assert html.count('pictures/36.svg') == 2
    assert html.index('answer(this, false') < html.rindex('pictures/36.svg')


def test_missing_svg_has_placeholder_and_other_questions_still_render(builder, capsys):
    (builder.config.p_data_pictures / '36.svg').unlink()
    with FiftyOhmHtmlRenderer(question_renderer=builder._Build__build_question) as renderer:
        html = renderer.render(Document('[question:EI305]\n\n[question:EI306]\n\n[question:UNKNOWN]\n'))
    assert 'Oscilloscope?' in html
    assert 'Frequency?' in html
    assert 'UNKNOWN' in html
    assert 'built-in function input' not in html
    assert '? 36' in (builder.config.p_build_pictures / '36.svg').read_text()
    assert 'Picture #36 not found' in capsys.readouterr().out


def test_missing_answer_field_does_not_interrupt_rendering(builder):
    del builder.questions['EI305']['answer_c']
    html = builder._Build__build_question('EI305')
    assert 'Oscilloscope?' in html
    assert 'answer_c' in html


def test_image_only_filter_uses_validated_catalog_fields(builder):
    builder.config.hide_missing_questions = True
    builder.questions['EI305']['question'] = ''
    assert not builder._hide_question('EI305', 'section')
    builder.questions['EI305']['picture_question'] = {'invalid': True}
    assert builder._hide_question('EI305', 'section')


def test_question_catalog_filename_is_configurable(tmp_path):
    path = tmp_path / 'config.json'
    path.write_text(json.dumps({'input': 'input', 'questions': 'question_pool_ch-fr.json'}))
    config = Config(config_file=path)
    assert config.p_data_fragenkatalog == Path('input/contents/questions/question_pool_ch-fr.json')
    assert not hasattr(config, 'p_data_metadata')


@pytest.mark.parametrize('content', ['{invalid', 'null'])
def test_invalid_question_catalog_is_a_global_error(builder, tmp_path, content):
    path = tmp_path / 'catalog.json'
    path.write_text(content)
    with pytest.raises((ValueError, TypeError)):
        builder._Build__parse_katalog(path)


def test_missing_question_catalog_is_a_global_error(builder, tmp_path):
    with pytest.raises(FileNotFoundError):
        builder._Build__parse_katalog(tmp_path / 'missing.json')
