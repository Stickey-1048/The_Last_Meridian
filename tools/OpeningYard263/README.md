# Outdoor sign263 addon recipe

This four-file, standard-library Python recipe reproduces **one frozen addon**, not a fresh build or installer for the complete Meridian stack. It neither launches the game nor changes an installed file. The initial outdoor yard, controls, source scripts and appearance still require their separate reviews and native acceptance. Forty-four later-yard references remain unreleased. This is a separate sign-only successor to source261. Only owned placard030008A3 changes: scale0.35 to0.20, Y76536.6171875 to76537.0625, retaining its post and all other content. No camera, helper, player point or NPC changes are included. The new render envelope lies inside the old envelope; actual mount appearance and smaller lettering legibility remain unverified. Source261 footer/native gates are separate, and this candidate has no retention approval.

Keep `outdoor263.py`, `plugin_bytes.py` and `scene263.json` together. No workspace scripts, installed directory assumptions, downloads or packages are used. Python 3.11 or later is suitable.

## Exact local inputs and CLI

Supply your own existing project snapshots and licensed game file. Input hashes are mandatory; this is deliberately not an automatic rebase onto a newer build.

| Input | SHA-256 |
|---|---|
| Retained236 `TLMCommonwealthOpening141.esp` | `76651536485A22F414918E223B31A0A3906862E956BAB1BE811C9387B97B4F3B` |
| Project `TheLastMeridian.esp` | `C715B7C1BD70562A31065E915708CC6B067FC90D7D803806FF4AE3AE4DA008F2` |
| Project `TLMWorldSlice.esp` | `A4F0321BC451ABEA4A2EFD710A2522360344AD893A449B3B80BF7A01B594B3CD` |

`Fallout4.esm` supplies only the original CELL0000DDB6 container and its parent headers, read locally and checked against the frozen CELL hash in the metadata. No raw licensed cell, mesh, material or plugin is supplied in this packet. The message hex templates contain the project's three newly authored text-only messages.

Example relative paths (replace the input locations with your local files):

```text
python outdoor263.py forward --input snapshots/parent236.esp --master snapshots/TheLastMeridian.esp --world snapshots/TLMWorldSlice.esp --fallout4 licensed-game/Data/Fallout4.esm --output private-output/outdoor263.esp
python outdoor263.py inverse --input private-output/outdoor263.esp --original snapshots/parent236.esp --output private-output/restored236.esp
```

Forward output is exactly `B4B590DB55AAF32243AABBE53DC806FC0A0E88524239D9EA480D3D7D6F3B1B22`. Inverse output is byte-for-byte the original `76651536485A22F414918E223B31A0A3906862E956BAB1BE811C9387B97B4F3B` addon. The forward implementation also verifies the complete inverse before creating output. Validation uses explicit exceptions and remains enabled under `python -O`. Both modes refuse an existing output file or symlink. Forward mode refuses output inside the supplied licensed game Data directory. Neither mode replaces or installs an output automatically.

The five original yard references use the existing Commonwealth persistentCELL18AA2/group8 convention; passive scenery uses DDB6/group9. The original Mercy control/return pair241, five preview properties and three messages, and the unvoiced Rail directions are included. All old236 nonheader records and paths remain literal; the native cell container remains literal. The full inverse removes only the introduced records/containers and restores the original header.

## Separate local sign derivation inputs

The addon names three additional asset paths; **this producer does not generate or distribute them**. Use the separately reviewed project201/246 art recipes with your locally licensed inputs:

- Native `Fallout4 - Meshes.ba2` entry `meshes/setdressing/signage/signwrightsinn01.nif`, source hash `5073714D2FEF58C7EF07AA8B1D0B4BF359D78E92BA4787270D0CDBE9F257800C`. The accepted201 local derivative has hash `BC3FCDEEC8E50C1402EB2D6C1AEF0BE718F0A009389C0E1FE79A651D8AB10018`. The project UV recipe maps the existing vertices onto the painted face; positions, topology, normals and collision remain native.
- Native `Fallout4 - Materials.ba2` entry `materials/setdressing/signage/signstores01.bgsm`, source hash `0DAE1A28B4F911CDDF7BE09430B88340E23F7105CD24D17016991EF68279E9DE`. The accepted201 material derivative is `2102F3A593500DBDB9EDD4CDB738012F1558A3DF996BE7247FE8661D9453B804`.
- The project's owned246 painted DDS, hash `09BFA36C573D539923B85AE614C8768E5C14B3247C49A424607C90FB1D7B4E2E`. Its separate raster recipe uses a caller-supplied licensed font; no font is included here.

For249c, the accepted201-derived mesh changes only its material string to `materials\TLM\Signs\IronJunction249.bgsm`; that material changes only its diffuse path to `TLM/Signs/IronJunction249_d.dds`. The DDS is byte-identical owned246 paint. The resulting required files/hashes are:

| Separate file | SHA-256 |
|---|---|
| `Meshes/TLM/Signs/IronJunction249.nif` | `1651519758C12B5F0E377BAD42C14AC1A4C70B954F3DEC0D1B0F9445222520B9` |
| `Materials/TLM/Signs/IronJunction249.bgsm` | `80F57828B8E455589695576D9351D25DB4F931EB31529F77EB873981E8867DE0` |
| `Textures/TLM/Signs/IronJunction249_d.dds` | `09BFA36C573D539923B85AE614C8768E5C14B3247C49A424607C90FB1D7B4E2E` |

The normal texture remains a licensed game dependency. Local mesh/material derivatives and generated plugins must stay outside this publishable source packet. These hashes are provenance, not an assertion that mounting, lighting or legibility has passed in the game.

## Separate SDK/runtime requirement

The preview requires the separately reviewed `TLM:NightMailWalk` source249 with `InitialYardOnly` defaultfalse and the five preview properties. Its source hash is `43306401D641BBC6822D0E9B03CB14F922BBFE22C4694C538DDD397AE70FF742`; the reviewed compiled PEX is `CA2A108D61567A70B0A3CF94F9847AE2CD66A72171CFC6F3056227CD79CD8474`.

No SDK, compiler, source dependencies or compiled PEX is included or built here. Compile that reviewed source separately with your local Creation Kit SDK and project script dependencies, or use the separately reviewed project component. A fresh compiler output may contain different metadata and needs its own validation; this addon producer does not certify it. An older PEX is not a supported substitute.

The two changed existing component files are the addon and `Scripts/TLM/NightMailWalk.pex`; the three sign paths are additions. That complete temporary component changes a pre-existing72-file stack to75 files, preserving its other70 files. This packet alone neither creates that stack nor grants installation, native-test, physical-walking, owner-release or full-act approval.


## Current integration status

The source in `scripts/Source/User/TLM/NightMailWalk.psc` now includes the preview249 behavior with the narrow journal264 ordering correction: hide objective10 before completing it, keeping all context checks. Canonical LF source SHA-256 is `92B368C8982E7445E3A04F543AED05F7E037E535470D1A72CEFC7ADBBC29C91D`; the separately compiled private runtime is `D07E3FAD2D10394278629F8EA332267333076261AB23583952AC1FCEF12A15B0`. The historical249 hashes above identify its parent, not the selected264 runtime.

Actual private260 displayed the complete semicolon directions and loaded an outdoor sky, rocky terrain, trees and rails. Its greeting and explicit preview boundary appeared, but objective10 was hidden and incomplete afterward; return was not verified. Actual268 verified the corrected hidden-and-completed objective10, full directions, smaller readable sign, outdoor arrival, genuine introduction and normal unresolved return. See `../../docs/validation/opening-preview268/README.md` for evidence and remaining visual, loading and voice limits. The prior236 baseline was restored after the temporary test; retention is a separate reviewed step. This source recipe is a draft candidate, not an owner-ready demo, a complete Act One, or proof of physical walking or new voice playback.
