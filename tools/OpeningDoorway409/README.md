# Wreck doorway visibility: fixed-parent409 recipe

This optional source recipe reproduces one reviewed development addon delta: reduce the lower doorway shrub silhouette beside the derailed boxcar. It uses your existing matching project addon and your local licensed Fallout4.esm. It does not rebuild or install the opening stack.

Required parent addon SHA256:
`D94F47F14080F4627C56BF279E8A6FDB0427A5CE295AB90EB9AE577BA0F98D55`

Exact output SHA256:
`3890850C94DF82A8CFFA47A692BDB2BFADC9D2424BBFAFAC77B0BCE1628E1341`

Use Python standard library and the already published `tools/OpeningDispatch277/plugin_bytes.py`, SHA256 `7B8B8AB05E596F3C8108B64A68B0428CDEAA6731EA4BC3FBCE782C627C19E094 (public LF) or 85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C (local CRLF)`. Pass the parser explicitly. No downloaded dependency or native asset is included.

```text
python -O doorway409.py forward --input parent-addon.esp --master Fallout4.esm --parser tools/OpeningDispatch277/plugin_bytes.py --output doorway-addon.esp
python -O doorway409.py inverse --input doorway-addon.esp --parser tools/OpeningDispatch277/plugin_bytes.py --output restored-parent.esp
```

Both modes require exact input hashes and a new output path. Forward streams record headers and seeks past unrelated bodies in the local master, reading only two bounded native REFR payloads, 00056BD0 and 00056BD2. Their raw hashes, bases, flags and ancestry must match. No native record payload is stored in this packet. Inverse needs no master and returns the byte-identical parent. Existing input/output files are never overwritten.

The existing CELL0000DDE6 XCRI mesh2884260722 contains exactly those two members. Release that complete group (34 to33 meshes,93 to91 reference pairs). Add both loose original native overrides: D0 gains only InitiallyDisabled0x800; D2 stays byte-identical and enabled. Preserve all five XPRI entries, NoPreVis flags, all other cell fields, all other188 addon records and paths, and header nextID8B1. Header count188 to190 is mechanical; no new project ID or scene pose is allocated. Removing render foliage does not establish a traversable route.

Root historically retained this delta as410, before later unrelated addon changes. Actual411 and its independent visual review support a modest reduction in lower doorway branches, with more visible floor/woodland through the damaged boxcar. Remaining brush persists. Weather/lighting and body pose differences are excluded from attribution. The actual411 image is not included here; evidence.json records its hash. The historical410 install receipt preceded that visual observation and itself marked appearance unverified; later411 review is the separate narrow visual evidence.

No physical walking, collision/Havok, pickup/BOOK reading, culling performance, voice, quest route, old-save or full-opening acceptance is claimed. This source recipe does not select later retained journal, scene, actor, world or script changes. Keep your separately reviewed stack versions. No plugin, native mesh/material/record payload, compiled script, SDK, raw runtime log, save or private path is published.

Parser compatibility amendment: only these two exact byte hashes are accepted before import; arbitrary normalized or modified parser files are refused. The LF and CRLF files contain identical code after line-ending comparison. Historical evidence/CLI parser pins remain records of the original CRLF validation; this amendment does not reclassify or rerun those results.
