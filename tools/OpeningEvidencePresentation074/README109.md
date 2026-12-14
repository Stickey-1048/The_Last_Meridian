# Preserve the106 roadside rock dressing

This next portable scene step adds exactly six owned passive REFRs88A–88F using existing stock base `02F79B:Fallout4.esm`. It supplies owned placement metadata only, without stock meshes, textures, a complete plugin or binary record payload. All existing body, case, clues, crate, cargo, arrival, actor, quest, script, voice, terrain and precombine records remain literal. No new geometry or API behavior is introduced.

Root's actual107 image and independent review accepted narrow development retention; Root subsequently installed this exact addon as **DEV110**. Its installation receipt associates manifest `39D8806929C47E9CF42F9477313990D8B342A95EEC04176B652D166C6CE12DB9` with the output hash below. The right side of the native image is partly cropped. This is scene dressing, **not LAND modification**, and does not establish all rock contacts, collision, physical walking, audio or full-opening acceptance. Installation and native observation are separate from this source tool, which does not install or launch anything.

## Exact portable reproduction

Python3 standard library only; keep sibling `apply_pose.py` available:

```text
python3 tools/OpeningEvidencePresentation074/apply_verge106.py --input <exact-private095-addon> --output <NEW-private106-addon>
```

Input SHA256 (676220 bytes):
`A7557399DD1325DE9F84580A5D0193F9274C5E27F62481AE57AFFB72B8698A1A`

Output SHA256 (676843 bytes):
`D18A69CFBFC07C18826E349C8AE8C6E3B27BB86E04839FD0BDFE8B862BCEB600`

`verge106.json` pins normalized owned IDs, expected role/editor IDs, base identifier, exact float32 poses/scales, record hashes and template/header hashes. The code independently restricts those six IDs, their roles and the sole permitted base. Exact input hash/size, template type/shape/flags/identity, HEDR count122 and nextID88A, new-ID noncollision, single target DDE6 temporary-child group, and record/group bounds are checked. It adds only EDID/NAME/DATA/XSCL references from the unchanged owned template header. HEDR becomes count128/nextID890; group sizes change mechanically. No existing group or nonheader record is moved or edited.

All old nonheader record bytes and non-size group metadata must remain literal. Removing only the six inserted references and restoring the original header must recover the full input. Exact output hash is checked before any output file is created. Malformed boundaries, duplicate IDs, unexpected template/header shape or compressed/extended target/header records are refused; unselected compressed records remain opaque and unchanged. Explicit output uses exclusive creation and refuses existing files/symlinks. There are no default game paths, overwrite options, asserted safety guards or game calls.

## Observed checks

`validation109.json` records exact forward/inverse reproduction against frozen106, preservation of all earlier074/079/080/086/093 reproductions, wrong parent and same-size tampered input refusal, manifest-pose tamper refusal and existing-output preservation. **Both normal Python and `python -O` were exercised**; every refusal remained effective and no refused output was created or overwritten. Runtime guard checks use explicit exceptions rather than assertions. Canonical LF source hashes are distinct from product hashes; JSON whitespace does not alter poses or bypass final output verification. Private fixtures/output remain in the ignored local build directory. No general test framework, fixture expansion, new native test, game installation or published binary is part of this source preservation.
