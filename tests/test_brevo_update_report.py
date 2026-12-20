"""Exercise MIME-to-Brevo payload formatting without contacting Brevo."""
from email import charset, policy
from email.message import EmailMessage, Message
from email.parser import BytesParser
import os
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


ADAPTER = Path(__file__).resolve().parents[1] / 'system/auto-updates/sendmail-brevo-adapter'
build_payload = runpy.run_path(str(ADAPTER))['build_payload']


def mail_payload(message):
    """Parse the generated MIME and call the real adapter with fake credentials."""
    with TemporaryDirectory() as directory:
        for name, value in {
            'brevo_api_key': 'test-only',
            'brevo_sender': 'updates@example.test',
            'brevo_recipient': 'operator@example.test',
        }.items():
            (Path(directory) / name).write_text(value, encoding='utf-8')
        parsed = BytesParser(policy=policy.default).parsebytes(message.as_bytes())
        with patch.dict(os.environ, {'CREDENTIALS_DIRECTORY': directory}):
            payload, _ = build_payload(parsed)
            return payload


def ubuntu_message(subject, body):
    """Use the same MIME construction and body encoding as unattended-upgrades."""
    message = Message()
    message['Subject'] = subject
    message['From'] = 'updates@example.test'
    message['To'] = 'operator@example.test'
    message['Auto-Submitted'] = 'auto-generated'
    encoding = charset.Charset('utf-8')
    encoding.body_encoding = charset.QP
    message.set_payload(body, encoding)
    return message


class SecurityEmailTests(unittest.TestCase):
    def test_success_lists_packages_and_preserves_logs(self):
        log = ('Package installation log:\n dpkg output\n\n'
               'Unattended-upgrades log:\n Ubuntu output\n')
        payload = mail_payload(ubuntu_message(
            'unattended-upgrades result for droplet: SUCCESS',
            'Unattended upgrade result: All upgrades installed\n\n'
            'Packages that were upgraded:\n libc6:amd64\n rsync\n\n' + log,
        ))
        self.assertEqual(payload['subject'], 'Daily Koan · Security updates: Success')
        self.assertIn('Packages that were upgraded (2):\n  - libc6:amd64\n  - rsync',
                      payload['textContent'])
        self.assertTrue(payload['textContent'].endswith(log))

    def test_failure_preserves_reboot_warning_and_held_groups(self):
        payload = mail_payload(ubuntu_message(
            '[package on hold][reboot required] unattended-upgrades result for droplet: FAILURE',
            'Unattended upgrade result: A package could not be upgraded\n\n'
            'Warning: A reboot is required to complete this upgrade, or a previous one.\n\n'
            'Packages that attempted to upgrade:\n openssh-server\n\n'
            'Packages with upgradable origin but kept back:\n Ubuntu:noble-security:\n  libc6\n\n'
            'Unattended-upgrades log:\n Failure details\n',
        ))
        self.assertEqual(payload['subject'],
                         'Daily Koan · Security updates: Failure · Reboot required · Packages held')
        self.assertIn('Warning: A reboot is required', payload['textContent'])
        self.assertIn('Packages that attempted to upgrade (1):\n  - openssh-server',
                      payload['textContent'])
        self.assertIn('Ubuntu:noble-security:\n  libc6', payload['textContent'])
        self.assertNotIn('Packages that were upgraded', payload['textContent'])

    def test_no_updates_does_not_invent_a_package_list(self):
        payload = mail_payload(ubuntu_message(
            'unattended-upgrades result for droplet: SUCCESS',
            'Unattended upgrade result: No packages found that can be upgraded unattended\n\n'
            'Unattended-upgrades log:\n Nothing to do\n',
        ))
        self.assertIn('No packages found', payload['textContent'])
        self.assertNotIn('Packages that were upgraded', payload['textContent'])

    def test_unknown_template_is_forwarded_verbatim(self):
        subject = 'unattended-upgrades result for droplet: SUCCESS'
        body = 'An unrecognized report template\n'
        payload = mail_payload(ubuntu_message(subject, body))
        self.assertEqual(payload['subject'], subject)
        self.assertEqual(payload['textContent'], body)

    def test_incomplete_report_with_only_install_log_is_unchanged(self):
        subject = 'unattended-upgrades result for droplet: SUCCESS'
        body = ('Unattended upgrade result: All upgrades installed\n\n'
                'Package installation log:\n dpkg output\n')
        payload = mail_payload(ubuntu_message(subject, body))
        self.assertEqual(payload['subject'], subject)
        self.assertEqual(payload['textContent'], body)

    def test_monthly_digest_passes_through_unchanged(self):
        message = EmailMessage()
        message['Subject'] = 'Daily Koan · 1 Ubuntu stable update available'
        body = 'nginx\n  Installed: 1\n  Available: 2\n'
        message.set_content(body)
        payload = mail_payload(message)
        self.assertEqual(payload['subject'], str(message['Subject']))
        self.assertEqual(payload['textContent'], body)
