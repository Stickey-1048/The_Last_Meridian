# Pritchard hat appearance recipe402

Source-only, uninstalled appearance candidate for the original Owen Pritchard. One stock Battered Fedora silhouette replaces his Green Rag Hat in his unique fixed outfit; his worn coat stays. Ada keeps her existing mechanic jumpsuit. No face, head-part, race, voice, actor, AI, weapon, quest, progression, player-point or script record changes.

This tool adds owned ARMO030008B2 and overrides original outfit01000F87's second item only. It copies official Fedora appearance metadata but retains original Green Rag Hat energy-resist10 effect, value2, weight.5 and health0 DATA. The native Fedora Luck1 effect is not used. Native hair/slot masks and INRD appearance data intentionally differ; unchanged hair compatibility or all runtime equipment semantics are not claimed. Bench030008B1 stays reserved and absent.

## Exact local inputs

Python3.9+ standard library, plus the already-public `tools/OpeningDispatch277/plugin_bytes.py` parser, supplied explicitly and SHA-pinned to7B8B8AB05E596F3C8108B64A68B0428CDEAA6731EA4BC3FBCE782C627C19E094 (public LF) or 85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C (local CRLF). No package installation. Guard predicates use explicit exceptions and remain active under `python -O`.

You must provide your locally licensed `Fallout4.esm` and exact project-owned plugin inputs:

- Parent addon D94F47F14080F4627C56BF279E8A6FDB0427A5CE295AB90EB9AE577BA0F98D55.
- Project main C715B7C1BD70562A31065E915708CC6B067FC90D7D803806FF4AE3AE4DA008F2.
- Project world E2D994DE1FACDAB92A1A64BA89296EC24831E19C1FA78BE4D2F7B57F2D357423.

The reader streams only four exact native ARMO/ARMA donor payloads, validating their hashes locally. No licensed record or mesh is bundled. The actual official model dependencies are `Clothes/Residents/3HatGO.nif`, `3HatM.nif`, and `3HatF.nif` in the licensed mesh archive. The source402 audit found those exact files locally; this portable CLI does not decode archives or certify runtime equipment/fit.

From the repository root, with locally supplied inputs and a new output outside game Data:

```sh
python tools/OpeningWardrobe402/wardrobe402.py forward --input local-owned/parent-addon.esp --main local-owned/main.esp --world local-owned/world.esp --fallout4 local-game/Data/Fallout4.esm --parser tools/OpeningDispatch277/plugin_bytes.py --output local-output/wardrobe.esp
python tools/OpeningWardrobe402/wardrobe402.py inverse --input local-output/wardrobe.esp --fallout4 local-game/Data/Fallout4.esm --parser tools/OpeningDispatch277/plugin_bytes.py --output local-output/parent-restored.esp
```

Forward emits exact B1691DEB7D47B19794DB3B5D0F17608A769A878BAD81D601ACA5C0452CA621BD. Inverse emits exact D94 parent. Output must be new: exclusive creation protects existing files, input overwrite and output inside the supplied licensed Data directory are refused in both modes. This writes a requested local output only; it does not install, edit a build manifest, touch profiles/saves or launch the game. No canonical outfit/public gameplay source changes are part of this packet.

Actual local optimized CLI checks passed forward, exact whole inverse, wrong-parent refusal, and occupied-output refusal. Private generated plugin files and logs stay outside this packet. This is a fixed-parent addon reproducer, not a fresh build of the entire75-file private stack.

## Limits

Source402 independently accepted only. No native wardrobe image, installed change, fit/clip pass, old-save reequip, gameplay, movement, audio or complete-opening verification exists for this candidate. Existing actors can retain prior equipment until normal engine reequip; no forced equip, reset or item grant is provided. The failed roof candidate used the same8B2 only in a separate rejected derivative; never compose it with this fixed-parent recipe. The earlier Newsboy Cap draft was rejected after exact official localized-name lookup, and is not published here.

Parser compatibility amendment: only these two exact byte hashes are accepted before import; arbitrary normalized or modified parser files are refused. The LF and CRLF files contain identical code after line-ending comparison. Historical evidence/CLI parser pins remain records of the original CRLF validation; this amendment does not reclassify or rerun those results.
