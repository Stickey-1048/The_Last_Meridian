# Binding graph of the private opening: reader and validator (task 051)

Base: `feat/private-opening-binding-metadata-050` (draft PR 55), first at
`cf69a7c5599f4e25a9d007207149b71b6e7e7000`, then with `57cd49bab1197a80530f290b33d8b05e6445e446`
merged in for corrective 053.

**What this is.** `tools/BindingGraph/binding_graph.py` reads the export published in
`docs/development/private-opening-050/` and checks it against itself and against the
current script source. It reads only. It is a new module, apart from `tools/papyrus_sim/sim.py`,
which is not changed. `tools/BindingGraph/test_binding_graph.py` holds its tests.

**What this is not.** Not a compile, not a game test, not native audio or walking acceptance.
The graph holds no actor, no voice in use, no alias contents, no playback and no `Say` or
`IsTalking` behaviour: where the export does not say, the validator reports *unknown* and
fills nothing in.

Run it: `python3 tools/BindingGraph/binding_graph.py` (prints the report; exit 1 on any error,
`REFUSED:` if the files are not the pinned ones).

## What it checks

- **Files.** `bindings.json`, `recording-metadata.json` and `sdk-interfaces.json` against the
  two forms `provenance.json` (schema 2) enumerates for each; anything else is refused before
  a graph is made.
- **Attachments.** Keyed by `(quest FormKey, script)`. There is no lookup by script name:
  `Graph.attachment(quest, script)` takes both, and `quests_carrying("TLM:Act1Walk")` answers
  with both quests. Quest identity is checked against the owned index, the winning plugin, the
  raw form ID and the provenance hashes.
- **Properties.** Count against the attachment's own count and the provenance's; none twice;
  none the source does not declare; each bound type against the type the `.psc` declares now.
- **Values.** Numbers must be finite numbers (not strings, booleans, NaN); object links must be
  well-formed FormKeys that resolve in the 146-row owned index with the same editor ID, or be
  marked as an identifier of the game's with no name; the record's kind must suit the declared
  type (a `Sound` property on a sound descriptor, a `Topic` on a topic, and so on).
- **Aliases.** A property declared as an alias must carry an alias number and its container must
  be a quest; anything else must carry none.
- **Recordings.** Each `Sound` property → its descriptor → its file → its row among the 22
  recordings; frames and rate against the stated length; hashes against the 046 source handoff;
  the clip against the time the script allows it; `RecordedAdaInquirySeconds` against the length
  of the clip `RecordedAdaInquiryHistory` points to.
- **Interfaces.** The four declarations are native declarations of the stated names. Nothing
  about what they do is taken from them.

## Results on the export as published

Errors: **0**.

| Attachment | Winning plugin | Bound / declared now | |
|---|---|---|---|
| `TLM:Act1Walk` on `000847:TheLastMeridian.esp` (`TLM_A1`) | `TheLastMeridian.esp` | 106 / 128 | **incomplete for the current source**, 22 unbound; kept |
| `TLM:Act1Walk` on `0008FD:TLMWorldSlice.esp` (`TLM_WS_A1`) | `TLMCommonwealthOpening141.esp` | 128 / 128 | complete |
| `TLM:OpeningPrologue` on `000B58:TLMWorldSlice.esp` (`TLM_OpeningPrologue`) | `TLMCommonwealthOpening141.esp` | 33 / 33 | complete |

267 properties, 34 described records, 146 index rows, 22 recordings, 4 declarations.

The older quest's 106 bindings are themselves sound (no error); they are short of the current
source by 22, among them all seven of the new `Act1Walk` bindings. Unbound,
`RecordedAdaInquirySeconds` is 0.0 when the game runs and the object properties are `None`.
The two `Act1Walk` attachments are different things: the older binds `PritchardOriginalVoice`
to `023323:Fallout4.esm` (the game's, an identifier only), the playable one to
`000B88:TLMWorldSlice.esp` (`TLM_PRIVATE_VT_PritchardNoDefaultDialogue`), and each points at
its own quest's aliases.

The nine new bindings, as the export holds them:

| Attachment | Property | Value | Kind |
|---|---|---|---|
| 8FD | `NativePritchardDispatchTopic195` | `000B9A:TLMWorldSlice.esp` | topic (one response, `000B9B`; topic's quest is 8FD) |
| 8FD | `DunmoreRecordedVoice` | `000884:TLMCommonwealthOpening141.esp` | voice type |
| 8FD | `RecordedInquiryOffer` | `000B86:TLMWorldSlice.esp` | sound descriptor |
| 8FD | `RecordedInquiryOfferDead` | `000B87:TLMWorldSlice.esp` | sound descriptor |
| 8FD | `RecordedAdaInquiryHistory` | `000886:TLMCommonwealthOpening141.esp` | sound descriptor → `ada_inquiry_history.wav`, 13.84 s |
| 8FD | `RecordedAdaInquirySeconds` | 13.84 | float; equals that clip's length |
| 8FD | `RecordedDunmoreYield` | `000B9D:TLMWorldSlice.esp` | sound descriptor |
| B58 | `RecordedGanttCaseInstruction` | `000B84:TLMWorldSlice.esp` | sound descriptor |
| B58 | `RecordedGanttWhoPritchard` | `000B98:TLMWorldSlice.esp` | sound descriptor |

Notes (not errors): Dunmore's hold-up clip is 6.0 s where the script allows 6.25; Gantt's
"who is Pritchard" clip is 9.44 s where the script allows 9.69.

### The pinned files (schema 2, after corrective 053)

The first run found that the three data files as git holds them (LF) did not have the pins,
which were of the CRLF export. The export's owner has since corrected the provenance
(`57cd49b`, merged into this branch): schema 2 pins the LF bytes in `files`, keeps the CRLF
hashes in `rawExportFiles` and enumerates both forms, hash and byte count, in
`fileRepresentations`. The reader now takes exactly that: a file's bytes must have the hash
*and* the length of one enumerated form. It converts nothing to find a match. Having matched
one form it makes the other (line ends only) and requires the other pin, which shows the two
pins are one content. Mixed line ends, a trailing byte, a byte-order mark, the same data
written out differently, any change of content, a table that disagrees with `files` or
`rawExportFiles`, an extra or missing field, and any schema but 2 are refused. Schema 1 is
not read; that is said in the refusal, not guessed around. The repository's copies are all
the canonical LF form; a copy in the CRLF form loads with a note saying so.

### Unknown, reported and not filled in

| Kind | Count | What the export does not say |
|---|---|---|
| `alias-fill` | 258 uses, 103 distinct aliases in 4 quests (`000847` 42, `0008FD` 35, `00081A` 15, `00081B` 11) | what each alias is and what fills it; only quest and number are given |
| `stock-type` | 11 links, 7 distinct properties (`Caps`, `MarkerBase`, `PipBoy`, `PritchardOriginalVoice` on the older quest, `RevolverRounds`, `WreckCell`, `WreckWorld`) | the record type of a record of the game's |
| `template-inheritance` | 2 actor records | whether the actor takes its voice from a template; the record's voice field is the record's, not what the game uses when it runs |
| `actor-state` | 2 placed actors | enabled or not, alive or not, where, in which alias, at any moment |
| `native-behaviour` | 4 (`ObjectReference.Say`, `Actor.GetRace`, `Quest.SetActive`, `Quest.IsActive`) | what the game does when they are called; a declaration is a signature |

## Corrective 053

Three gaps found in review, each closed with counterexamples:

1. **A script is its whole name.** The source of `Ns:Name` is the one file whose `Scriptname`
   header says exactly that, letter case aside. `Other:Act1Walk`, `Act1Walk` or
   `TLM:Act1Walk2` bindings are no longer held against `TLM:Act1Walk`'s declarations: they get
   a `script-identity` error and no completeness figure. The same lookup serves declared
   types (another namespace's `Act1Walk` is *unknown* inheritance, not Quest) and the
   recording budgets.
2. **Misshapen nesting is named, not crashed on.** The nesting every check relies on is looked
   at once, by name, before a graph is made; a row with no `formKey`, a descriptor that is
   null or text, properties that are not a list and the like raise `GraphError` saying which
   place holds what. A misshapen link or value inside a well-shaped property is a finding
   about that property. No broad `except` was added.
3. **`stockIdentifierOnly` is exactly `true` or exactly `false`.** The text `"false"`, a
   number, null or nothing is an error (`stock-flag`), and such a link is counted neither as
   the game's nor as owned. The quest a script is attached to must be exactly `false`.

## Corrective 060

Two residuals from review, closed narrowly:

1. **The same script twice on one quest, in other letter case.** `TLM:Act1Walk` and
   `tlm:act1walk` on one quest are one attachment given twice, and are now a
   `duplicate-attachment` error however the counts are made to agree. An attachment's identity
   is the quest's FormKey exactly and the script's whole name in any letter case; it is still
   shown and listed as written. The first is kept, the later one is kept apart and checked like
   any other, and asking for that script on that quest is refused. The same script on another
   quest, and another namespace's script of the same last name, are not duplicates.
2. **A graph made directly, not through `load`.** `Graph(...)` now holds the provenance's pin
   tables to the same rule `load` does, so a `fileRepresentations` that is a list, null, text
   or missing a file is a `GraphError` naming the place, not an `AttributeError` later.

After it the whole module was run once in the cloud container: 56 tests, 0 failed, 0 skipped.
That run is a Linux run of the LF checkout; it is not a Windows run.

## Tests

`python3 tools/BindingGraph/test_binding_graph.py`: 56 tests since corrective 060 (53 after
corrective 053, when the whole module was run once: 53 passed, 0 failed, 0 skipped). (Before it: 38 tests; see the first
commit's message and the pull request for that run.)

Tests that need to get past the pins to a later check write **test-only** pins for a changed
temporary copy (`test_only_pins`, which refuses any folder outside the temporary directory);
every test of the pins class also checks that the repository's `provenance.json` is unchanged
afterwards. No pin of the product, the game or a recorded run is changed anywhere.

What the tests cover: the export as published (the table above, the nine bindings, 13.84, the
two budgets, the unknown counts, lookup by quest and script only); the pinned files (both
approved forms; fifteen ways the table of forms can fail to hold together; nine kinds of bytes
that are neither form; six schemas that are not 2); forty-seven misshapen places, each named;
the mark of the game's records; script identity; and the export damaged one thing at a time —
quest identity, properties missing, twice, miscounted or misspelt, values of the wrong type or
kind, aliases, links, provenance, recordings and interfaces — and a changed script source.

Not run: the full suite, `tools/run_checks.sh`, any replay. The module is outside
`tools/papyrus_sim/`, so `tools/run_composed_tests.py` and its pinned list are untouched; it is
not yet part of the portable checks.

## Minimum still needed before the current source could be run in the stand-in

### Independent Windows checkout check (056)

The first independent Windows run of corrective 053 ran 53 tests and failed
three assertions with one error. With `core.autocrlf=true`, Git checked out the
three data files in their approved CRLF form; the tests assume a canonical LF
checkout and one CRLF test converted that copy a second time. The reader itself
accepted the approved CRLF bytes. These failures were not a game defect.

Three path-specific `.gitattributes` rules now keep those byte-pinned data files
LF on Windows. No data blob, provenance pin, validator or test assertion changed.
After restoring those files from the exact committed Git blobs, the complete
module passed independently on Windows: 53 tests, no failures, errors or skips,
3.949 seconds. The original failing run is retained locally. These are metadata
tests; physical walking, fresh audio and in-game acceptance remain unverified.

None of this is in the export, and none of it is invented here.

1. **Alias tables** of the quests the bindings point into (`0008FD:TLMWorldSlice.esp` first;
   also `000847`, `00081A`, `00081B` of `TheLastMeridian.esp`): for each alias number in use,
   its name, whether reference or location, how it is filled (a fixed reference and which,
   created, or left empty for a script) and its flags.
2. **Quest content** of `0008FD` and `000B58` as won: stages and what each sets, objectives,
   start-enabled. The index holds 20 quests by hash; none is described.
3. **Messages and globals.** 69 messages are indexed, 10 described; 11 globals, none
   described. Needed: text and buttons in order for the messages the two scripts show, and
   each global's starting value.
4. **Placed actors and their bases**: 11 placed actors indexed, 2 described. For each one an
   alias is filled with: base, starts disabled or not, and for the two actor records whether
   voice comes from a template.
5. **Record type of the 11 links to the game's records** (type only; no stock data).
6. **The response `000B9B`**: its parent topic as a field (the export's own field is `Null`;
   the handoff verified the parent from the raw group), its conditions and its speaker.
7. **What the four natives do**, and `IsTalking`: from recorded runs in the game, marked seen,
   as the stand-in's other rules are. Until then they stay unmodelled and a call to them stops
   a stand-in session, which is the honest outcome.

With 1 to 6 a stand-in description of the three plugins could be made from the export and not
from the older builders; 7 can only come from the game.
