#!/usr/bin/python3
"""Send a read-only digest of pending Ubuntu Noble stable updates."""

from email.message import EmailMessage
from pathlib import Path
import subprocess
import time

ADAPTER = '/usr/local/lib/dailykoan-auto-updates/sendmail-brevo-adapter'
STAMP = Path('/var/lib/apt/periodic/update-success-stamp')
MAX_CACHE_AGE = 3 * 86400
SECURITY = {('Ubuntu', 'noble-security'), ('UbuntuESM', 'noble-infra-security'),
            ('UbuntuESMApps', 'noble-apps-security')}


def inventory(cache):
    """Return sorted digest lines for upgradable stable-only APT candidates."""
    lines = []
    for package in cache:
        if not package.is_upgradable:
            continue
        candidate = package.candidate
        origins = {(o.origin, o.archive) for o in candidate.origins if o.trusted}
        if ('Ubuntu', 'noble-updates') not in origins or origins & SECURITY:
            continue
        summary = ' '.join((candidate.summary or '').split()) or 'No package description'
        lines.append(f'{package.fullname}: {package.installed.version} → {candidate.version} — {summary}')
    return sorted(lines)


def report(load_cache, stamp=STAMP, now=None):
    """Return a subject/body pair, or None for a fresh, empty inventory."""
    try:
        age = (time.time() if now is None else now) - stamp.stat().st_mtime
        if not 0 <= age <= MAX_CACHE_AGE:
            raise ValueError('APT metadata freshness stamp is stale or in the future')
        lines = inventory(load_cache())
    except (OSError, ValueError, RuntimeError, SystemError) as exc:
        return 'Daily Koan: stable update inventory unavailable', str(exc)
    if not lines:
        return None
    return (
        f'Daily Koan: {len(lines)} pending Ubuntu stable update(s)',
        'APT candidates, not an installation plan. Descriptions explain what each package does.\n\n'
        + '\n'.join(lines)
        + '\n\nFor version-specific changes, use apt changelog PACKAGE on the server.\n',
    )


def main():
    """Read the Ubuntu system APT cache and send via the installed adapter."""
    import apt

    digest = report(apt.Cache)
    if digest is None:
        print('No pending Ubuntu stable-only candidates')
        return
    subject, body = digest
    message = EmailMessage()
    message['Subject'] = subject
    message.set_content(body)
    subprocess.run([ADAPTER, '-t'], input=message.as_bytes(), check=True)


if __name__ == '__main__':
    main()
