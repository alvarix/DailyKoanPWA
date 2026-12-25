#!/usr/bin/env bash
# Run on the droplet as the koan user, from any directory:
#
#   sudo -u koan bash /opt/dailykoan/commands.sh help
#       List available commands.
#
#
#   sudo -u koan bash /opt/dailykoan/commands.sh trigger-push 10
#
#       Send one test push to subscription 10 without changing daily dedupe.
#
#   sudo -u koan bash /opt/dailykoan/commands.sh trace 10
#
#       Read the 12 latest trace rows for subscription 10; sends nothing.
# Replace 10 with the intended subscription ID. No command broadcasts.
#
#
#
#
#
set -euo pipefail

usage() {
  printf '%s\n' 'Usage: bash commands.sh trigger-push SUBSCRIPTION_ID' \
    '       bash commands.sh trace SUBSCRIPTION_ID' \
    '       bash commands.sh help'
}

case ${1:-help} in
  help|-h|--help) usage; exit 0 ;;
  trigger-push|trace) ;;
  *) usage >&2; exit 2 ;;
esac

if [[ $# != 2 || ! $2 =~ ^[1-9][0-9]{0,17}$ ]]; then
  printf '%s\n' 'An explicit positive subscription ID is required.' >&2
  usage >&2
  exit 2
fi

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
case $1 in
  trigger-push)
    exec venv/bin/python - "$2" <<'PY'
import sys
from contextlib import closing

from koan_selector import connect, daily_index, load_koans
from push_sender import VAPID_PRIVATE_PATH, build_payload, traced_send

# Read exactly one subscription; leave scheduling and daily dedupe untouched.
with closing(connect()) as db:
    subscription = db.execute(
        "SELECT endpoint, p256dh, auth, id FROM subscriptions WHERE id = ?",
        (int(sys.argv[1]),),
    ).fetchone()
if subscription is None:
    sys.exit("Subscription ID not found; no push sent.")
koans = load_koans()
daily = koans[daily_index(len(koans))]
payload = build_payload(daily["koan_text"], daily["title"])
result = traced_send(subscription, payload, VAPID_PRIVATE_PATH)
print("accepted" if result is True else "gone" if result is False else "failed")
sys.exit(0 if result is True else 1)
PY
    ;;
  trace)
    if [[ $(sqlite3 -readonly subscriptions.db "SELECT COUNT(*) FROM sqlite_master WHERE type = 'table' AND name = 'push_trace';") == 0 ]]; then
      printf '%s\n' 'No trace table yet. No traced send has initialized it.'
      exit 0
    fi
    # The argument is interpolated only after the decimal-only validation above.
    exec sqlite3 -readonly -header -column subscriptions.db "
      SELECT datetime(attempted_at, 'unixepoch') AS attempt_utc,
             outcome, received_at IS NOT NULL AS worker_received,
             display_requested_at IS NOT NULL AS display_ok,
             display_failed_at IS NOT NULL AS display_failed
      FROM push_trace WHERE subscription_id = $2
      ORDER BY attempted_at DESC LIMIT 12;"
    ;;
esac
