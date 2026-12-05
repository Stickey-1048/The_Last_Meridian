# Ada's workshop bay 231: private derivation from owned source

This three-file source packet contains a finite Python standard-library producer, numeric owned-change metadata and these instructions. It distributes no plugin, master record, mesh, material, terrain, SDK, audio, log or private path. Generate the addon locally from the declared licensed/private inputs; keep generated plugins private. Nothing here installs a component or changes a game, load order, profile, save, master, script or voice file.

## Exact inputs and reproduction

Use Python 3.10 or later and these matching local inputs:

- Parent `TLMCommonwealthOpening141.esp`: `182D92D1A3B047235C8A0CC804F2EE49071C213E81C37AC692C230BA7F8EA94A`.
- Existing owned `TLMWorldSlice.esp`: `A4F0321BC451ABEA4A2EFD710A2522360344AD893A449B3B80BF7A01B594B3CD`.
- Licensed `Fallout4.esm`. Two native placed records are read locally and checked against exact record hashes and group ancestry; the world supplies the existing owned bench record. No asset extraction is needed.

Target addon: `76651536485A22F414918E223B31A0A3906862E956BAB1BE811C9387B97B4F3B`.

PowerShell example, replacing sample paths:

```powershell
python .\apply_workshop231.py --input 'X:\Private\parent\TLMCommonwealthOpening141.esp' --world 'X:\Private\TLMWorldSlice.esp' --master 'X:\LicensedFallout4\Data\Fallout4.esm' --output 'X:\Private\workshop231-new.esp'
python .\apply_workshop231.py --inverse --input 'X:\Private\workshop231-new.esp' --original 'X:\Private\parent\TLMCommonwealthOpening141.esp' --output 'X:\Private\restored-parent-new.esp'
```

Outputs must be new files in an existing directory, outside this source packet. Forward mode also refuses output inside the supplied master's Data directory. Inverse requires the original parent to recover the exact compressed CELL/header bytes without distributing them. Neither mode overwrites an input or an existing output. Every record result and complete addon hash is checked, and the full reverse transformation is verified before exclusive output creation. Different native/owned versions are refused; this is not a general merge or installed-load-order resolver.

The producer reuses the existing porch176 record/subrecord parser, complete-group traversal and local native-reference derivation pattern. No geometry planner or new tool framework is involved. The metadata contains only owned field changes, numeric native identifiers/provenance hashes and positions. The two native reference overrides are derived from the user's master locally.

## The finite scene change

The existing owned weapons-bench B15 moves from the prototype world into existing Commonwealth cell DDE6/RangerCabinExt. Its identity, native FURN0017E787 base, script, marker, scale and all non-DATA fields remain intact. The owned supply crate815 and its water817 move together beside it.

One complete render-combine group1735849388 is released: all11 reference/mesh pairs and the one mesh ID are removed, with every other group/pair/order preserved. Only intrusive rubble9405 is disabled. The other10 references remain enabled and record-literal, including rubble9404. The five XPRI entries and existing NoPreVis0x40080 flags remain literal. XPRI and the combined-render XCRI are different fields; the producer explicitly protects both conditions. See the [primary xEdit FO4 definitions](https://raw.githubusercontent.com/TES5Edit/TES5Edit/dev-4.1.5/Core/wbDefinitionsFO4.pas#L8640).

The empty ordinary native dresser482AD moves a short distance within the same cell to clear the workstation's player space. Its base, contents, identity and PreVis membership are preserved. It is unscripted/unowned/unlocked, and no direct reference was found in the inspected native quest fields; dynamic external script use is not exhaustively provable. The quest-associated suitcase482B0 is untouched.

Exactly four existing records change: HEDR, CELL XCRI and the two owned supply DATA fields. Three overrides are added: bench DATA, dresser DATA and rubble flag. Header count149â†’152, next8A0 unchanged. All other old records/paths and group metadata remain literal apart from mechanical sizes. No new asset, owned ID, terrain, navmesh, actor, quest, face, outfit, recording or camera change. Preserve independently accepted gameplay master/PEX successors when separately installing any reviewed component.

## Evidence and limits

This exact portable producer reproduced the complete target byte-for-byte from the declared local inputs and inverted it to the whole exact parent. Wrong input, occupied output, wrong world, missing native references and wrong inverse original were refused. Semantic counterfactuals also refused a partial group release and removal of the dresser from the protected XPRI list.

Independent source review accepted the finite record/group authority and inverse; a separate source check established one clear staged player-entry offset. This packet conveys no native test or retention acceptance. Native loading, correct base/cell/3D, actual workbench activation/crafting UI, Havok/animation entry and visible furnishing still require separately reviewed runtime evidence. A staged activation would not prove physical walking, complete quests, performance or general compatibility. Complete-group fallback can change local draw/culling/collision behaviour. No rebuild of terrain, navmesh or visibility data is claimed.

No runtime screenshot, helper or log is bundled, and no automatic test or gameplay action is performed. Source reproduction and exact rollback are the scope of this packet; publication itself requires separate review.
