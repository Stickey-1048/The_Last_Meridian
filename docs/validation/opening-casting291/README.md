# Worn mechanical clue 291

This source recipe replaces the internal chrome hubcap surrogate with the locally installed native `Props/AutoParts/AutoPart03.nif`: an open corroded mechanical casting. It remains an automotive surrogate, not authenticated railway brake geometry. No licensed mesh, material, texture, plugin, audio, SDK or compiled script is distributed.

## Reproduce the exact addon

Requires Python3 standard library and the already-published repository helper `tools/OpeningDispatch277/plugin_bytes.py` (SHA85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C). Pass its path explicitly. No personal-workspace helper, NumPy, archive reader, game-asset export or new dependency is needed.

Local project inputs must be exact281 addon825D7F9E05568C10C2DD7B1FC77B1E19BF2011C9098A856438994EFED01C2FE5 and project-owned mainC715B7C1BD70562A31065E915708CC6B067FC90D7D803806FF4AE3AE4DA008F2. Obtain these from the matching private development build; this is not a standalone reconstruction of the75-file stack.

```powershell
python part291.py forward --input <281-addon.esp> --main <project-main.esp> --parser <repo>/tools/OpeningDispatch277/plugin_bytes.py --output <new-output.esp>
python part291.py inverse --input <new-output.esp> --parser <repo>/tools/OpeningDispatch277/plugin_bytes.py --output <restored-parent.esp>
```

Forward output must hashA60A66C6833F33256C0A446CC3A6B91DA29404D5B9C99A336877B79F13549A31; inverse returns exact825D input. Wrong inputs, an occupied835 override, altered parser or occupied output are refused with explicit guards, including under optimized Python. Forward verifies the full inverse before writing. The recipe writes only an explicitly selected new output file and does not install, launch, alter profiles, or update a build manifest.

## Scope and dependencies

The sole base override is project-owned ACTI01000835: native MODL plus enclosing OBND[-7,-14,0,7,7,5]. Other fields/callbacks remain literal; header count 177 to 178, next8B1 unchanged. All old addon records/paths are preserved. Both original835 placements receive it: current02000903 and prototype0100087C. Current903 pose/scale, neighboring clues, Gantt, dispatch and all scripts/audio remain unchanged.

Runtime requires legally installed Fallout4 native mesh `Meshes/Props/AutoParts/AutoPart03.nif` (SHA1B995DCD2E5FDAB5AB5AFA99D7748C4D3D23D954140C8A439ED574D824652BBC), `Materials/Props/Autoparts/AutoParts01.BGSM` (SHAF1855EBE409F2DCF63CF2ECCAFCA285342979DB1BE4B3F149E7CBACA03D48742), and its native texture/cubemap dependencies. They stay local. No global asset override or derivative asset is supplied.

## Evidence and limits

The two included actual fresh-wreck frames show the corroded casting on the evidence board, smaller but distinct from the papers/draw-bar. Narrow visual acceptance only. These are two discrete captured states, with no measured capture interval or continuous physics proof. No prototype rendering, interaction/callback, Havok, walking, audio or complete-opening approval follows. Source fit uses the existing tilted support and actual model bounds; source geometry is not engine collision certification.

The private trial291 closed and restored281 before retention. Root subsequently retained the addon as development292 after independent native-art and installer review. Only the addon changed among75 files. This narrow visual retention does not establish owner-demo readiness. See `evidence.json` for exact input/output and image pins. Earlier scalar-only finishes289/290 were held and are not part of this recipe.
