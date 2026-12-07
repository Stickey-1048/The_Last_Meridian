# Opening detail451: saved-wagon debrief and roadside outcrop

A versioned source-only recipe for two independently reviewed, disjoint changes to an exact local project addon. It reproduces historical451, not the latest complete private installation. It neither installs nor reconstructs the whole75-file opening stack. No plugin, WAV, PEX, native record payload, model, SDK, save, raw log or personal path is supplied.

The parent is the journal448 addon. The separate `OpeningJournal448` recipe documents the preceding fixed-parent journal step; it does not create every earlier stack dependency. Supply your own exact local parent, main plugin and WorldSlice project plugin, plus the existing public parser.

| Local input/output | SHA256 |
|---|---|
| Parent448 addon | 59A5ABF8C941BE91C2E66F6A6563A02944B3104557EE64550F255E18F157DBD0 |
| Main message authority | C715B7C1BD70562A31065E915708CC6B067FC90D7D803806FF4AE3AE4DA008F2 |
| WorldSlice identity/occupancy authority | E2D994DE1FACDAB92A1A64BA89296EC24831E19C1FA78BE4D2F7B57F2D357423 |
| Result451 addon | 71283DA0F71921A977C173A330AEC5A362DD6C22C5AF178CC7C816402A7403CF |

```text
python -O detail451.py forward --parser plugin_bytes.py --input parent448.esp --main local-main.esp --world local-world.esp --output detail451.esp
python -O detail451.py inverse --parser plugin_bytes.py --input detail451.esp --output restored448.esp
```

Parser dependency: already public `tools/OpeningDispatch277/plugin_bytes.py`. Its two exact accepted representations are LF7B8B8AB05E596F3C8108B64A68B0428CDEAA6731EA4BC3FBCE782C627C19E094 and historical CRLF85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C. Hash is checked before import; unknown parsers are not normalized or imported. Output must not exist, including a symlink. Explicit refusal checks remain enabled under optimized Python. No output directories, installations or parser bytecode caches are created.

## The two changes

Existing Main-owned MESG01000860 gains only its DESC override, preserving the sole Continue button and every other field. The150-character ASCII caption becomes:

> Owen Pritchard: "The dispatch is here, and Nell Fenwick's wagon got through. A letter shouldn't ask a stranger to settle the whole road. I'm obliged."

This acknowledges delivery and the saved wagon without attributing all rescue action to the player or promising a title/reward. The line does not assume Abel survived. It leaves every other outcome and the prior920-character journal literal. There is no voice or controller change in451.

One new passive REFR030008BC uses the existing native RockBoulder03 STAT0002F79B at the reviewed north-road-shoulder pose beside the retained stump, scale1.5. Its stock model remains a locally licensed dependency; no model/material/terrain/native base is distributed or altered. The reference uses the existing Commonwealth DDE6 temporary group9; all prior records and paths remain literal. Header count202 to204, next8BC to8BD. Reserved bench8B1 remains absent. The recipe derives the existing reference header/group path from the caller's exact project parent and derives the message from the caller's exact main plugin; it embeds no raw source records.

Prior finite source assessment found zero sampled render-triangle contacts with the selected overlapping native components, clearance from known source actor/marker envelopes, and the protected route corridor outside the new outcrop. Irregular rock seating deliberately embeds12 units below the lowest of nine sampled bottom-band terrain locations. Those are source measurements, not continuous support, decoded Havok, navmesh, camera visibility, physical walking or native rendering proof. No geometry scan is repeated by this recipe.

## Evidence and limits

The new optimized CLI produced exact71283 and its inverse exact59A5. Wrong parent, occupied output and unknown parser refuse; occupied bytes are preserved and unknown parser code is never imported. Only that bounded entrypoint was exercised; no geometry, controller tests, SDK compiler, native game or full suite was rerun.

Historical451 was actually retained as one addon change in a75-file development stack; other74 files, six profile files and regular556-file protection were preserved. No game was launched for that retention, and caption rendering, boulder appearance/visibility/collision/walking and complete opening remain unverified. This is historical component provenance, not a claim that451 is the current full stack. The separate `OpeningDebrief450` recipe consumes exact451 for its optional recording binding; that later source/audio component has its own dependencies and limits. Subsequent combined private additions do not change this fixed recipe's input/output identities.
