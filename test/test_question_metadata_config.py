import json
from pathlib import Path

import pytest

from src.config import Config


@pytest.mark.parametrize(
    ("files", "explicit", "expected"),
    [
        ([], None, "metadata-ch.json"),
        (["metadata3b.json"], None, "metadata3b.json"),
        (["metadata-ch.json", "metadata3b.json"], None, "metadata-ch.json"),
        (["metadata3b.json"], "metadata-ch.json", "metadata-ch.json"),
        (["metadata-ch.json", "metadata3b.json"], "custom.json", "custom.json"),
    ],
)
def test_metadata_filename_selection(tmp_path, files, explicit, expected):
    source = tmp_path / "input"
    questions = source / "contents/questions"
    questions.mkdir(parents=True)
    for filename in files:
        (questions / filename).write_text("{}")
    settings = {"input": str(source)}
    if explicit:
        settings["question_metadata_file"] = explicit
    selected = tmp_path / "config.json"
    selected.write_text(json.dumps(settings))
    assert Config(config_file=str(selected)).p_data_metadata == questions / expected


def test_metadata_environment_selection(tmp_path, monkeypatch):
    config = tmp_path / "config.json"
    config.write_text('{"input": "data"}')
    monkeypatch.setenv("OHM_QUESTION_METADATA_FILE", "environment.json")
    assert Config(config_file=str(config)).p_data_metadata == Path("data/contents/questions/environment.json")
