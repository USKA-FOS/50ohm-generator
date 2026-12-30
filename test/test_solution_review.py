"""Solution-page review links and the shared Markdown comparison script."""

import json
import re
import shutil
import subprocess
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from jinja2 import ChoiceLoader, DictLoader, Environment, FileSystemLoader

from src.build import Build
from src.config import Config

ROOT = Path(__file__).resolve().parents[1]


class ReviewLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a":
            for kind in ("btn-warning", "btn-info", "btn-diff"):
                if kind in attrs.get("class", "").split():
                    self.links[kind] = attrs["href"]


@pytest.mark.parametrize("language", ["de", "fr", "it"])
@pytest.mark.parametrize("enabled", [False, True])
@pytest.mark.parametrize("repository", [None, "", "https://example.invalid/content"])
def test_generated_solution_review_controls(tmp_path, monkeypatch, language, enabled, repository):
    source = tmp_path / language
    questions = source / "contents/questions"
    solutions = source / "contents/solutions"
    questions.mkdir(parents=True)
    solutions.mkdir()
    question = {
        "number": "AA101",
        "question": "A question?",
        "answer_a": "Correct answer",
        "answer_b": "Wrong answer B",
        "answer_c": "Wrong answer C",
        "answer_d": "Wrong answer D",
    }
    (questions / "fragenkatalog3b.json").write_text(
        json.dumps({"sections": [{"sections": [{"questions": [question]}]}]})
    )
    (questions / "metadata3b.json").write_text(json.dumps({"AA101": {"layout": "", "picture_a": ""}}))
    explanation = "An explanation with **emphasis** and $U = RI$.\n"
    (solutions / "AA101.md").write_text(explanation)
    config = {
        "language": language,
        "languages": ["de", "fr", "it"],
        "review_workflow": enabled,
        "generator_status": False,
    }
    if repository is not None:
        config["repo_base_url"] = repository
    (tmp_path / "config").mkdir()
    (tmp_path / "config/config.json").write_text(json.dumps(config))
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("OHM_REPO_BASE_URL", raising=False)
    monkeypatch.delenv("OHM_QUESTIONS_UPSTREAM", raising=False)
    output = tmp_path / "output"
    output.mkdir()
    conf = Config(content_path=str(source), build_path=str(output))
    conf.p_templates = ROOT / "templates"
    builder = Build(conf)
    builder.env.loader = ChoiceLoader([DictLoader({"html/page.html": "{{ content }}"}), builder.env.loader])
    builder.build_solutions()

    html = (output / "AA101.html").read_text()
    links = ReviewLinks()
    links.feed(html)
    assert ("btn-warning" in links.links) is (enabled and bool(repository))
    assert ("btn-info" in links.links) is (enabled and bool(repository))
    assert ("btn-diff" in links.links) is enabled
    if enabled:
        assert links.links["btn-diff"] == "diff.html?file=solutions/AA101.md"
        if repository:
            assert links.links["btn-warning"] == (
                f"{repository}/edit/review/{language}/main/contents/solutions/AA101.md"
            )
            feedback = urlsplit(links.links["btn-info"])
            assert f"{feedback.scheme}://{feedback.netloc}{feedback.path}" == f"{repository}/issues/new"
            query = parse_qs(feedback.query)
            assert query["template"] == [f"feedback-{language}.yml"]
            assert query["title"] == [f"[Review-Feedback] {language}/solutions/AA101.md"]
    assert "A question?" in html
    assert question["answer_a"] in html
    assert all(question[key] not in html for key in ("answer_b", "answer_c", "answer_d"))
    assert "<p>An explanation with <strong>emphasis</strong> and $U = RI$.</p>" in html
    assert (solutions / "AA101.md").read_text() == explanation
    assert "/api/widget/" not in html


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is needed for the browser script test")
@pytest.mark.parametrize("language", ["de", "fr", "it"])
@pytest.mark.parametrize("status", [200, 404])
def test_solution_comparison_uses_language_worktrees(language, status):
    env = Environment(loader=FileSystemLoader(ROOT / "templates"))
    html = env.get_template("html/diff.html").render(lang=language, ui=lambda key: key)
    script = re.search(r"<script>(.*?)</script>", html, re.DOTALL).group(1)
    harness = r"""
const assert = require('node:assert/strict');
const vm = require('node:vm');
const input = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
const requests = [];
const elements = {meta: {}, output: {children: [], appendChild(n) {this.children.push(n);}}};
const context = {
  URLSearchParams, window: {location: {search: '?file=solutions/AA101.md'}},
  document: {getElementById: id => elements[id], createElement: () => ({})},
  fetch: async (url, options) => {
    requests.push(url);
    assert.equal(options.cache, 'no-store');
    return {ok: input.status === 200, status: input.status,
      text: async () => url.includes('/original/') ? 'Original explanation' : 'Reviewed explanation'};
  },
  Diff: {diffWords: (old, current) => [{value: old, removed: true}, {value: current, added: true}]},
};
vm.runInNewContext(input.script, context);
setImmediate(() => {
  assert.deepEqual(requests, ['original', 'review'].map(kind =>
    `/50ohm-diff-worktrees/${input.language}/${kind}/contents/solutions/AA101.md`));
  if (input.status === 200) {
    assert.equal(elements.output.children[1].textContent, 'Reviewed explanation');
    assert.equal(elements.output.children[1].className, 'diff added');
  } else {
    assert.equal(elements.meta.textContent, 'diff_error' + requests[0] + ' — HTTP 404');
  }
});
"""
    subprocess.run(
        ["node", "-e", harness],
        input=json.dumps({"script": script, "language": language, "status": status}),
        text=True,
        capture_output=True,
        check=True,
    )


@pytest.mark.parametrize("language", ["de", "fr", "it"])
@pytest.mark.parametrize(
    "buttons",
    [
        {},
        {"edit": False},
        {"review_feedback": False},
        {"diff": False},
        {"edit": False, "review_feedback": False, "diff": False},
    ],
)
def test_solution_buttons_follow_independent_visibility_settings(language, buttons):
    env = Environment(loader=FileSystemLoader(ROOT / "templates"))
    html = env.get_template("html/solution.html").render(
        lang=language,
        ui=lambda key: key,
        review_workflow=True,
        repo="https://example.invalid/content",
        buttons=buttons,
        number="AA101",
        question="Question summary",
        solution="Solution explanation",
    )
    links = ReviewLinks()
    links.feed(html)
    expected = {
        css_class
        for setting, css_class in [
            ("edit", "btn-warning"),
            ("review_feedback", "btn-info"),
            ("diff", "btn-diff"),
        ]
        if buttons.get(setting, True)
    }
    assert set(links.links) == expected
    assert "Question summary" in html
    assert "Solution explanation" in html
