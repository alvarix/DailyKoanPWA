const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const test = require('node:test');
const vm = require('node:vm');

const template = readFileSync(new URL('../templates/index.html', `file://${__filename}`), 'utf8');
const app = template.match(/    function koanApp\(\) \{[\s\S]*?\n    \}/)[0]
  .replace(/\{\{[^}]+\}\}/g, 'null');

/** Run the reader's actual push logic with a stub browser and server. */
function browser({ ios = false, standalone = false, hasWorker = true,
  permission = 'granted', decision = 'denied', local = false } = {}) {
  const calls = { prompts: 0, creations: 0, removals: 0, posts: [], toasts: [] };
  const server = { status: 201, offline: false, registered: false };
  const sub = {
    endpoint: 'https://push.example.test/fixture',
    toJSON() { return { endpoint: this.endpoint, keys: { p256dh: 'key', auth: 'auth' } }; },
    async unsubscribe() { calls.removals++; local = false; return true; },
  };
  const pushManager = {
    async getSubscription() { return local ? sub : null; },
    async subscribe() { calls.creations++; local = true; return sub; },
  };
  const navigator = { userAgent: ios ? 'iPhone' : 'Desktop' };
  if (hasWorker) navigator.serviceWorker = { ready: Promise.resolve({ pushManager }) };
  const notification = {
    permission,
    async requestPermission() { calls.prompts++; this.permission = decision; return decision; },
  };
  const state = vm.runInNewContext(`${app}\nkoanApp()`, {
    navigator, Notification: notification, AbortController, setTimeout, clearTimeout,
    window: { matchMedia: () => ({ matches: standalone }) }, document: { referrer: '' },
    async fetch(path, options) {
      calls.posts.push(path);
      if (server.offline) throw new TypeError('offline');
      const ok = server.status >= 200 && server.status < 300;
      if (ok) {
        const data = JSON.parse(options.body);
        assert.equal(data.endpoint, sub.endpoint);
        server.registered = path === '/api/subscribe';
      }
      return { ok, status: server.status };
    },
  });
  state.vapidPublicKey = 'test';
  state.urlBase64ToUint8Array = () => new Uint8Array();
  state.showToast = (message) => calls.toasts.push(message);
  return { state, calls, server };
}

test('uninstalled iOS shows help even without a worker and never requests permission', async () => {
  for (const hasWorker of [false, true]) {
    const { state, calls } = browser({ ios: true, hasWorker, permission: 'default' });
    await state.toggleNotifications();
    assert.equal(state.iosHelpVisible, true);
    assert.equal(calls.prompts, 0);
    assert.deepEqual(calls.toasts, []);
  }
});

test('installed iOS still requests permission after a tap', async () => {
  const { state, calls } = browser({ ios: true, standalone: true, permission: 'default' });
  await state.checkSubscription();
  assert.equal(calls.prompts, 0);
  await state.toggleNotifications();
  assert.equal(state.iosHelpVisible, false);
  assert.equal(calls.prompts, 1);
  assert.equal(state.notificationStatus, 'Blocked');
  assert.deepEqual(calls.posts, []);
});

test('unsupported non-iOS browser still shows the unsupported message', async () => {
  const { state, calls } = browser({ hasWorker: false });
  await state.toggleNotifications();
  assert.equal(state.iosHelpVisible, false);
  assert.equal(calls.prompts, 0);
  assert.match(calls.toasts[0], /not supported/);
});

test('launch repairs a missing server record without prompting or subscribing again', async () => {
  const { state, calls, server } = browser({ ios: true, standalone: true, local: true });
  assert.equal(server.registered, false);
  await state.checkSubscription();
  assert.equal(state.subscribed, true);
  assert.equal(server.registered, true);
  assert.deepEqual(calls.posts, ['/api/subscribe']);
  assert.equal(calls.creations, 0);
  assert.equal(calls.prompts, 0);
});

test('launch never registers a denied or intentionally disabled subscription', async () => {
  for (const options of [{ local: true, permission: 'denied' }, { local: false }]) {
    const { state, calls } = browser(options);
    await state.checkSubscription();
    assert.equal(state.subscribed, false);
    assert.deepEqual(calls.posts, []);
    assert.equal(calls.prompts, 0);
    assert.equal(calls.creations, 0);
  }
});

test('failed initial registration stays unverified and a second tap retries the same subscription', async () => {
  const { state, calls, server } = browser();
  server.status = 500;
  await state.toggleNotifications();
  assert.equal(state.notificationStatus, 'Unverified');
  assert.equal(state.subscribed, false);
  assert.equal(server.registered, false);
  assert.equal(state.hasLocalPush, true);
  server.status = 201;
  await state.toggleNotifications();
  assert.equal(state.subscribed, true);
  assert.equal(calls.creations, 1);
  assert.equal(calls.removals, 0);
  assert.deepEqual(calls.posts, ['/api/subscribe', '/api/subscribe']);
});

test('offline launch stays unverified; an offline opt-out does not reconcile later', async () => {
  const { state, calls, server } = browser({ local: true });
  server.offline = true;
  await state.checkSubscription();
  assert.equal(state.notificationStatus, 'Unverified');
  assert.equal(state.subscribed, false);
  await state.toggleNotifications(true);
  assert.equal(state.notificationStatus, 'Off');
  assert.equal(calls.removals, 1);
  server.offline = false;
  await state.checkSubscription();
  assert.deepEqual(calls.posts, ['/api/subscribe', '/api/unsubscribe']);
  assert.equal(calls.creations, 0);
  assert.equal(state.subscribed, false);
});

test('overlapping checks and taps do not start another push operation', async () => {
  const { state, calls } = browser({ local: true });
  const launch = state.checkSubscription();
  await Promise.all([launch, state.checkSubscription(), state.toggleNotifications()]);
  assert.deepEqual(calls.posts, ['/api/subscribe']);
  assert.equal(calls.removals, 0);
  assert.equal(state.subscribed, true);
  assert.equal(state.notificationBusy, false);
});
