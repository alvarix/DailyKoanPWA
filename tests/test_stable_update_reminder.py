"""Offline tests for the reminder's APT metadata boundary."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace as Record
import unittest

path = Path(__file__).resolve().parents[1] / 'system/auto-updates/stable_update_reminder.py'
spec = importlib.util.spec_from_file_location('stable_update_reminder', path)
if spec is None or spec.loader is None:
    raise ImportError(f'Cannot load reminder from {path}')
reminder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reminder)


def package(name, *archives):
    """Construct the subset of python-apt metadata used by the inventory."""
    origins = [Record(origin='Ubuntu', archive=a, trusted=True) for a in archives]
    return Record(fullname=name, is_upgradable=True, installed=Record(version='1'),
                  candidate=Record(version='2', summary='Sample package', origins=origins))


class ReminderTests(unittest.TestCase):
    def test_stable_only_and_sorted(self):
        updates = reminder.inventory([
            package('z', 'noble-updates'),
            package('ignored', 'noble-updates', 'noble-security'),
            package('a', 'noble-updates'),
        ])
        self.assertEqual([update.name for update in updates], ['a', 'z'])

    def test_report_stacks_package_details_with_a_count(self):
        stamp = Record(stat=lambda: Record(st_mtime=100))
        nginx = package('nginx', 'noble-updates')
        nginx.candidate.summary = 'High-performance\n  web server'
        subject, body = reminder.report(
            lambda: [package('rsync', 'noble-updates'), nginx], stamp, now=101,
        )
        self.assertEqual(subject, 'Daily Koan · 2 Ubuntu stable updates available')
        self.assertTrue(body.startswith('2 Ubuntu stable updates available\n\nNothing was installed.'))
        self.assertIn(
            '\n\nnginx\nHigh-performance web server\n  Installed: 1\n  Available: 2'
            '\n\nrsync\nSample package\n  Installed: 1\n  Available: 2\n\n', body,
        )
        self.assertIn('APT candidates only; this is not an installation plan.', body)
        self.assertIn('apt changelog PACKAGE', body)

    def test_single_package_without_description(self):
        stamp = Record(stat=lambda: Record(st_mtime=100))
        nginx = package('nginx', 'noble-updates')
        nginx.candidate.summary = ''
        subject, body = reminder.report(lambda: [nginx], stamp, now=101)
        self.assertEqual(subject, 'Daily Koan · 1 Ubuntu stable update available')
        self.assertIn('\nnginx\nNo package description\n', body)

    def test_fresh_empty_skips_email(self):
        stamp = Record(stat=lambda: Record(st_mtime=100))
        self.assertIsNone(reminder.report(list, stamp, now=101))

    def test_stale_metadata_warns_without_opening_cache(self):
        stamp = Record(stat=lambda: Record(st_mtime=100))
        digest = reminder.report(lambda: self.fail('stale cache opened'), stamp,
                                 now=101 + reminder.MAX_CACHE_AGE)
        self.assertIn('unavailable', digest[0])
        self.assertIn('stale', digest[1])
