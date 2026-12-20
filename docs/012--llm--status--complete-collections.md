# Complete Mumonkan and Blue Cliff Record — status

Implemented in `feat/numbered-koan-contents`, in the same checkout as Contents. The catalog and navigation contracts are testable locally (Mode 2); installed PWA cache refresh and push presentation have not been verified remotely.

## Content and sources

`koans.json` includes 48 *Mumonkan* cases and 100 *Blue Cliff Record* cases, plus seven standalone readings. The 141 new English case texts are editorial paraphrases of the main cases in the CBETA editions [T2005](https://cbetaonline.dila.edu.tw/zh/T2005) and [T2003](https://cbetaonline.dila.edu.tw/zh/T2003). They do not use the text of a modern published English translation. For the follow-up on commentary, verses, and case metadata, see [013](013--llm--status--commentary-and-verses.md).

Four readings had been filed under the wrong canonical numbers. They keep their text, IDs, and numeric slots but now appear as standalones. Those case numbers are filled with the canonical texts:

| Original reading | Canonical case added |
| --- | --- |
| Manjusri Outside the Gate | Mumonkan 36: Meeting Someone Who Knows the Way |
| Kegon's Broken Mirror | Mumonkan 42: The Woman in Meditation |
| The Many Reduced to One | Mumonkan 45: Who Is That One? (the standalone excerpt is related to Blue Cliff Record 45) |
| Haryo's Way | Blue Cliff Record 22: The Snake on South Mountain |

## Test in plain English

The local suite checks both complete runs of case numbers, unique IDs and numeric slots, the exact reading at every pre-expansion slot, and Next crossing from newly added Case 25 to the old Case 26 slot. It also checks Daily API links, the missing-bookmark fallback, and that new cases link to their sources without showing empty commentary or verse panels. A local smoke test ran the rendered reader JavaScript with browser APIs stubbed: it verified that Hold resumes the old slot and snapshots its original text, Next saves the canonical successor and its text, and Random does not move Hold.

Restart the local Flask process in the worktree, reload, and open **Contents**. Check that each book begins at Case 1 and ends at 48 or 100. Visit `/koan/0` to verify it still opens **Two Monks, Two Blinds**. Opening another case from Contents should leave Hold where it was. The switcher and per-book bookmarks are not part of this change.

## Rollout confidence

High for catalog, numeric compatibility, and server rendering; the largest unverified risk is the installed iPhone serving a stale shell until its worker updates. The worker cache is `daily-koan-v6`; its push handler and held-text snapshot format are unchanged. The next risk is editorial wording in the new paraphrases, which can be corrected without changing their IDs or slots. No database migration is required; reverting restores the old library and old slots, but any newly used slot is unavailable in that version. Verify the live worker and held notifications before treating a phone rollout as complete.
