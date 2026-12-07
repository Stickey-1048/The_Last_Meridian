# Pritchard: report the optional ledger evidence

The late Pritchard menu used “There's something else from that train.” for a button that immediately reports the optional evidence. It now says **[Optional] Report the maintenance ledger.** This 41-character ASCII label already appears in the two earlier dispatch-related menus. The spoken caption, Continue button, ordering and existing outcome guards are unchanged. Reporting is distinct from handing over Gantt's dispatch and from reporting Ada's account. The choice does not require the marshal's journal on every eligible evidence path.

The private addon correction overrides only master MESG 01000869 ITXT1. Earlier messages 0100085B and 0100085E already have the accepted label and remain exact. Header record count 181 to 182; next local ID 8B1 stays unchanged. Existing Act1Walk.Report calls SQ01 stage41; its original unresolved/found-ledger/physical-comparison guards remain in force. No scripts or recordings change in this correction.

## Fixed-parent local recipe

Use Python's standard library and the separately published `tools/OpeningDispatch277/plugin_bytes.py`, SHA256 7B8B8AB05E596F3C8108B64A68B0428CDEAA6731EA4BC3FBCE782C627C19E094 (public LF) or 85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C (local CRLF). Supply your matching locally built project plugins. No plugin or licensed game records are bundled here.

```
python tools/OpeningReportChoice332/choice332.py forward --input parent-addon.esp --main TheLastMeridian.esp --world TLMWorldSlice.esp --parser tools/OpeningDispatch277/plugin_bytes.py --output new-addon.esp
python tools/OpeningReportChoice332/choice332.py inverse --input new-addon.esp --parser tools/OpeningDispatch277/plugin_bytes.py --output restored-addon.esp
```

Pinned inputs and outputs:

- Parent addon: AD8738F1E39A656FEA9B3C4ED9754DBD8C05BA6A4BD81F49E8E87FD879C8A154
- Project main: C715B7C1BD70562A31065E915708CC6B067FC90D7D803806FF4AE3AE4DA008F2
- Project world: A4F0321BC451ABEA4A2EFD710A2522360344AD893A449B3B80BF7A01B594B3CD
- Candidate addon: 8C3620915F0C718090D1A73EC43337BA5DEA1B1A65B14B10F420D53BA3B3DB48

The recipe refuses mismatched inputs, occupied overrides and occupied output files, verifies other records/paths and the whole inverse, and never installs its output. It reproduces this one addon delta from matching inputs; it does not rebuild the whole development installation.

## Validation and limits

An isolated canonical PluginBuilder build using cached dependencies passed readback/self-check in skeleton and synthetic-master modes. Its golden-report difference is exactly three existing button lines, because the canonical More constant covers all three menus. The accompanying test changes one corresponding expected label; footer, length and button assertions remain unchanged. Its menu method passed on fresh skeleton JSON (direct menu-only invocation) and with ordinary setup on fresh synthetic-master readback. The old expected label fails against the new readback. Four finite binary/canonical/refusal checks and two existing report-route tests also passed. All are portable checks, not game-play evidence; no full-suite claim.

Root applied development retention 334 as historical instance C0A71C15F333CC1D3A6742D7938D1E140F18157F36126FD6150F2B2554295A56: 75 files, only the addon changed; other 74 files, six profile files and protected 555 regular files unchanged, temporary QA/startup off, game/managers closed. **Native caption display and interaction for this late button remain unverified.** No full-opening, physical traversal, union or new audio acceptance is claimed. Later development iterations may supersede this historical instance.

Parser compatibility amendment: only these two exact byte hashes are accepted before import; arbitrary normalized or modified parser files are refused. The LF and CRLF files contain identical code after line-ending comparison. Historical evidence/CLI parser pins remain records of the original CRLF validation; this amendment does not reclassify or rerun those results.
