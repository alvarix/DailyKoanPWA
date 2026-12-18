# 009 — Mobile install help status

The existing iOS help popup now takes priority over the generic unsupported-browser message. This changes only which message an uninstalled iOS visitor sees; it does not change notification delivery, permissions, or subscriptions.

Local regression: `node --test tests/test_install_help.cjs` simulates installed and uninstalled iOS, plus unsupported non-iOS. Mode 1 acceptance is still pending: after deploying and verifying the live worker, tap the bell in an iPhone browser tab and confirm install instructions appear without a permission prompt. Leave the existing Home Screen install and subscription intact. No deploy in this session.
