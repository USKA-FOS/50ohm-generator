import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from jinja2 import Environment, FileSystemLoader


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is needed for the browser script test")
@pytest.mark.parametrize("language", ["de", "fr", "it"])
@pytest.mark.parametrize("markdown", ["sections/kondensator_1.md", "chapters/erste_schritte.md"])
def test_review_diff_loads_fresh_text_and_localizes_messages(language, markdown):
    labels = {
        "diff_heading": f"Heading {language}",
        "diff_loading": f"Loading {language}",
        "diff_missing_file": f"Missing '{language}' file",
        "diff_error": f"Error '{language}': ",
    }
    env = Environment(loader=FileSystemLoader(Path(__file__).resolve().parents[1] / "templates"))
    html = env.get_template("html/diff.html").render(lang=language, ui=labels.get)
    assert f"<h1>{labels['diff_heading']}</h1>" in html
    assert f'<div id="meta">{labels["diff_loading"]}</div>' in html
    script = re.search(r"<script>(.*?)</script>", html, re.DOTALL).group(1)
    harness = r"""
const assert = require('node:assert/strict');
const vm = require('node:vm');
const input = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
async function render(search, revision, status = 200) {
  const elements = {meta: {}, output: {children: [], appendChild(n) {this.children.push(n);}}};
  const requests = [];
  const context = {
    URLSearchParams, window: {location: {search}},
    document: {getElementById: id => elements[id], createElement: () => ({})},
    fetch: async (url, options) => {
      requests.push(url);
      assert.equal(options.cache, 'no-store');
      return {ok: status === 200, status, text: async () => url.includes('/original/') ? 'old' : revision};
    },
    Diff: {diffWords: (old, current) => [{value: old, removed: true}, {value: current, added: true}]},
  };
  vm.runInNewContext(input.script, context);
  await new Promise(resolve => setImmediate(resolve));
  return {elements, requests};
}
(async () => {
  for (const revision of ['TEST', 'TEST_1']) {
    const result = await render(`?file=${input.markdown}`, revision);
    assert.deepEqual(result.requests, ['original', 'review'].map(kind =>
      `/50ohm-diff-worktrees/${input.language}/${kind}/contents/${input.markdown}`));
    assert.equal(result.elements.output.children[1].textContent, revision);
    assert.equal(result.elements.output.children[1].className, 'diff added');
  }
  const missing = await render('', '');
  assert.equal(missing.requests.length, 0);
  assert.equal(missing.elements.meta.textContent, input.labels.diff_missing_file);
  const failed = await render(`?file=${input.markdown}`, '', 404);
  const missingUrl = `/50ohm-diff-worktrees/${input.language}/original/contents/${input.markdown}`;
  assert.equal(failed.elements.meta.textContent, input.labels.diff_error + `${missingUrl} — HTTP 404`);
})().catch(error => {console.error(error); process.exitCode = 1;});
"""
    subprocess.run(
        ["node", "-e", harness],
        input=json.dumps({"script": script, "language": language, "labels": labels, "markdown": markdown}),
        text=True,
        check=True,
        capture_output=True,
    )
