# Saved-wagon debrief recording binding450

This versioned standard-library recipe reproduces one private-development addon delta. It is not a complete game build, installer, voice download or native audio acceptance. Supply your own exact local project addon451, local reviewed WorldSlice plugin, approved recording and the already public parser. No plugin, record payload, WAV, PEX, SDK, licensed game asset, raw log or personal path is included here.

The existing saved-wagon caption is:

> Owen Pritchard: "The dispatch is here, and Nell Fenwick's wagon got through. A letter shouldn't ask a stranger to settle the whole road. I'm obliged."

The wording reports delivered dispatch and saved wagon without crediting the player with every rescue or assigning a title, past or reward. It is separate from the retained journal's caution paragraph.

## Exact local dependencies

| Input | SHA256 |
|---|---|
| Parent451 addon | 71283DA0F71921A977C173A330AEC5A362DD6C22C5AF178CC7C816402A7403CF |
| WorldSlice donor | E2D994DE1FACDAB92A1A64BA89296EC24831E19C1FA78BE4D2F7B57F2D357423 |
| Approved local recording | 38A198D24180456ABF9FD0193BCAE13B20E3402584E9959F815B51361125F4E8 |
| Result addon | B05F6FFEDA1EFC5B439A46F160053C9EFC7A6C28F5EF38FDEE7642305E346549 |

Parser dependency: existing `tools/OpeningDispatch277/plugin_bytes.py`. Only its exact public LF representation7B8B8AB05E596F3C8108B64A68B0428CDEAA6731EA4BC3FBCE782C627C19E094 or historical CRLF representation85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C is accepted before import. No arbitrary parser normalization is performed.

```text
python -O debrief450.py forward --parser plugin_bytes.py --input parent451.esp --world local-world.esp --wav local-approved.wav --output bound450.esp
python -O debrief450.py inverse --parser plugin_bytes.py --input bound450.esp --output restored451.esp
```

Output must not exist, including a symlink. Inputs remain separate; the recipe writes only the requested addon output. Wrong generations, wrong approved WAV and unknown parser bytes refuse. All checks use explicit exceptions and remain active under optimized Python. Forward also verifies the whole inverse before writing.

## Scope and runtime dependency

One new owned SNDR030008BD clones the established Pritchard inquiry-offer descriptor's category/output/other fields while changing its ID, name and WAV path. The existing020008FD Act1Walk VMAD receives only `RecordedDebriefSaved450`; old properties and alias/fragment tail remain literal. Header count increases by one, nextID becomes8BE;8BE is unused. All other records/paths, saved-caption860, journal818 and landmark8BC remain literal. Inverse reconstructs exact parent451 without embedding its raw records.

For actual use this addon also requires the separately reviewed matching Act1Walk source change, compiled locally using the existing SDK, and the exact local approved WAV at `Sound/FX/MeridianRecordings/pritchard_saved_debrief450.wav`. Reviewed compiled PEX fingerprint54CB9DB767E9CF925A231C3173A42A1ECCD258B6A249572269CFC255D7F3F8F2 is provenance, not a distributed binary or a universal compiler-output promise. The source's optional binding absent preserves the old text path; configured saved debrief requires a real nonnegative playback handle and current acknowledgment before the next offer. Other outcomes are preserved. Later cancellation during the pre-existing subsequent inquiry/road handoff is not globally repaired by this change. Do not pair this recording with the older canonical saved-caption text.

## Evidence and limits

The new CLI was exercised with exact public LF and historical CRLF parsers: both forward outputs matchB05F; inverse matches71283. Wrong parent, occupied output and unapproved parser all refuse; occupied bytes remain unchanged and the bad parser is rejected before import. These are addon-recipe checks, not repeated controller/compiler tests.

Previously reviewed matching source compiled1/0; seven simulated full-controller tests cover success, absent binding, failed handle, cancellation, combat, actual registered simulated load callback and actor/player replacement. An omitted acknowledgment gate fails the no-offer assertion. These tests model handles and callbacks, not audible output or native event delivery. The8.4-second mono24kHz preview has exact23-token offline ASR; no human/native acting or in-game hearing approval is claimed. The audio-integrated successor is not installed by this packet. Historical451 retained the text/landmark only; do not borrow that retention as audio acceptance.
