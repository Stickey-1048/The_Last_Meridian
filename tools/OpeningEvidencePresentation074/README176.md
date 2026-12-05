# Local porch-vine cleanup 176

Retained as development build 178 after the localized visual improvement was independently accepted in native test 177. The left cabin-side hanging vegetation and lower railing clutter are reduced; the large central/right hanging curtain remains. This changes the private opening addon only; the clearer journal world plugin from 172 is preserved.

The recipe removes two complete combined groups, comprising nine reference/mesh pairs, from the existing owned cell override. It adds six InitiallyDisabled reference overrides derived from the user's exact licensed Fallout4.esm. Each original must match the pinned hash, parent hierarchy and simple unscripted reference shape. Reference poses and all other fields remain literal. The truck and the remaining released group members stay enabled as ordinary fallback references.

An earlier seven-vine candidate was rejected because reference 001C93FE still belonged to a third retained combined group. This successor leaves that reference and its entire group 883756055 untouched. Its explicit guard refuses any disabled target still listed in retained combined membership. It does not release additional groups, change global visibility settings, or add/remove a global precombine flag. All other cell fields and old plugin records remain exact.

```text
python tools/OpeningEvidencePresentation074/apply_cleanup176.py --input <exact-private-addon> --master <licensed-Fallout4.esm> --output <NEW-candidate-addon>
```

Inverse mode also requires `--original <exact-private-parent-addon>`. Both directions verify the full inverse before exclusive NEW output; overwrite is refused. The public packet contains only code, owned metadata, hashes and this explanation. It contains no stock meshes, textures, raw native reference records, full plugin, save or raw audio. The development JPEG below is an actual game frame. The recipe derives the six native overrides locally from the licensed master.

Independent source review verified the exact full inverse, complete two-group release, six flag-only overrides against the master, unchanged remaining cell data/flags and preservation of the rejected reference's group. Producer checks include wrong-input/manifest/direction/existing-output refusal and the regression case that reintroduces the forbidden disabled combined reference. These source checks are separate from the narrow native visual acceptance below.

## Actual localized result

![Actual native test 177: localized porch cleanup](../../docs/development/images/meridian-porch-cleanup-177.jpg)

One fixed cabin-entry view, compared independently with the earlier view, shows a cleaner left cabin-side opening and less lower/right railing vegetation. Porch posts, roof, bench and supplies remain recognizable. The large central/right curtain is still plainly present. Wind and frame timing limit leaf-by-leaf attribution. This is not a fully clear porch, all-contact, collision, physical walking, performance, quest, voice or full-opening pass.

Root retained the exact reviewed addon in development build 178 with manifest `E52292B3CE535C1A947B9E6CB786CB49939D5A5B8A913C07F84AF7042ABB3B61`. The journal world plugin from 172 and the other 68 product files remained exact. All 555 protected regular Fallout files and the profile remained unchanged; temporary QA/startup hooks were off, game and manager closed, and no save was made. This development retention does not approve a release.
