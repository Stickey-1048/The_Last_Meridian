# Retained porch workbay413 / development419 recipe

A fixed-parent, source-only reproducer for the historical retained porch arrangement: one worn side table, closed storage beneath, and the existing lantern moved from the travel chest onto the table. It adds two passive scenery references, not a container, chair, clue, readable letter or new interaction. Bench, chest, water, sign, actors, travel controls, terrain and prior doorway cleanup stay unchanged.

Exact input addon:3890850C94DF82A8CFFA47A692BDB2BFADC9D2424BBFAFAC77B0BCE1628E1341. Exact output:405DA7217ABA18DBA5031E597966A6D00D4874FBEE8DE4EEF4F5DA846D93D5A5. Inverse restores the complete input bytes. New references030008B3/8B4 use official STAT0006F9DA and000211F7; existing03000892 changes DATA only. Header count190 to192, next8B1 to8B5; reserved bench8B1 and hat8B2 are absent. XSCL precedes DATA on both new references, matching the accepted ordered candidate.

## Local use

Python3.9+ standard library. Supply the already-public parser `tools/OpeningDispatch277/plugin_bytes.py`, exact SHA7B8B8AB05E596F3C8108B64A68B0428CDEAA6731EA4BC3FBCE782C627C19E094 (public LF) or 85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C (local CRLF). No new package or dependency install. Guards use explicit exceptions and remain active under `python -O`.

The data transform needs only your project-owned historical parent addon and that parser; it does not need to read native donor records. Playing a derived output requires your locally licensed Fallout4 master/assets and the exact existing project stack. Native model dependencies include `SetDressing/PlayerHouse_Ruin/PlayerHouse_Ruin_TableKitchen02.nif`, `SetDressing/ConcMuseum/WoodCrate03.nif`, and the existing `SetDressing/LightFixtures/Lantern01.nif`. No game records, meshes, materials, textures or compiled scripts are included here.

From the repository root, using new local output paths:

```sh
python tools/OpeningPorch413/porch413.py forward --input local-owned/parent-addon.esp --parser tools/OpeningDispatch277/plugin_bytes.py --output local-output/porch.esp
python tools/OpeningPorch413/porch413.py inverse --input local-output/porch.esp --parser tools/OpeningDispatch277/plugin_bytes.py --output local-output/parent-restored.esp
```

The output must not exist. Exclusive creation protects existing files; input overwrite and a different parser/input are refused. This writes a requested output only, without installation, manifest/profile/save changes, game launch or activation. It is not a fresh build of the complete75-file private stack. It deliberately excludes later journal422 and the still-uninstalled fedora rebase: do not apply it over a later parent. Exact hashes will refuse that input.

Actual local optimized CLI checks passed forward, inverse, wrong-parent refusal and occupied-output refusal. Generated plugin files and raw logs remain outside this three-file text packet.

## What was actually seen

Development419 was retained historically with only the addon changed; other74 files and six profile files were recorded unchanged. One existing original203/305 porch view in420 clearly showed the worn tabletop and relocated lantern in the foreground right, with bench and readable sheriff sign still visible and the old lantern/chest position freed. Independent review accepted only that modest visible furnishing benefit.

Actual420 image SHA:DFFEC283D48581C3B815A4540E4127ED3460EF8D516C50FBCDFD414FDAC3FA37. The image is not included or altered here. Table feet and the under-table crate were below frame, so native grounding, crate visibility/fit and full three-object acceptance remain UNVERIFIED. Saved source geometry support/contact checks are separate from that partial image. The ragged roof/sky gap remains unresolved; lighting/weather differences are not credited to the props. No physical passage, AI/nav, collision/Havok, seat use, control activation, audio, old-save or full-opening pass is claimed.

This packet contains a standalone guarded recipe and provenance only; it changes no canonical outfit/gameplay source and publishes no private binary or asset.

Parser compatibility amendment: only these two exact byte hashes are accepted before import; arbitrary normalized or modified parser files are refused. The LF and CRLF files contain identical code after line-ending comparison. Historical evidence/CLI parser pins remain records of the original CRLF validation; this amendment does not reclassify or rerun those results.
