const assert = require('node:assert/strict');
const fs = require('node:fs');
const test = require('node:test');
const vm = require('node:vm');

const template = fs.readFileSync(new URL('../templates/index.html', `file://${__filename}`), 'utf8');
const app = template.match(/    function koanApp\(\) \{[\s\S]*?\n    \}/)[0]
  .replace('{{ notification_cases | tojson }}', JSON.stringify({ 42: { title: 'Chosen title', body: 'Chosen case' } }))
  .replace(/\{\{[^}]+\}\}/g, 'null');

/** Exercise the reader's bookmark and notification snapshot using local-only storage. */
function reader(blocked = false) {
  const values = new Map([['dk-index', '8'], ['dk-mode', 'daily']]);
  const snapshot = {};
  const localStorage = {
    getItem: key => values.get(key) ?? null,
    setItem(key, value) { if (blocked) throw Error('blocked'); values.set(key, value); },
  };
  const state = vm.runInNewContext(`${app}\nkoanApp()`, {
    localStorage, Response, showSavedPosition() {},
    caches: { async open() { return { async put(path, response) { snapshot[path] = await response.json(); } }; } },
  });
  state.readingSlots = [42, 8];
  state.showToast = text => { state.feedback = text; };
  return { state, values, snapshot };
}

test('explicit save switches Daily to Hold and snapshots the chosen slot', async () => {
  const { state, values, snapshot } = reader();
  await state.setBookmarkHere(42);
  assert.equal(values.get('dk-index'), '42');
  assert.equal(values.get('dk-mode'), 'held');
  assert.equal(state.mode, 'held');
  assert.deepEqual(snapshot['/__dk_notification__'], { mode: 'held', title: 'Chosen title', body: 'Chosen case' });
});

test('blocked storage does not report a successful save', async () => {
  const { state, values, snapshot } = reader(true);
  await state.setBookmarkHere(42);
  assert.equal(values.get('dk-index'), '8');
  assert.equal(state.mode, 'daily');
  assert.match(state.feedback, /could not save/i);
  assert.deepEqual(snapshot, {});
});
