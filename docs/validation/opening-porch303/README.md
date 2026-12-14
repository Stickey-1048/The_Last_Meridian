# Porch floor cleanup 303

This fixed-parent source recipe releases one complete precombine singleton and disables its original floor vine. It addresses a source-proven floor intrusion with a modest visible reduction of fine stems in the actual fixed porch view. External shrubs remain. It does not remove all vegetation, change global precombine settings or add props.

## Reproduce the exact addon locally

Requires Python 3 standard library, the existing public `tools/OpeningDispatch277/plugin_bytes.py` passed explicitly (SHA256 `85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C`), exact private development299 addon `09C1DA11679D2589AE905E507788A47CF3088C312EA01C569053D15CCB3F79F8`, and the user's locally licensed Fallout4.esm. This is a versioned patch for matching inputs, not a full 75-file build or an installer.

```powershell
python floor303.py forward --input <299-addon.esp> --master <local>/Fallout4.esm --parser <repo>/tools/OpeningDispatch277/plugin_bytes.py --output <new-addon.esp>
python floor303.py inverse --input <new-addon.esp> --parser <repo>/tools/OpeningDispatch277/plugin_bytes.py --output <restored-parent.esp>
```

Forward must produce `5E41EA49C5597B27E8307C5658BAB38A68C143ED8FAD0AC67C423641DD405F44`; inverse returns exact09C1 parent. The reader traverses bounded master record/group headers and seeks past unrelated payloads. Only the selected original001C93FE record is read into memory, checked against its exact hash and parent path, then given the InitiallyDisabled flag. It does not export a native master or unrelated records. No licensed record bytes, meshes, materials, textures, plugin, PEX, SDK, audio, raw logs, saves or private paths are distributed here. Derived output stays with the user.

Explicit guards reject wrong input/parser/native provenance or shape, partial/duplicate singleton membership and occupied outputs, including optimized Python. Forward checks the full inverse before exclusive new output. No default game paths, install, launch, profile or build-manifest writes are provided. Local forward/inverse and wrong-parent/occupied-output refusal checks passed; they are reproduction checks, not new game testing.

## Exact scope

Current CELL0000DDE6 contains XCRI mesh883756055 with only reference001C93FE. The patch removes that entire mesh and its sole pair:35 meshes/94 pairs become34/93. Original native REFR001C93FE, base0004C901 VineGround01, receives flags0 to0x800 only. NAME, pose, scale and all other native bytes stay literal. The record is derived locally from hash `AA95972B4D757C59CC3B3ACAD6EDA88999F43480116515A1BB9F47731F07A7C7`.

All other CELL fields, five XPRI entries and NoPreVis flags00040080 remain literal. Every old addon record/path remains unchanged except the selected CELL XCRI and mechanical header count179 to180; next ID8B1 is unchanged. No new FormID, model, actor, terrain, quest, journal or voice edit. Inverse reconstructs only the sparse original mesh/pair entries at their pinned positions and removes the known override; exact whole-output hashes protect both directions.

## Actual evidence and limits

The two included unmodified game frames from305 show a modest reduction of fine stems over the low porch floor compared with the earlier203 view. Cabin wood, bench, lantern, readable sheriff sign and surrounding woodland remain rendered. Larger outside shrubs remain. Weather/fog differences are not attributed to this patch, and a specific opaque twig pixel is not proved from source alpha geometry alone.

Only the existing fixed HelpHome entry was used; no movement, menus, quest choices or interaction were tested. Two discrete frames do not certify continuous stability, performance, all-view culling, collision, Havok, physical walking, journal display, voice quality or the complete opening. Natural process exit, VM frozen/log closed, no force/no save and restoration of299 were verified separately.

Root subsequently installed the tested addon in development retention306, a historical installation instance with manifest E0B587DBB39E9650DFF1D6498AAAAF00CE04AE6BBB4EBF59CAA88D96F1743FE7. Only the addon changed among75 files; the other74, six profile files and555 protected regular files remained unchanged, with QA/startup off and the game closed. This records the303 visual component and306 installation, not a claim that306 will remain the latest product. Any later308 notice PEX is a separate source change and does not borrow305 whole-build acceptance. Source, local visual acceptance, installation and release readiness remain distinct. See evidence.json for exact component/image/receipt pins and unpassed limits.
