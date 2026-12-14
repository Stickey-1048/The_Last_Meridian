# Existing maintenance ledger: visible clipboard

This optional addon delta presents the existing maintenance-ledger BOOK as a clipboard on the right side of the existing wreck evidence board. It changes only owned BOOK 01000817 MODL/OBND and the XYZ of original reference 02000902. The ledger's text, BOOK flags/scripts, name, rotation, scale, quest aliases and pickup callbacks stay unchanged. No new clue, prop, ID, asset, reward or evidence rule is added. Gantt's primary dispatch and the separate marshal's journal remain unchanged. The accepted Pritchard report-choice caption from development 334 stays exact.

## Reproduce the one addon delta

Use Python's standard library and the separately published `tools/OpeningDispatch277/plugin_bytes.py` with SHA256 7B8B8AB05E596F3C8108B64A68B0428CDEAA6731EA4BC3FBCE782C627C19E094 (public LF) or 85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C (local CRLF). The script derives the project-owned BOOK override from your matching local main plugin. It does not bundle or extract a native mesh, material, plugin record, audio, PEX or SDK file.

```
python tools/OpeningLedger333/ledger333.py forward --input parent-addon.esp --main TheLastMeridian.esp --world TLMWorldSlice.esp --parser tools/OpeningDispatch277/plugin_bytes.py --output new-addon.esp
python tools/OpeningLedger333/ledger333.py inverse --input new-addon.esp --parser tools/OpeningDispatch277/plugin_bytes.py --output restored-addon.esp
```

Pinned parent addon: 8C3620915F0C718090D1A73EC43337BA5DEA1B1A65B14B10F420D53BA3B3DB48. Main: C715B7C1BD70562A31065E915708CC6B067FC90D7D803806FF4AE3AE4DA008F2. World: A4F0321BC451ABEA4A2EFD710A2522360344AD893A449B3B80BF7A01B594B3CD. Output: CB3940F707EF52477A3F71AC3D1928632C27C3BEF98EE668D12EC7E18B72D435. The inverse restores the exact parent. Header count 182 to 183; next local ID 8B1 remains reserved and unchanged. All other old records/paths, including the Pritchard caption, are byte-literal.

The fixed-parent recipe rejects mismatched inputs, an occupied output and a different parser; it verifies the whole inverse before writing forward output. A candidate supplied as a parent is rejected before output. Outputs use a new selected file and are never activated by the script. This is a narrow addon recipe requiring matching project inputs, not a whole-installation rebuild.

## Source fit and observed limits

The model references existing `Props/Clipboard.nif`. A locally inspected clipboard rendering supplied an enclosing OBND [-9,-11,0,9,13,2]. The reference keeps its authored rotation and scale; only XYZ moves. The source fit sampled 81 points against the existing board lid (board XSCL 1.5), with about 0.04976 units of modeled separation. Source-render envelope gaps to the journal/casting/drawbar are about 55.87/5.03/9.05 units. These are source measurements, not native collision-hull or Havok-settlement proof. Initial marker reach is 178.36 units, greater than the existing 160-unit pickup guard; ordinary approach is still required and has not been certified here. The same BOOK base is also used by legacy prototype 0100087B; its inherited clipboard model/unchanged pose is not certified or released.

Actual 335 supplied two fixed fresh-wreck frames. Sam's independent review accepted narrow visual discoverability: a complete clipboard outline, paper and clip visible at lower right, distinct from the casting and loose journal; primary dispatch case remains visible. Model printing is not certified ledger text. Weather/lighting/ragdoll differences prevent a controlled whole-scene comparison. The two discrete frames are not a continuous physics test. The original first frame is included below as an exact JPEG byte copy; its older local filename ended in .png, but its actual codec is JPEG. No image was edited or re-encoded.

![Actual 335 fixed fresh-wreck view: visible ledger clipboard](native335.jpg)

Root applied historical **development 340 retention** as manifest 5A3961655BBA148E9940F3C215AA6D38A4533E4D06DF01120AB519D4917E933A: 75 files, only the tested addon changed; other 74 files, six profile files and 555 protected regular files unchanged/no additions, temporary QA/startup off, game/managers closed. This retains a narrow visual-discoverability improvement; it does not extend the observation into interaction or full-game acceptance. No actual pickup, BOOK reading, Havok, ordinary walking, prototype, full opening or audio acceptance is claimed. No new runtime script or approved voice text changes. Source/Sam rebase provenance, actual 335 visual review/observation and historical 340 retention hashes are in evidence.json. Later development iterations may supersede this historical instance.

Parser compatibility amendment: only these two exact byte hashes are accepted before import; arbitrary normalized or modified parser files are refused. The LF and CRLF files contain identical code after line-ending comparison. Historical evidence/CLI parser pins remain records of the original CRLF validation; this amendment does not reclassify or rerun those results.
