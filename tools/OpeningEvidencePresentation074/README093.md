# Preserve the093 passive wreck cargo scene

This independent source step adds exactly three owned REFR placements887–889: two spilled parcel props and one salvage cask, referring to existing stock STAT bases. It adds no inventory, activation, quest behavior, new model or texture. All existing nonheader records and their group paths remain literal, including body, clues, dispatch, crate, arrival, scripts, voices, terrain and precombines. No plugin binary or stock asset is supplied.

Independent review of Root's094 native image accepted this as a narrow development improvement: the textured parcel stack and separate cask are visible, with the existing body and evidence unobscured by the new cargo. Root subsequently installed the exact093 output as development095, retaining088 rollback. Some feet and the cask base are partly occluded, so full contact, collision/Havok, physical walking, ordinary targeting and finished-opening acceptance remain unverified. The separately frozen095 installation receipt is the authority for installed state; this reproduction tool performs no installation.

## Exact reproduction, explicit new output

Python3 standard library only, with sibling `apply_pose.py` available:

```text
python3 tools/OpeningEvidencePresentation074/apply_cargo093.py --input <exact-private088-addon> --output <NEW-private093-addon>
```

Input SHA256 (675893 bytes):
`E22977959F83B15280F82CC9C7CED04A319A9632F470ED73F741036A7DEA70F7`

Output SHA256 (676220 bytes):
`A7557399DD1325DE9F84580A5D0193F9274C5E27F62481AE57AFFB72B8698A1A`

`cargo093.json` contains only owned placement metadata: normalized reference/base IDs, exact float32 poses/scales, editor IDs, record hashes and header/template pins. No binary payload is embedded. The patcher restricts IDs887–889, their expected roles and two permitted stock base IDs independently of the manifest. It checks exact input hash, template identity/type/shape/flags, header shape/count/nextID, and new-ID noncollision. It constructs only EDID/NAME/DATA/XSCL subrecords, preserving template header bytes except size and ID. New references are appended to the single existing DDE6 temporary-child group containing the unchanged template. No groups are added or moved.

The only old-record change is HEDR count119→122 and nextID887→88A; containing group sizes change mechanically. All old nonheader bytes and non-size group metadata are checked literal. Removing the three inserted references and restoring the original header must recover the entire original file before output creation. Complete output hash must match reviewed093. Malformed boundaries, duplicate IDs, unexpected compressed/extended target/header records, template shapes or group identity are refused. Unselected compressed records remain opaque and literal. Explicit output uses exclusive creation, refusing existing files/symlinks; its directory must already exist. No default game paths, overwrite/install options or game calls exist. Guards remain enabled under Python optimization.

`validation093.json` records exact private-fixture reproduction/inverse, wrong same-size input refusal without output, existing-output preservation and all prior074/079/080/086 reproductions. Canonical LF source hashes are distinguished from product hashes. Private fixtures/output remain local in the ignored build directory. No new general suite or game test ran as part of source preservation.
