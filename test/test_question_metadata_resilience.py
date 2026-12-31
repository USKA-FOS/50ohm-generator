import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from jinja2 import Environment, FileSystemLoader
from mistletoe import Document

from hb_beta import diff_filter
from renderer.fifty_ohm_html_renderer import FiftyOhmHtmlRenderer
from src.build import Build


@pytest.fixture
def builder(tmp_path):
    pictures = tmp_path / 'drawings'
    pictures.mkdir()
    (pictures / '36.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg"><text>Oscilloscope</text></svg>')
    metadata = tmp_path / 'metadata.json'
    metadata.write_text('{}')
    build = Build.__new__(Build)
    build.config = SimpleNamespace(
        p_data_metadata=metadata,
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
def test_missing_metadata_renders_question_and_catalog_image(builder, template, capsys):
    original = json.dumps(builder.questions, sort_keys=True)
    html = builder._Build__build_question('EI305', template)
    assert 'pictures/36.svg' in html
    assert 'Oscilloscope?' in html
    assert '⚠ EI305: metadata' in html
    assert 'missing or invalid metadata' in capsys.readouterr().out
    assert (builder.config.p_build_pictures / '36.svg').is_file()
    assert json.dumps(builder.questions, sort_keys=True) == original


@pytest.mark.parametrize(
    'record',
    [
        {},
        None,
        [],
        {'layout': '', 'picture_a': ''},
        {'picture_question': {'invalid': True}},
    ],
)
def test_incomplete_metadata_does_not_interrupt_rendering(builder, record):
    builder.config.p_data_metadata.write_text(json.dumps({'EI305': record}))
    assert 'pictures/36.svg' in builder._Build__build_question('EI305')


def test_existing_explicit_image_reference_is_not_replaced(builder):
    builder.config.p_data_metadata.write_text(
        json.dumps(
            {
                'EI305': {
                    'layout': '',
                    'picture_question': '',
                    'picture_a': '',
                    'picture_b': '',
                    'picture_c': '',
                    'picture_d': '',
                }
            }
        )
    )
    html = builder._Build__build_question('EI305')
    assert '<img ' not in html
    assert 'question-data-warning' not in html
    assert 'layout-"' in html


def test_partial_answer_images_keep_their_answer_positions(builder):
    builder.questions['EI305'].update({'picture_b': 36, 'answer_a': '', 'answer_b': ''})
    builder.config.p_data_metadata.write_text(json.dumps({'EI305': {'layout': '', 'picture_question': ''}}))
    html = builder._Build__build_question('EI305')
    assert html.count('pictures/36.svg') == 1
    assert html.index('answer(this, false') < html.index('pictures/36.svg')


def test_missing_svg_has_visible_placeholder_and_other_questions_still_render(builder, capsys):
    (builder.config.p_data_pictures / '36.svg').unlink()
    with FiftyOhmHtmlRenderer(question_renderer=builder._Build__build_question) as renderer:
        html = renderer.render(Document('[question:EI305]\n\n[question:EI306]\n\n[question:UNKNOWN]\n'))
    assert 'Oscilloscope?' in html
    assert 'Frequency?' in html
    assert 'UNKNOWN' in html
    assert 'built-in function input' not in html
    placeholder = (builder.config.p_build_pictures / '36.svg').read_text()
    assert '? 36' in placeholder
    assert 'Picture #36 not found' in capsys.readouterr().out


def test_missing_answer_field_does_not_interrupt_rendering(builder):
    del builder.questions['EI305']['answer_c']
    html = builder._Build__build_question('EI305')
    assert 'Oscilloscope?' in html
    assert 'answer_c' in html


def test_image_only_filter_handles_null_metadata_entry(builder):
    builder.config.hide_missing_questions = True
    builder.questions['EI305'].update({'question': '', 'picture_question': None})
    builder.config.p_data_metadata.write_text(json.dumps({'EI305': None}))
    assert builder._hide_question('EI305', 'section')


@pytest.mark.parametrize('content', ['[]', 'null', '{invalid'])
def test_invalid_metadata_document_remains_a_build_error(builder, content):
    builder.config.p_data_metadata.write_text(content)
    with pytest.raises(ValueError, match='Question metadata must be a JSON object|Expecting property name'):
        builder._Build__build_question('EI305')


def test_missing_metadata_document_remains_a_build_error(builder):
    builder.config.p_data_metadata.unlink()
    with pytest.raises(FileNotFoundError):
        builder._Build__build_question('EI305')
