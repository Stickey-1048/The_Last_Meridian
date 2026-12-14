# Passive Mercy road-edge438 recipe

A fixed-parent source-only reproducer for three wooden roadside panels extending the existing Mercy approach fence composition. They give the authored route a clearer human-made edge without adding another clue, loot target or quest. All existing scenery, actors, controls, markers, ground paint/heights/normals, cell/precombine/navmesh data, journal, hats, scripts and voices remain unchanged. These are gapped/raked hillside segments, not a certified continuous or load-bearing guardrail.

Exact addon input:442F704D8128B4062BF2ADFE5D74F40BF8C47306EF2F19600B1DAD937BE5C4AA. Exact output:DBAA09F302325441ACEAE91A0FCE7F6CB5AF5696D4F05215D78CDA57B4A0686A. Inverse restores the full parent bytes. Three new passive REFRs030008B9/8BA/8BB reference unchanged official STAT00118F79 FenceWoodStr03; no native record or asset is bundled. All183 actual prior nonheader major records and paths remain literal, new186. HEDR uses different units:199 to202; next local ID8B9 to8BC. Reserved bench8B1 stays absent, retained hat/workbay/tabletop IDs8B2 through8B8 stay literal. XSCL precedes DATA.

## Local reproduction

Python3.9+ standard library; no new package/dependency. Pass the existing public tools/OpeningDispatch277/plugin_bytes.py explicitly. Accept ONLY exact raw SHA7B8B8AB05E596F3C8108B64A68B0428CDEAA6731EA4BC3FBCE782C627C19E094 (public Git LF) or85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C (same code, historical local CRLF), checked before import. No arbitrary normalization. Guards use explicit exceptions and remain active under python -O.

```sh
python tools/OpeningRoadEdge438/road438.py forward --input local-owned/parent-addon.esp --parser tools/OpeningDispatch277/plugin_bytes.py --output local-output/road-edge.esp
python tools/OpeningRoadEdge438/road438.py inverse --input local-output/road-edge.esp --parser tools/OpeningDispatch277/plugin_bytes.py --output local-output/parent-restored.esp
```

Only the exact project-owned parent and parser are required by the transform. Playing the result requires your locally licensed Fallout4 master/assets and matching project stack. Stock model dependency: SetDressing/FencesGrates/Wood/FenceWoodStr03.nif. No mesh/material/texture, native raw record, plugin, compiled script, SDK, runtime log, private path or geometry-triangle payload is distributed. Authored IDs/poses/scales/hashes are ordinary source constants. This is not a standalone fresh build or installer for the complete75-file stack.

Output must not exist; exclusive creation preserves occupied files. Wrong input/parser, occupied/absent new identities, changed mappings/ancestry/expected records and input overwrite refuse. Local optimized CLI checks used the actual public LF parser and frozen pre-install parent: exact forward, whole inverse, wrong-parent refusal and occupied-output refusal passed once. Generated plugins/logs stayed outside this packet. Current/later live addons must never be substituted for the required parent; hashes refuse them.

## Source design and acceptance limits

The existing unimplemented153 composition supplied the three XY/heading/scale choices, not old ID allocations. Actual current terrain and assets were checked before emission. One third-panel+.09536-unit foot residual was corrected by a single derived downward Z change; no position or angle grid. Final bottom-band render-vertex offsets over both height diagonals: [-10.0062,-.2221],[-3.8054,-.1242],[-3.1467,-.0501] units. Rough embedding is intentional source weathered-hillside fit, not native support certification.

Thirteen conservative native tree/SCOL envelope relationships were resolved against actual rendered triangles with zero contacts; three new panel pairs also had zero contacts. Current authored objects/actors and five native starting actor proxies were screened. Minimum conservative distance to the authored route centerline121.077 units leaves25.077 beyond its96-unit half-width. These are finite source proxies, not a global all-world, actual collision/Havok, AI/navmesh, spawn or physical-walking guarantee. Segments have gaps; no structural-joint certification.

Root retained development438 on the436 parent as a source-reviewed one-addon change, preserving GuideA10, other74 product files and six profile files. It did not launch the game. There is NO native438 after-image or visual/occlusion/traversal acceptance, and no new player point, camera, helper or native probe. Existing initial-wreck/porch captures do not establish that these panels are in frame. The intended larger route-legibility benefit, landscape balance, wind/culling behavior and all native interaction/save/audio/full-opening outcomes remain unverified. Source acceptance must not be relabeled as an observed game pass.
