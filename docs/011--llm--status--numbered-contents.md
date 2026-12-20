# Numbered Contents — status

Branch: `feat/numbered-koan-contents`. Mode 2: locally testable server-rendered navigation.

## Research decision

- The [Mumonkan text](https://zh.wikisource.org/wiki/無門關) runs through 48 numbered cases without corresponding Parts. Material following Case 48 is not another stage of the sequence.
- The [Blue Cliff Record text](https://zh.wikisource.org/wiki/碧巖錄) has ten traditional scrolls (*juan*); [the case list](https://en.wikipedia.org/wiki/Blue_Cliff_Record#List_of_chapters) describes ten cases per scroll. These are real divisions in that text, not shared stages across the two books.
- The [Stanford Encyclopedia of Philosophy’s Japanese Zen entry](https://plato.stanford.edu/entries/japanese-zen/) describes a five-category practice system; [Victor Sōgen Hori’s *Zen Sand*](https://uhpress.hawaii.edu/title/zen-sand-the-book-of-capping-phrases-for-koan-practice/) situates case work in Rinzai training. Training categories are not a common set of contents headings for these two texts.

## What changed

Contents lists available cases under their respective collections by original number and title, with separate links for standalone readings. It does not change the corpus, bookmarks, notifications, or what Next does. Moving to Case 1 on first visit and per-collection progress are not part of this change. Corpus completion and numeric bookmark compatibility are covered in [012](012--llm--status--complete-collections.md); per-collection progression is still separate.

## Test in plain English

The Flask suite opens the reader, checks the numbered Contents link and case order, opens a stable case link after inserting a case before it, and checks that a nonexistent case returns 404. It also checks that reading hasn’t changed the legacy seed.

For a local browser smoke test, open a held koan, follow Contents, and open a different case. Check the case number, then choose **Return to the current koan**; the app should show the original held koan. On a narrow window, the three reader controls should wrap without clipping. Switch the device or drawer theme to dark and check that Contents matches.

## Rollout confidence

High for existing routes and push: neither the corpus nor selection, delivery, or database code changed. The biggest remaining risk is visual layout on a narrow phone, then old offline shell HTML not showing the new link until online. Roll back this branch’s change if either is disruptive; no data migration is needed.
