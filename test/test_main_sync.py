"""Integration regressions for upstream class badges and optional pool input."""

import json
import runpy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from jinja2 import ChoiceLoader, DictLoader

from src.build import Build
from src.config import Config

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("setting", [{}, {"questions_upstream": None}, {"questions_upstream": "old.json"}])
def test_optional_upstream_pool(tmp_path, monkeypatch, setting):
    (tmp_path / "config").mkdir()
    (tmp_path / "config/config.json").write_text(json.dumps({"input": "input/de", **setting}))
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("OHM_QUESTIONS_UPSTREAM", raising=False)
    conf = Config()
    expected = Path("input/de/contents/questions/old.json") if setting.get("questions_upstream") else None
    assert conf.p_data_fragenkatalog_upstream == expected


def test_entrypoint_uses_external_course_titles(monkeypatch):
    import src.build
    import src.config

    builder = MagicMock()
    titles = {"A": "External upgrade", "NE": "External beginner", "NEA": "External full"}
    builder.ui_labels = {"course_titles": titles}
    monkeypatch.setattr(src.config, "Config", SimpleNamespace)
    monkeypatch.setattr(src.build, "Build", lambda conf: builder)
    runpy.run_path(str(ROOT / "build.py"), run_name="__main__")
    calls = builder.build_unified_edition.call_args_list
    assert [call.args[1] for call in calls] == ["A", "NE", "NEA"]
    assert [call.args[2] for call in calls] == [titles[key] for key in ("A", "NE", "NEA")]
    assert all(call.args[3] == {"N": "HB3", "E": "HB3", "A": "HB9"} for call in calls)
    builder.build_question_index.assert_called_once()


@pytest.mark.parametrize("language", ["de", "fr", "it"])
def test_badges_numbering_in_all_editions(tmp_path, monkeypatch, language):
    source = tmp_path / language
    for rel in ["toc", "contents/chapters", "contents/questions", "contents/sections", "contents/slides"]:
        (source / rel).mkdir(parents=True, exist_ok=True)
    sections = [{"ident": level, "title": level, "class": level, "video_url": None} for level in "NEA"]
    chapters = [
        {
            "ident": "chapter" + level,
            "title": "Chapter " + level,
            "video_url": None,
            "sections": [section],
        }
        for level, section in zip("NEA", sections, strict=True)
    ]
    (source / "toc/HB.json").write_text(json.dumps({"chapters": chapters}))
    (source / "contents/questions/fragenkatalog3b.json").write_text('{"sections": []}')
    for level in "NEA":
        (source / f"contents/chapters/chapter{level}.md").write_text(f"Lead *{level}* über Grüße.\n", encoding="utf-8")
        (source / f"contents/sections/{level}.md").write_text("$U = R I$.\n")
        (source / f"contents/slides/{level}.md").write_text("Example\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("OHM_QUESTIONS_UPSTREAM", raising=False)
    conf = Config(content_path=str(source), build_path=str(tmp_path / "output"))
    conf.config["repo_base_url"] = None
    conf.p_templates = ROOT / "templates"
    builder = Build(conf)
    builder.env.loader = ChoiceLoader(
        [
            DictLoader(
                {
                    "html/page.html": "{{ content }}",
                    "slide/slide.html": "{{ content }}",
                    "slide/help.html": "Help",
                    "slide/next.html": "Next",
                }
            ),
            builder.env.loader,
        ]
    )
    for edition in ["A", "NE", "NEA"]:
        builder.build_unified_edition("HB.json", edition, "Localized " + language, {"N": "HB3", "E": "HB3", "A": "HB9"})
        for index, level in enumerate("NEA", 1):
            chapter = (conf.p_build / f"{edition}_chapter_chapter{level}.html").read_text()
            badge = "HB9" if level == "A" else "HB3"
            assert f">{index}. Chapter {level}</h1>" in chapter
            assert f"<p>Lead <em>{level}</em> über Grüsse.</p>" in chapter
            assert "<p><p>" not in chapter
            assert f'class="badge {badge}"' in chapter
            section = conf.p_build / f"{edition}_{level}.html"
            assert section.exists() is (level in edition)
            if section.exists():
                html = section.read_text()
                assert f'>{index}.1 {level}<span class="badge {badge}"' in html
                assert "<p>$U = R I$.</p>" in html
        index_html = (conf.p_build / f"{edition}_course_index.html").read_text()
        if edition != "NEA":
            assert "(HB3)" in index_html if edition == "A" else "(HB9)" in index_html
