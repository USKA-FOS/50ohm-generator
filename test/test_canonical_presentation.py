import pytest

from src.config import Config
from src.latex_slides_build import LatexSlidesBuild


@pytest.mark.parametrize("legacy", [False, True])
def test_presentation_input_names(tmp_path, monkeypatch, legacy):
    monkeypatch.chdir(tmp_path)
    questions = tmp_path / "contents/questions"
    layouts = tmp_path / "contents/metadata"
    questions.mkdir(parents=True)
    layouts.mkdir()
    for path in [
        questions / ("metadata3b.json" if legacy else "metadata-ch.json"),
        layouts / ("question_layout.json" if legacy else "question_layout-ch.json"),
    ]:
        path.write_text("{}")
    config = Config(content_path=str(tmp_path))
    assert config.p_data_metadata.name == ("metadata3b.json" if legacy else "metadata-ch.json")
    assert config.p_data_question_metadata.name == ("question_layout.json" if legacy else "question_layout-ch.json")


def test_prefer_new_files_and_honor_explicit_configuration(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    questions = tmp_path / "contents/questions"
    layouts = tmp_path / "contents/metadata"
    questions.mkdir(parents=True)
    layouts.mkdir()
    for name in ["metadata3b.json", "metadata-ch.json"]:
        (questions / name).write_text("{}")
    for name in ["question_layout.json", "question_layout-ch.json"]:
        (layouts / name).write_text("{}")
    config = Config(content_path=str(tmp_path))
    assert config.p_data_metadata.name == "metadata-ch.json"
    assert config.p_data_question_metadata.name == "question_layout-ch.json"
    monkeypatch.setenv("OHM_QUESTION_LAYOUT_FILE", "custom-layout.json")
    monkeypatch.setenv("OHM_QUESTION_METADATA_FILE", "custom-metadata.json")
    config = Config(content_path=str(tmp_path))
    assert config.p_data_metadata.name == "custom-metadata.json"
    assert config.p_data_question_metadata.name == "custom-layout.json"


def test_rendering_scales_defaults_and_unused_sscale():
    builder = LatexSlidesBuild.__new__(LatexSlidesBuild)
    builder.questions = {
        "AA101": {"question": "Question", "number": "AA101", **{f"answer_{letter}": letter for letter in "abcd"}}
    }
    builder.metadata = {
        "AA101": {"picture_question": 57, **{f"picture_{letter}": i for i, letter in enumerate("abcd", 1)}}
    }
    builder.question_metadata = {"AA101": {"type": "QuestionPictureLeft", "qscale": 0.5, "ascale": 0.25, "sscale": 0.2}}
    first = builder._render_question("AA101")
    assert "\\QuestionPictureLeft{AA101}" in first
    assert "\\DARCimage{0.5\\linewidth}{57}" in first
    assert "\\DARCimage{0.25\\linewidth}{1}" in first
    builder.question_metadata["AA101"]["sscale"] = 0.9
    assert builder._render_question("AA101") == first
    builder.question_metadata = {}
    default = builder._render_question("AA101")
    assert "\\Question{AA101}" in default
    assert "\\DARCimage{1.0\\linewidth}{57}" in default
