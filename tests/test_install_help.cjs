const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const test = require('node:test');
const vm = require('node:vm');

const template = readFileSync(new URL('../templates/index.html', `file://${__filename}`), 'utf8');
const handler = template.match(/        async toggleNotifications\(\) \{[\s\S]*?\n        \}/)[0];

/** Run the actual template handler with simulated browser capabilities. */
async function clickBell({ ios, standalone, hasWorker }) {
  const toasts = [];
  let prompts = 0;
  const state = {
    iosHelpVisible: false,
    isIOS: () => ios,
    isStandalone: () => standalone,
    showToast: (message) => toasts.push(message),
  };
  const { toggleNotifications } = vm.runInNewContext(`({${handler}})`, {
    navigator: hasWorker ? { serviceWorker: {} } : {},
    Notification: { requestPermission: async () => { prompts++; return 'denied'; } },
  });
  await toggleNotifications.call(state);
  return { help: state.iosHelpVisible, prompts, toasts };
}

test('uninstalled iOS shows help even without a worker and never requests permission', async () => {
  for (const hasWorker of [false, true]) {
    assert.deepEqual(await clickBell({ ios: true, standalone: false, hasWorker }), {
      help: true, prompts: 0, toasts: [],
    });
  }
});

test('installed iOS still requests permission', async () => {
  const result = await clickBell({ ios: true, standalone: true, hasWorker: true });
  assert.equal(result.help, false);
  assert.equal(result.prompts, 1);
});

test('unsupported non-iOS browser still shows the unsupported message', async () => {
  const result = await clickBell({ ios: false, standalone: false, hasWorker: false });
  assert.equal(result.help, false);
  assert.equal(result.prompts, 0);
  assert.match(result.toasts[0], /not supported/);
});
