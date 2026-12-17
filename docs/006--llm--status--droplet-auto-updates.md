# Status: droplet auto-updates and Brevo reports

Spec: `docs/006--llm--droplet-auto-updates.md`

Runbook: `docs/006.1--llm--droplet-auto-updates-runbook.md`

Dec 17 handoff: [deployment recap and remaining verification](006.2--llm--droplet-auto-updates-recap.md).

## State

- [x] Discovery completed on the droplet (2026-12-09)
  - Ubuntu 24.04.5 LTS (noble), nginx from Ubuntu repos
  - unattended-upgrades installed, apt-daily-upgrade.timer active
  - no system MTA installed
- [x] Plan review completed
- [x] Repo files created
  - `system/auto-updates/sendmail-brevo-adapter`
  - `system/auto-updates/apt-daily-upgrade.service.d/10-dailykoan-brevo-mail.conf`
  - `system/auto-updates/apt.conf.d/55dailykoan-unattended-upgrades.template`
  - `docs/006.1--llm--droplet-auto-updates-runbook.md`
- Dec 17: operator confirmed backup and configured Brevo credentials. Adapter and configuration installed directly on the droplet.
- Synthetic report and one-off unattended-upgrade report delivered. Dry-run found no eligible packages.
- Manual reboot verified: kernel `6.8.0-155`, reboot flag cleared, app and timers healthy.
- Pending: verify the first normal timer-triggered report. Repository files have not been committed or pushed.

## Notes

- Auto-reboot is enabled at `03:00` UTC per operator decision.  This is a
  deliberate deviation from the spec's manual-reboot default.
- This change is Mode-1 (droplet configuration / observable only on the
  server), so the runbook is the verification path, not the local unit suite.
