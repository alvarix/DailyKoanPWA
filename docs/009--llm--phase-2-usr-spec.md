# 009 — Alvar’s test checklist

**Test `feat/009-reader-improvements` first, in the root checkout:** `/Users/alvarsirlin/Sites/apps/DailyKoanPWA`. Run `pwd`, `git branch --show-current`, and `git status --short` there. Start the server from this directory. The drawer and bookmark work is intended for local `main`; merging does not publish it.

**Not the current target:** `.tmp/numbered-koan-contents` is a preserved detached worktree of the already merged and deleted local branch; `.tmp/main-ops` is the `main` worktree. Do not switch either worktree, stop its server, or merge its work as part of this test. Production is not running this candidate. No reinstall, cleared site data, or forced push failure is needed.

## Gate 1 — Local feature acceptance (`feat/009-reader-improvements`)

- [ ] **Reader and drawer.** Open the reader in a browser tab. The cat favicon should appear, `an alfApp` should open `https://alvarsirlin.com`, and **About & koan index** should be the first item below the Settings heading.
- [ ] **About popover.** With a koan open, click Settings → About. Look for a panel titled **About Daily Koan** over the reader. Close it with Close or Escape: the URL and reading should not change. Reopen it to check the links. **Alvar Sirlin** should open his website; **alvar@alvarsirlin.com** should open a correctly addressed email draft (no need to send); **Changelog** should open `CHANGELOG.md` on GitHub’s `main` branch. Unmerged local entries won’t appear there yet.
- [ ] **Contents entry.** From the reader, press Contents: the same bottom drawer opens at the index without changing the URL. Close it and reopen from Settings: the introduction is visible. Visit `/contents` directly: case links have no underlines and retain visible keyboard focus.
- [ ] **Move a bookmark.** Open a different case, press Set bookmark here, and check that About marks that case as saved. Returning home should resume it in Hold mode.
- [ ] **Index and bookmark.** In Hold mode, note your saved title and open About. The saved marker should match that title. “Case 26” is a source case number. The meter counts only the bookmarked collection: for example, Mumonkan case 26 shows **26 of 48 in Mumonkan**. Move the bookmark to the first Blue Cliff Record case and confirm it resets to **1 of 100**, not a position out of 155. Open a different title from the index, then return to `/`: your original held koan should resume.
- [ ] **Desktop bell.** Use a separate desktop test profile with push support on localhost or HTTPS. Enable notifications once, allow permission, and reload: Settings should settle on **On** without prompting again. Turn them off and reload: **Off** should persist. Do not toggle the iPhone subscription for this test.

## Gate 2 — Approve the exact change for `main`

- [ ] **Checkpoint the feature.** After Gate 1 passes, review the diff and approve committing the outstanding 009 changes on `feat/009-reader-improvements`. Exclude SQLite files (including `-wal`/`-shm`), keys and `.tmp/`. Record the resulting feature commit SHA. A local pass authorizes neither a merge nor a deploy.
- [x] **Integrate local main into the reader branch.** Numbered contents, stable bookmark slots and the ops changes are included in merge `484afab`. Do not merge the navigator branch again.
- [ ] **Accept the merge candidate.** Against current `main`, review the final diff for 009-only changes and intact ops behavior. In the integration checkout, run `venv/bin/python -m unittest discover -s tests` (use the project virtualenv if it is outside that checkout) and `node --test tests/*.cjs`, then repeat Gate 1 from its server. Record the tested SHA. If `main` changes or conflicts are resolved afterward, retest the resulting candidate.
- [ ] **Local integration.** Alvar authorized committing the pending changes and merging `feat/009-reader-improvements` into local `main`. Confirm both references point to the tested commit after fast-forward. Push and deployment are separate actions.

## Gate 3 — Deploy approved `main`, then accept on the existing iPhone install

- [ ] **Deploy separately. Git push does not deploy this droplet.** Deployment has not been verified. With deployment approval, confirm `/opt/dailykoan` is clean, on `main`, and tracking the intended remote; record its previous SHA for rollback. If it is on a tracing/feature branch, stop rather than pulling the wrong branch. Verify the remote tip is the approved revision, then run on the droplet: `sudo -u koan git -C /opt/dailykoan pull && sudo systemctl restart dailykoan`.
- [ ] **Verify the live revision before phone testing.** `sudo -u koan git -C /opt/dailykoan rev-parse HEAD` must match the accepted `main` SHA, `systemctl is-active dailykoan` must report `active`, and the public `/about` must show the new contact and changelog links. Confirm the expected `/sw.js` version is served and active on the phone; its version alone cannot identify this release because the worker need not change.
- [ ] **Installed bell.** Open Daily Koan from its existing Home Screen icon while online. If already subscribed, Settings should settle on **On** without install instructions or a new permission prompt. On means registration was confirmed, not that a banner was displayed.
- [ ] **Scheduled delivery.** Observe two consecutive scheduled sends on the same install, then one after a routine worker update. For each, note the date, expected and actual local time, whether the held text was visible, and whether tapping opened the saved koan. A manual test send does not count. If one is missed, record what you saw before changing settings.

- [ ] **Close acceptance.** Record the deployed SHA and observed scheduled results. If a check fails, keep that gate open; don’t mark delivery verified on the strength of a merge, an On badge or a manual push. Once verified, preserve the known-good SHA and start the next change on a new branch.

## Already checked — no manual failure tests needed

- [x] Alvar verified the install instructions in the iOS simulator’s browser flow.
- [x] Local automated tests cover zero accepted sends and later retry, partial success without duplicate sends, repair of missing server registration, rejected/offline registration showing **Unverified**, stable subscription identity, and opt-out. Do not delete server rows, disable the sender, or regenerate keys to reproduce these.

## Not part of this test pass

The numbered koans and navigator have already been integrated. Alternate paths, persistent history, optional Android help, notification wording and an in-app test button are separate scope; website/iOS sync is a [separate proposal](010--llm--??spec--bookmark-sync.md). See the [009 scope](009--llm--??phase-2-spec--progression-history-and-sync.md) for context.
