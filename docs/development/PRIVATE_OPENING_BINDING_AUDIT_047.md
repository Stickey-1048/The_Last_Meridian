> Follow-up050: [actual private bindings, SDK and WAV metadata](PRIVATE_OPENING_BINDING_HANDOFF_050.md) provide observed values and clarify defaults/playback budgets. This audit describes the earlier source-builder state; it is not an installed-product diagnosis.

# Binding and interface audit of the private opening source (task 047)

Audit only. Nothing is implemented, bound, built or repinned here. Read against commit
`0086b6bbedd24c064fd206f72d8c3d497432080c` (`feat/current-private-opening-source-046`), after
`docs/development/PRIVATE_OPENING_SOURCE_046.md` and `private-opening-source-046.json`.

## What was compared

- **The selected scripts:** `scripts/Source/User/TLM/Act1Walk.psc` and `OpeningPrologue.psc` as snapshotted, and what changed in them since `fc5533d`.
- **The portable base:** the description the base builder writes for the stand-in (`TheLastMeridian.json`, built in this container from `tools/PluginBuilder` before the snapshot; the snapshot changes no builder file), and the builder sources.
- **The world-slice transforms in the repo:** `tools/WorldSliceBuilder/*.cs` and the data they read. They cannot run here, so only their source was read.
- **The stand-in of PR 53:** `tools/papyrus_sim/sim.py` and `tools/papyrus_natives.json`.

Not available here, and not guessed: the three private plugins, their VMAD, their topic, sound and voice-type records, the recordings. No FormKey or property value below is invented; where a value is not in the repo the table says so.

Three words are used in one sense each:

- **Missing binding** — the script declares the property and nothing in the repo sets it: not the base description, not a builder source, not a data file a builder reads. On any plugin built from this repo it is `None`.
- **Unmodelled native** — the script calls an engine function the stand-in has no rule for.
- **Local export needed** — the record or value exists only in the private plugins, or the repo's copy is shown below to be older than the product. It has to come from an export; it cannot be derived here.

## Findings, in order of weight

1. **Nine properties are missing bindings in the repo.** Seven on `TLM:Act1Walk`, two on `TLM:OpeningPrologue`. They are exactly the nine the snapshot adds. Every one is read behind an `If <property>` test, so a plugin built from the repo runs the older text or old-recording branch and never the voiced one. The native Pritchard line, the Ada account, the two inquiry offers, Dunmore's yield and two Gantt lines therefore cannot be exercised from the repo at all.
2. **The native Pritchard line needs three records the repo has no source for:** a Topic, its response, and a voice type. The product's file list names `Sound/Voice/TLMWorldSlice.esp/TLM_PRIVATE_VT_PritchardNoDefaultDialogue/PritchardCase195_1.fuz`. No builder in the repo makes a voice-type or topic record. The base builder binds `PritchardOriginalVoice` to the game's `MaleBoston` (`tools/PluginBuilder/SpecAct1.cs:315`; `023323:Fallout4.esm` in the description), and the script refuses the native line unless the speaker's voice type equals `PritchardOriginalVoice` (`Act1Walk.psc:2297`). Whether the product binds that property to the private voice type is not knowable from here and must be exported, not assumed.
3. **The repo's data for Dunmore's recorded hold-up line is older than the product.** `tools/PrivateRoadVoices/audio-map.json` gives 4.88 seconds and a wave hash that is not the product's `dunmore_hold.wav`; the script plays 6.25 seconds (`Act1Walk.psc:606`). Talbot's line likewise: 5.12 against 5.20 (`:1061`), hash different. The hashes may differ by conversion alone; the durations do not. The caption of message `0x849` that PR 53's paired fixture uses comes from that same file, so it is unconfirmed against the product (the five buttons were confirmed by the reviewers; the caption was not stated).
4. **Four engine functions in the snapshot are unmodelled and have no recorded declaration:** `Say`, `GetRace`, `SetActive`, `IsActive`. Their signatures are not in `tools/papyrus_natives.json`, so they cannot be modelled until the SDK declarations are recorded. Three more were already unmodelled before the snapshot.
5. **`TLM:OpeningPrologue` is not in the base description at all.** It is attached only by the world-slice build. The stand-in parses it and never runs it bound.
6. **PR 53's pairing still holds on the snapshot**, and three of its 35 tests need their anchors renewed (below). No source defect was found by this audit.

## Matrix

"Base" is the base description. "Repo transform" is a world-slice builder source or its data file. Lines are in the snapshot.

### Pritchard, native line 195

| Identifier (type), declared | Used at | Base | Repo transform | Stand-in | Class | Priority |
|---|---|---|---|---|---|---|
| `NativePritchardDispatchTopic195` (Topic), `Act1Walk.psc:53` | `:2306–2344` | not bound | none | no Topic type; `Say` unmodelled | missing binding; local export needed; unmodelled native | 1 |
| `PritchardOriginalVoice` (VoiceType), `:46` | `:1437–1439`, `:2288`, `:2297` | `023323:Fallout4.esm` (`MaleBoston`) | none | modelled (PR 51) | local export needed: the product's value is unknown and the fuz folder names a private voice type | 1 |
| voice type `TLM_PRIVATE_VT_PritchardNoDefaultDialogue` (record; named only in the product file list) | n/a | absent | none | VoiceType records are read only from the stand-in master, not from the plugin's description | local export needed | 1 |
| `RecordedDispatchCase` (Sound), `:52` | `:2309` (the branch taken when the topic is `None`) | `TLM_SOUND_PritchardDispatch`, `pritchard_dispatch_case.wav` | n/a | modelled (PR 49) | bound; this is the only branch the repo can run | none |
| `BlackLedgerOriginalSheriff`, `Alias_Pritchard` | `:2302` | `TLM_REF_A1_Pritchard`; `TLM_A1` alias 18 | n/a | modelled | bound | none |
| `ObjectReference.Say(topic, None, false, listener)` | `:2344` | n/a | n/a | unmodelled; no declaration recorded | unmodelled native | 1 |
| `Actor.IsTalking()` polled for start and end | `:2353`, `:2378` | n/a | n/a | a flag a test sets (`sim.py:2209`, `[assumed]`); nothing sets it from a `Say` | unmodelled behaviour: playback cannot be shown to start or end | 2 |

### Ada's account and the brake inquiry

| Identifier (type), declared | Used at | Base | Repo transform | Stand-in | Class | Priority |
|---|---|---|---|---|---|---|
| `RecordedAdaInquiryHistory` (Sound), `:58` | `:2218–2219` | not bound | none; no sound record names `ada_inquiry_history.wav` | `Sound.Play` modelled | missing binding; local export needed | 1 |
| `RecordedAdaInquirySeconds` (float), `:59` | `:2218–2219` (must be above 0 and at most 35) | not bound | none | plain value | missing binding; local export needed (the number) | 1 |
| `RecordedInquiryOffer`, `RecordedInquiryOfferDead` (Sound), `:55–56` | `:2126–2140` (15.84 and 15.36 seconds, in the script) | not bound | none; no sound record names `pritchard_inquiry_offer.wav` or `…_dead.wav` | modelled | missing binding; local export needed | 1 |
| `FirstBrakeInquiry` (Quest) and nine `SayInquiry…` messages, `:74–83` | `:1967` onward | not bound | `tools/WorldSliceBuilder/FirstBrakeInquiry.cs` with `tools/FirstBrakeInquiry/contract.json` | records not in the description | bound by a repo transform; export needed only to confirm it is the product's | 2 |
| `RecordedPikeBook` (Sound) | `:1026` (8.16 seconds) | `TLM_SOUND_PikeBook`, `ada_pikebook.wav` | n/a | modelled | bound | none |
| `Quest.SetActive(true)`, `Quest.IsActive()` | `:2159–2160` | n/a | n/a | unmodelled; no declaration recorded | unmodelled native | 2 |

### Dunmore, recorded

| Identifier (type), declared | Used at | Base | Repo transform | Stand-in | Class | Priority |
|---|---|---|---|---|---|---|
| `DunmoreRecordedVoice` (VoiceType), `:47` | `:2267–2270` | not bound | none | modelled (PR 51), but no such record to bind | missing binding; local export needed | 1 |
| `RecordedDunmoreYield` (Sound), `:61` | `:2477`, `:2518` (`None` gives the old notification instead) | not bound | none; no sound record names `dunmore_yield.wav` | modelled | missing binding; local export needed | 1 |
| `RecordedDunmoreHold` (Sound), `OpeningOriginalDunmore`, `:60`, `:63` | `:606` (6.25 seconds), `:2261` | not bound | `PrivateRoadVoices.cs` with `tools/PrivateRoadVoices/audio-map.json` (4.88 seconds; hash not the product's) | sound record not in the description | repo transform older than the product; local export needed | 1 |
| message `TLM_MSG_A1_DunmoreHold` (`0x849`) | `:606` | old order, old caption | `PrivateRoadVoices.cs` (caption), `DunmoreSafeChoices.cs` (order) | PR 53's paired copy | buttons confirmed by review; caption to be confirmed by export | 2 |
| `RecordedTalbotGate`, `OpeningOriginalTalbot`, `Alias_Talbot` | `:1061` (5.20 seconds) | not bound | the same two files (5.12 seconds; hash not the product's) | not in the description | repo transform older than the product | 3 |
| `Actor.GetRace()` | `:1869`, in a trace only (`TraceDunmoreReturnState`, called from 10 places) | n/a | n/a | unmodelled; no Race type; no declaration recorded | unmodelled native | 2 |

### Prologue (`TLM:OpeningPrologue`, 33 properties, none in the base description)

| Identifier (type), declared | Used at | Repo transform | Class | Priority |
|---|---|---|---|---|
| `RecordedGanttCaseInstruction` (Sound), `OpeningPrologue.psc:34` | `:799`, `:827` | none; no sound record names `gantt_case_instruction.wav` | missing binding; local export needed | 1 |
| `RecordedGanttWhoPritchard` (Sound), `:35` | `:350`, `:359` (9.69 seconds) | none; no sound record names `gantt_who_pritchard.wav` | missing binding; local export needed | 1 |
| `RecordedGanttMotive` (Sound), `:30` | `:673` | `GanttPrologueVoice.cs` | bound by a repo transform; confirm against the product | 3 |
| `RecordedGanttWork`, `…Request`, `…Accept` (Sound), `:31–33` | `:328`, `:344`, `:379` | `GanttBatchVoice.cs` with `tools/GanttBatchVoice/audio-map.json` | bound by a repo transform; confirm | 3 |
| eleven Message properties, `:19–29` | throughout | `GanttPrologue.cs`, from `tools/GanttPrologue/dialogue.json` | bound by a repo transform | 3 |
| sixteen quest, cell, world and reference properties, `:3–18` | throughout | `GanttPrologue.cs` | bound by a repo transform | 3 |
| the script's attachment to a quest | n/a | `GanttPrologue.cs` | world-slice only; not in the base description | 2 |
| `Quest.GetCurrentStageID()` `:104`, `ReferenceAlias.Clear()` `:479` | | declared in the natives table, not modelled; both older than the snapshot | unmodelled native | 3 |

### Counts

- `TLM:Act1Walk`: 128 properties declared; 106 bound by the base description; 15 more by a world-slice transform in the repo; **7 by nothing in the repo**.
- `TLM:OpeningPrologue`: 33 declared; 0 by the base description; 31 by world-slice transforms in the repo; **2 by nothing in the repo**.
- No property is bound in the base description that the snapshot no longer declares.
- Twelve of the product's 22 recordings are named by no base sound record: `ada_inquiry_history`, `dunmore_hold`, `dunmore_yield`, `gantt_acceptreply`, `gantt_case_instruction`, `gantt_motive`, `gantt_replywork`, `gantt_requestchoice`, `gantt_who_pritchard`, `pritchard_inquiry_offer`, `pritchard_inquiry_offer_dead`, `talbot_gate`. Six of those twelve have no transform in the repo either: `ada_inquiry_history`, `dunmore_yield`, `gantt_case_instruction`, `gantt_who_pritchard`, `pritchard_inquiry_offer`, `pritchard_inquiry_offer_dead`.

## The minimum to export from the three private plugins

Metadata only, as text. No audio, no stock-master content, no credentials. A reference to a record of the game's is needed only as its FormKey and editor ID, as the base description already gives `023323:Fallout4.esm`.

1. **The property list of the script entry `TLM:Act1Walk` on its quest in the winning plugin.** For each property: name, type, and either the target's editor ID and FormKey with the plugin that owns it, the alias number and its quest, or the plain value. At the least these nine: `NativePritchardDispatchTopic195`, `PritchardOriginalVoice`, `DunmoreRecordedVoice`, `RecordedInquiryOffer`, `RecordedInquiryOfferDead`, `RecordedAdaInquiryHistory`, `RecordedAdaInquirySeconds`, `RecordedDunmoreYield`, `RecordedDunmoreHold`. The whole list is the safer unit: it also shows whether any of the 106 base bindings was overridden.
2. **The property list of the script entry `TLM:OpeningPrologue`**, and the quest it sits on. At the least `RecordedGanttCaseInstruction` and `RecordedGanttWhoPritchard`.
3. **For the Topic behind `NativePritchardDispatchTopic195`:** the topic's editor ID, FormKey, owning quest, category and subtype, priority; each response record under it with its FormKey, response number, response text, its conditions (function, parameters, comparison), any speaker or voice-type restriction, its flags, and any sound-file override. The stated voice file is `PritchardCase195_1.fuz`; how that name is arrived at is the product's, and is not guessed here.
4. **The voice-type records the product owns:** `TLM_PRIVATE_VT_PritchardNoDefaultDialogue` and whatever `DunmoreRecordedVoice` points at: editor ID, FormKey, flags, owning plugin. And where the Pritchard actor gets its voice type: the actor record's voice field, if the product changes it.
5. **The sound records behind every Sound property of the two scripts** that the base description does not hold (the twelve recordings listed above): editor ID, FormKey, file path, category, loop flag. That is the shape the base builder's own report already writes for its ten (`tools/PluginBuilder/Report.cs`, `SoundInfo`).
6. **Message `0x849` as the winning plugin has it:** caption and the five button texts in order, to confirm PR 53's fixture. And the nine `SayInquiry…` messages (caption, buttons), to confirm `tools/FirstBrakeInquiry/contract.json`.

With 1 to 5 the repo could describe the voiced product's bindings; without them any binding written here would be an invention.

## The stand-in against the snapshot

- **Parses and loads.** Both scripts are read by `psc.py` and a session starts on the base description.
- **Runs only the unbound branches.** Because the nine properties are `None` there, no session reaches `Say`, the Ada recording, the inquiry-offer recordings, the yield recording or the voice override. A green result on the base description says nothing about those paths.
- **Unmodelled, with no declaration recorded** (so not to be modelled before the SDK lines are read): `ObjectReference.Say` (`Act1Walk.psc:2344`), `Actor.GetRace` (`:1869`), `Quest.SetActive` and `Quest.IsActive` (`:2159–2160`). There is no Topic or Race type in `sim.py`.
- **Unmodelled, declaration recorded, older than the snapshot:** `Quest.CompleteQuest` (`Act1Walk.psc:2093`), `Quest.GetCurrentStageID` (`OpeningPrologue.psc:104`), `ReferenceAlias.Clear` (`OpeningPrologue.psc:479`).
- **Not modellable as playback.** A rule for `Say` could record that it was asked for, as the fade rule does. It could not say that the line was heard, or when `IsTalking` turns true and false; the script's own traces say the same ("not audio/lip proof").

### PR 53's pairing tests on the snapshot

`test_dunmore_pairing` was run once on this commit: 35 tests, 32 pass, 3 fail. The pairing itself is proven on the snapshot: `TalkDunmore` still reads 0 help, 1 leave, 2 share, 3 risk, 4 fight.

- `test_call_for_help_saves_the_caravan_at_stage_31` passes its stage 31 and saved assertions and fails on the closing notice. The snapshot words it differently and in two forms (`Act1Walk.psc:1654`, `:1656`: "The Cutters have left the wagon. Pritchard returns to his cabin…" or "…has not finished returning…"). A stale expectation of the test, not a fault of the source.
- Two cases of `test_a_broken_help_road_is_caught` cannot find the three lines they alter, for the same reason (`:1651–1658`).

Nothing was changed for these. No other test was run: no full suite, no loop.

## Not done, and not claimed

- No binding, record, FormKey or value was written. No builder, script, test, workflow or pin was changed.
- Nothing here says a recording plays, a line is heard, or anybody walks. Not a compile and not a game test.
- The world-slice transforms were read, not run; "bound by a repo transform" means the source says so, not that a built plugin was inspected.
- Whether the product's two hash differences in finding 3 are a re-recording or a conversion was not determined.
