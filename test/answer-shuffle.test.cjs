const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

test('browser shuffle keeps each complete answer, correctness and image together', () => {
  const script = fs.readFileSync(path.join(__dirname, '../assets/script.js'), 'utf8');
  const end = script.indexOf('document.addEventListener("DOMContentLoaded"');
  assert.ok(end > 0);
  const math = Object.create(Math);
  let seed = 19;
  math.random = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const context = vm.createContext({Math: math});
  vm.runInContext(script.slice(0, end), context);
  const positions = new Set();
  for (let iteration = 0; iteration < 30; iteration++) {
    const originals = Array.from({length: 4}, (_, id) => ({id, correct: id === 0, image: `${id}.svg`}));
    const element = {
      children: [...originals],
      appendChild(child) {
        assert.ok(this.children.includes(child));
        this.children.splice(this.children.indexOf(child), 1);
        this.children.push(child);
      }
    };
    context.shuffleChildren(element);
    assert.deepEqual(element.children.map(answer => answer.id).sort(), [0, 1, 2, 3]);
    for (const answer of element.children) assert.equal(answer, originals[answer.id]);
    assert.equal(element.children.filter(answer => answer.correct).length, 1);
    positions.add(element.children.findIndex(answer => answer.correct));
  }
  assert.ok(positions.size > 1);
});
