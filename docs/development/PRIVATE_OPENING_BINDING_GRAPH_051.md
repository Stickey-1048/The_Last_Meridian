# Binding graph of the private opening: reader and validator (task 051)

Base: `cf69a7c5599f4e25a9d007207149b71b6e7e7000` (`feat/private-opening-binding-metadata-050`, draft PR 55).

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
  SHA-256 pins in `provenance.json`; anything else is refused before a graph is made (see the
  finding on line ends below).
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

### Finding: the published data files are not byte-for-byte the pinned files

`provenance.json` pins the three data files by SHA-256. The files as git checks them out do
**not** have those hashes: they are LF copies, and the pins are of the CRLF originals
(`bindings.json` is 261,718 bytes here; `subsetBytes` says 269,944). Restoring CRLF gives all
three pinned hashes exactly, so the content is the pinned content. The reader accepts exactly
two forms, the pinned bytes or an LF-only file whose CRLF form has the pinned hash, and says
which as a `line-ends` note; any other difference is refused. No pin was changed. Whoever owns
the export may want a `.gitattributes` entry (`-text`) or LF pins so that a plain
`sha256sum` agrees; that is not done here.

### Unknown, reported and not filled in

| Kind | Count | What the export does not say |
|---|---|---|
| `alias-fill` | 258 uses, 103 distinct aliases in 4 quests (`000847` 42, `0008FD` 35, `00081A` 15, `00081B` 11) | what each alias is and what fills it; only quest and number are given |
| `stock-type` | 11 links, 7 distinct properties (`Caps`, `MarkerBase`, `PipBoy`, `PritchardOriginalVoice` on the older quest, `RevolverRounds`, `WreckCell`, `WreckWorld`) | the record type of a record of the game's |
| `template-inheritance` | 2 actor records | whether the actor takes its voice from a template; the record's voice field is the record's, not what the game uses when it runs |
| `actor-state` | 2 placed actors | enabled or not, alive or not, where, in which alias, at any moment |
| `native-behaviour` | 4 (`ObjectReference.Say`, `Actor.GetRace`, `Quest.SetActive`, `Quest.IsActive`) | what the game does when they are called; a declaration is a signature |

## Tests

`python3 tools/BindingGraph/test_binding_graph.py`: 38 tests. Run once in full: 34 passed,
4 failures in two test methods. All four were the tests' own expectation being too narrow:
taking a property out, or giving one twice, also disagrees with the count the provenance pins,
and the validator rightly reports that as well. The two expectations were corrected to name both
codes, and those two methods alone were run again: both pass. The full module was not run a
second time. The validator was not changed for it.

What the tests cover: the export as published (the table above, the nine bindings, 13.84, the
two budgets, the unknown counts, lookup by quest and script only); the pinned files (CRLF form
is "as pinned"; one digit, one trailing space, mixed line ends, a missing file, a missing pin
and broken JSON are all refused); and the export damaged one thing at a time — bindings under
the other quest's key, name, raw ID or winning plugin; the same script twice on one quest; the
older 106 passed off as the playable quest's (shown 22 short); a property missing, twice,
miscounted, misspelt; a number that is a string, boolean, null, NaN, infinite or a list; a
length that is not the clip's; a value bound as another type; six records of the wrong kind;
an alias on a sound, none on an alias, an alias of a message, alias numbers that are not;
links that are unindexed, to an unknown plugin, misnamed or malformed; owned and stock marks
crossed; plugin hash, counts, export hash, load order, record hash, VMAD hash and index rows
that do not hold together; recordings whose frames, hash, budget, file or row are wrong;
interfaces that are not native declarations — and a changed script source (retyped, removed or
added property; a type whose source is absent is *unknown*; a shorter budget is an error).

Not run: the full suite, `tools/run_checks.sh`, any replay. The module is outside
`tools/papyrus_sim/`, so `tools/run_composed_tests.py` and its pinned list are untouched; it is
not yet part of the portable checks.

## Minimum still needed before the current source could be run in the stand-in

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
