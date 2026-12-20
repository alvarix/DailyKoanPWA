const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const test = require('node:test');
const vm = require('node:vm');

const template = readFileSync(new URL('../templates/_about_content.html', `file://${__filename}`), 'utf8');
const script = template.match(/function showSavedPosition\(\) \{[\s\S]*?\n\s*showSavedPosition\(\);/)[0];

/** Exercise the page's real bookmark display with a small DOM fixture. */
function displayBookmark(saved, blocked = false) {
  const meter = { max: 3, value: 0, hidden: true };
  const position = { textContent: 'No saved position on this device.' };
  const links = Array.from({ length: 3 }, (_, index) => ({
    textContent: `Koan ${index}`,
    dataset: { position: index + 1 },
    suffix: '',
    insertAdjacentText(_where, text) { this.suffix += text; },
  }));
  const document = {
    getElementById(id) { return id === 'position-meter' ? meter : position; },
    querySelector(selector) {
      const match = selector.match(/data-koan-index="(\d+)"/);
      const slots = [42, 8, 15];
      return match ? links[slots.indexOf(Number(match[1]))] || null : null;
    },
  };
  const localStorage = {
    getItem() { if (blocked) throw Error('blocked'); return saved; },
    setItem() { throw Error('About must not write the bookmark'); },
  };
  vm.runInNewContext(script, { document, localStorage });
  return { meter, position, links };
}

test('saved bookmark highlights the correct link and progress', () => {
  const { meter, position, links } = displayBookmark('8');
  assert.equal(position.textContent, 'Saved koan: 2 of 3 in this app · Koan 1');
  assert.equal(meter.value, 2);
  assert.equal(meter.hidden, false);
  assert.equal(links[1].suffix, ' (saved)');
});

test('missing stable slot never highlights a different koan', () => {
  assert.equal(displayBookmark('4').meter.hidden, true);
  assert.equal(displayBookmark('-1').meter.hidden, true);
});

test('missing, invalid or inaccessible bookmark is not falsely highlighted', () => {
  for (const [saved, blocked] of [[null, false], ['oops', false], ['1', true]]) {
    const { meter, links } = displayBookmark(saved, blocked);
    assert.equal(meter.hidden, true);
    assert.ok(links.every(link => link.suffix === ''));
  }
});
