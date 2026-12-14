# Gantt's working journal448

A fixed-parent recipe adds one 33-word original character note to the existing Rail Marshal's Journal, BOOK 01000818. Gantt notices how neat records can tempt an investigator into mistaking order for an explanation. It is a small personal beat in an existing optional readable, not another instruction or new plot fact.

> The dates look better lined up. That is the trouble with careful notes: sooner or later the neatness starts pretending to be an answer. Owen, leave room for what we have not found.

Approved documents.json gantt_dispatch already addresses Owen and separates a name to check from a provable accusation. The journal's existing dates/signature discrepancy supplies the subject. This new unvoiced prose expresses Gantt's caution; it adds no faction, recognition, backstory, reward, player promise or causal conclusion. All five existing paragraphs remain byte-literal, including the contiguous clue block and the sealed-dispatch-versus-optional-ledger delivery directions. The primary dispatch815, maintenance ledger817 and journal818 stay distinct.

## Reproduce with your exact local inputs

Python 3.9+ standard library and the already public tools/OpeningDispatch277/plugin_bytes.py, supplied explicitly. The parser must have exact raw SHA256 7B8B8AB05E596F3C8108B64A68B0428CDEAA6731EA4BC3FBCE782C627C19E094 (public Git LF) or 85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C (known historical CRLF). Both are checked before import; arbitrary parser normalization is not accepted. Explicit guards remain active under python -O.

Input addon SHA256 DBAA09F302325441ACEAE91A0FCE7F6CB5AF5696D4F05215D78CDA57B4A0686A. Output 59A5ABF8C941BE91C2E66F6A6563A02944B3104557EE64550F255E18F157DBD0. Inverse restores the full parent byte-for-byte. Later live addons must not substitute for this fixed parent.

```sh
python tools/OpeningJournal448/journal448.py forward --input local-owned/parent-addon.esp --parser tools/OpeningDispatch277/plugin_bytes.py --output local-output/journal-addon.esp
python tools/OpeningJournal448/journal448.py inverse --input local-output/journal-addon.esp --parser tools/OpeningDispatch277/plugin_bytes.py --output local-output/parent-restored.esp
```

Output directory must exist and output file must be absent. Input/parser overwrite, wrong parent, body drift and occupied output refuse. This transforms only an exact locally held project addon; no plugin, native record payload, mesh, texture, PEX, SDK, audio, save, runtime log or private path is bundled. Playing the addon requires the matching project stack and locally licensed Fallout4 assets. This is a versioned one-addon recipe, not a complete 75-file stack rebuild or installer.

## Scope and evidence

Only existing BOOK 818 DESC changes. Body 738 to 920 ASCII characters, one 180-character/33-word paragraph plus its separator, under the 90-new-word limit. All existing other book fields, readable flags, scripts, record keys/paths, header count/next ID, actors, aliases, quests, scenery, audio and all other records remain literal. Necessary enclosing byte-size fields change; no new ID or prop.

Actual optimized CLI checks used the frozen pre-install 448 parent and public LF parser: exact forward, full inverse, wrong-parent refusal/no output and occupied-output refusal/unchanged file all passed once. Generated binaries and logs stayed outside this packet. Source readback/inverse verifies preservation and encoding, not page layout or native reading.

Root historically retained development 448 as a source-reviewed one-addon change, preserving the other 74 product files, six profile files and audited regular state. It did not launch the game. Native journal display/reading, interaction, physical walking, audio and full-opening acceptance remain unverified. Existing native captures do not certify this new paragraph's rendering. No audio was regenerated or recast, and no spoken dialogue was rewritten. evidence.json binds the narrow source/retention facts; no fresh native result is implied.
