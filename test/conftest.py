import pytest


@pytest.fixture
def de_ui_labels():
    """Explicit German resources for renderer tests, independent of site inputs."""
    return {"figure_label": "Abbildung", "table_label": "Tabelle", "morse_play_label": "Morsezeichen abspielen"}
