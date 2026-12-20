# Commentary, verses, and source metadata — status

Branch: `feat/numbered-koan-contents`. Mode 2: locally testable content and server rendering. This pass does not change the worker, case IDs, numeric slots, bookmarks, collection navigation, or SQLite schema.

## Editorial scope and provenance

- *Mumonkan*: all 48 cases have a condensed English rendering of Wumen Huikai’s commentary, an English paraphrase of his verse, the Chinese case heading, and a Taishō locator. The CBETA edition also credits Zongshao as compiler.
- *Blue Cliff Record*: all 100 cases have a condensed rendering drawn from Yuanwu Keqin’s commentary and English paraphrases of Xuedou Chongxian’s verses. Case 20 includes the two principal verses; Case 96 includes all three. This is **not** a complete translation of the introductions, interlinear remarks, commentaries, and textual notes.
- Source: [Taishō 48, no. 2005](https://cbetaonline.dila.edu.tw/zh/T2005) and [Taishō 48, no. 2003](https://cbetaonline.dila.edu.tw/zh/T2003); each numbered case also links to its exact starting line in the [pinned CBETA XML edition](https://github.com/cbeta-org/xml-p5/tree/7a838f655fbcc8232caccf9c155857e658452779/T/T48). The new English wording is editorial paraphrase, not text from a modern published translation.
- Collection dates refer to the books, not the encounters. Case dates are unknown. Named settings are literary settings, not historical attestations. Existing app accession dates are retained as recorded; unrecorded dates are null. A Chinese case title is recorded only where the edition gives one rather than a number alone.
- Seven standalone readings remain outside the numbered books. Three now cite a verified parallel or excerpt (Zhaozhou’s question on the many and the one, Baling’s saying about the well, and the passage in the *Linji Lu*). The other standalone sources and the old standalone notes and verse attributions are labeled unverified. No dates or sites are guessed.

## Verification in plain English

The Python suite verifies that each numbered case has a nonempty commentary and verse, the correct author roles, and a distinct citation. A separate source check compared all 148 locators with the case headings and Taishō line markers in the pinned XML, including the case in which editorial markup interrupts the printed numeral. An independent spot review checked samples from both books; its findings on *Blue Cliff Record* cases 20 and 100 were corrected. These checks do not certify every English phrasing as a scholarly translation.

In the local reader, open **Contents → Mumonkan → Case 1**, then **Contents → Blue Cliff Record → Case 96**. Expand Commentary and Verse, verify the author labels, and follow the Taishō citation to the case in the Chinese source.

## Rollout confidence

High for catalog structure and rendering; the primary remaining risk is an editorial nuance or a disputed reading in an English paraphrase. Correct wording without changing IDs or slots. Secondary risk is narrow-screen wrapping in the reading metadata; if needed, revert the metadata layout independently. No data migration or rollback of user bookmarks is required for this content pass.
