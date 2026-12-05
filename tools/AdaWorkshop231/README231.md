# Ada's workshop bay 231: private derivation from owned source

The source packet contains a finite Python standard-library producer, numeric owned-change metadata and these instructions. The accompanying native237.json and unaltered game screenshot document one separately reviewed staged workbench-use test. It distributes no plugin, master record, mesh, material, terrain, SDK, audio, log or private path. Generate the addon locally from the declared licensed/private inputs; keep generated plugins private. Nothing here installs a component or changes a game, load order, profile, save, master, script or voice file.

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

Exactly four existing records change: HEDR, CELL XCRI and the two owned supply DATA fields. Three overrides are added: bench DATA, dresser DATA and rubble flag. Header count149 -> 152, next8A0 unchanged. All other old records/paths and group metadata remain literal apart from mechanical sizes. No new asset, owned ID, terrain, navmesh, actor, quest, face, outfit, recording or camera change. Preserve independently accepted gameplay master/PEX successors when separately installing any reviewed component.

## Evidence and limits

This exact portable producer reproduced the complete target byte-for-byte from the declared local inputs and inverted it to the whole exact parent. Wrong input, occupied output, wrong world, missing native references and wrong inverse original were refused. Semantic counterfactuals also refused a partial group release and removal of the dresser from the protected XPRI list.

Independent source review accepted the finite record/group authority and inverse; a separate source check established one clear staged player-entry point. Actual native trial237 then passed ordinary original-weapon pickup and genuine stock weapons-workbench UI, independently accepted by Iris. [The compact evidence record](native237.json) pins the candidate, closed log, independent review and exact image. It contains no raw log or runtime helper.

![Actual trial237 weapons workbench: Snubnosed .44 Pistol in real inventory](meridian-workshop-weapons-menu-237-20261205.jpg)

The original900 revolver was picked up normally: weapon count0 to1, actual reach133.041214 below160. The helper neither granted nor equipped an item; the product's normal authored six-round pickup reward was unchanged. After scripted staging, natural main40/34 and Missed4 with all four original Cutters living, disabled and noncombat were observed. The subsequent static-anchor stage landed within4 units of the source-proven bench-entry point. One ordinary originalB15 activation returned true and its workbench-use event was observed. The settled screenshot shows the stock Snubnosed .44 Pistol and modification list in real inventory; the rendered UI, rather than a menu-mode diagnostic, establishes this limited pass.

No crafting, scrapping, modification, renaming or save was performed. One Tab attempt did not visibly exit; menu-exit controls are not passed. Root closed normally without saving and restored retained226 exactly: all72 product files, six profile files and555 protected regular files unchanged, QA/startup off and own batch removed. Subsequently, Root retained this addon alone in installation236. The actual retained manifest is `9920A696E276151AF741E617EE39B3C246DD8BC7D66352FC95DAD045F023918A`; the result SHA256 is `A9CEE35CF2B86D5527B8249B62C00BEA651124178326966BD67163C7957B0416`. All other71 product files, six profile files and555 protected regular files remained unchanged, with no protected additions; QA/startup were off and game/managers closed. The trial cleanup described above remains the earlier exact226 restoration, not a claim that retention had already occurred during that trial.

This was scripted staging, not physical walking. It does not certify arbitrary animation entry, Havok/contact, collision, navmesh, performance, general compatibility, the full opening/prologue or audio. Complete-group fallback can change local draw/culling/collision behaviour. No terrain, navmesh or visibility-data rebuild is claimed. Historical232/234 refusals remain historical; this result does not establish a universal cause for the earlier origin-only landing.

Only the selected unaltered game JPEG and compact numeric/hash evidence accompany the source. No runtime helper, SDK body, plugin, audio, native asset or raw log is distributed, and publication performs no gameplay action. Source reproduction and exact rollback remain unchanged; publication and any retention require their separate reviews.
