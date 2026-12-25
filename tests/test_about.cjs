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
  const marker = { hidden: true };
  const links = Array.from({ length: 3 }, (_, index) => ({
    textContent: `Koan ${index}`,
    dataset: { position: index === 2 ? 1 : index + 1, count: index === 2 ? 1 : 2, collection: index === 2 ? 'B' : 'A' },
    after(node) { node.link = this; },
  }));
  const document = {
    getElementById(id) { return { 'position-meter': meter, 'saved-position': position, 'saved-marker': marker }[id]; },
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
  return { meter, position, links, marker };
}

test('both drawer links open the requested section; modified clicks keep their URL', () => {
  const reader = readFileSync(new URL('../templates/index.html', `file://${__filename}`), 'utf8');
  const handler = reader.match(/function openReaderDrawer\(event\) \{[\s\S]*?\n    \}/)[0];
  const panel = { opens: 0, scrollTop: 80, showModal() { this.opens++; } };
  const heading = { focus() { this.focused = true; }, scrollIntoView() { this.scrolled = true; } };
  const click = vm.runInNewContext(`${handler}; openReaderDrawer`, {
    document: { getElementById: id => ({ 'about-dialog': panel, 'koan-index-title': heading })[id] },
  });
  const event = section => ({ currentTarget: { dataset: { drawerSection: section } }, preventDefault() { this.prevented = true; } });
  const index = event('index');
  click(index);
  assert.ok(index.prevented && heading.focused && heading.scrolled);
  const about = event('about');
  click(about);
  assert.ok(about.prevented);
  assert.equal(panel.scrollTop, 0);
  const modified = { ...event('index'), ctrlKey: true };
  click(modified);
  assert.equal(modified.prevented, undefined);
  assert.equal(panel.opens, 2);
});

test('saved bookmark highlights the correct link and progress', () => {
  const { meter, position, links, marker } = displayBookmark('8');
  assert.equal(position.textContent, 'Bookmark: 2 of 2 in A · Koan 1');
  assert.equal(meter.max, 2);
  const other = displayBookmark('15');
  assert.equal(other.meter.max, 1);
  assert.equal(other.meter.value, 1);
  assert.equal(other.position.textContent, 'Bookmark: 1 of 1 in B · Koan 2');
  assert.equal(meter.value, 2);
  assert.equal(meter.hidden, false);
  assert.equal(marker.link, links[1]);
  assert.equal(marker.hidden, false);
});

test('missing stable slot never highlights a different koan', () => {
  assert.equal(displayBookmark('4').meter.hidden, true);
  assert.equal(displayBookmark('-1').meter.hidden, true);
});

test('missing, invalid or inaccessible bookmark is not falsely highlighted', () => {
  for (const [saved, blocked] of [[null, false], ['oops', false], ['1', true]]) {
    const { meter, marker } = displayBookmark(saved, blocked);
    assert.equal(meter.hidden, true);
    assert.equal(marker.hidden, true);
  }
});
