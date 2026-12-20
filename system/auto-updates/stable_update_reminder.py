#!/usr/bin/python3
"""Send a read-only digest of pending Ubuntu Noble stable updates."""

from email.message import EmailMessage
from pathlib import Path
import subprocess
import time
from typing import NamedTuple

ADAPTER = '/usr/local/lib/dailykoan-auto-updates/sendmail-brevo-adapter'
STAMP = Path('/var/lib/apt/periodic/update-success-stamp')
MAX_CACHE_AGE = 3 * 86400
SECURITY = {('Ubuntu', 'noble-security'), ('UbuntuESM', 'noble-infra-security'),
            ('UbuntuESMApps', 'noble-apps-security')}


class Update(NamedTuple):
    """APT metadata for one stable-only upgrade candidate."""
    name: str
    installed: str
    available: str
    summary: str


def inventory(cache):
    """Return records for upgradable stable-only APT candidates, sorted by name."""
    updates = []
    for package in cache:
        if not package.is_upgradable:
            continue
        candidate = package.candidate
        origins = {(o.origin, o.archive) for o in candidate.origins if o.trusted}
        if ('Ubuntu', 'noble-updates') not in origins or origins & SECURITY:
            continue
        summary = ' '.join((candidate.summary or '').split()) or 'No package description'
        updates.append(Update(package.fullname, package.installed.version, candidate.version, summary))
    return sorted(updates, key=lambda update: update.name)


def format_digest(updates):
    """Render one plain-text block per package and a version-history hint."""
    count = len(updates)
    noun = 'update' if count == 1 else 'updates'
    headline = f'{count} Ubuntu stable {noun} available'
    packages = [
        f'{update.name}\n{update.summary}\n'
        f'  Installed: {update.installed}\n  Available: {update.available}'
        for update in updates
    ]
    body = '\n\n'.join([
        headline,
        'Nothing was installed. Automatic security updates are unchanged.\n'
        'APT candidates only; this is not an installation plan.',
        *packages,
        'What changed?\n'
        'Descriptions explain what each package does, not what changed.\n'
        'For version history, run `apt changelog PACKAGE` on the server.',
    ])
    return f'Daily Koan · {headline}', body + '\n'


def report(load_cache, stamp=STAMP, now=None):
    """Return a subject/body pair, or None for a fresh, empty inventory."""
    try:
        age = (time.time() if now is None else now) - stamp.stat().st_mtime
        if not 0 <= age <= MAX_CACHE_AGE:
            raise ValueError('APT metadata freshness stamp is stale or in the future')
        updates = inventory(load_cache())
    except (OSError, ValueError, RuntimeError, SystemError) as exc:
        return 'Daily Koan: stable update inventory unavailable', str(exc)
    return format_digest(updates) if updates else None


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
