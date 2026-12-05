# Actual private opening binding handoff050

This supplies the observed owned-record bindings missing from the cloud reconstruction. It does not fix an installed voice defect or create a deployable build. The private product was read only; no source, plugin, audio, save or setting was changed.

## Authoritative data

`private-opening-050/bindings.json` preserves every property of all three script attachments,34 selected owned descriptors, and raw-record/winning-plugin provenance. Its owned index is limited to the146 records referenced by the data; the full local export had2895 index rows. No attachment, descriptor or property was filtered. `provenance.json` pins both hashes and the three exact source plugins.

The two Act1Walk entries are different quests. Legacy `000847:TheLastMeridian.esp` / `TLM_A1` has106 properties. The playable private attachment is `0008FD:TLMWorldSlice.esp` / `TLM_WS_A1`, with128 properties in the winning addon. `000B58:TLMWorldSlice.esp` / `TLM_OpeningPrologue` has33. Do not replace the playable attachment with the older one by grouping globally on script name.

The playable attachment binds Pritchard's native Topic to `000B9A:TLMWorldSlice.esp`, and PritchardOriginalVoice to owned voice type `000B88:TLMWorldSlice.esp`. DunmoreRecordedVoice points at `000884:TLMCommonwealthOpening141.esp`; Ada's account sound is `000886:TLMCommonwealthOpening141.esp` and its float duration is13.84. The export includes the original seven newly bound Act1 properties and two prologue additions, not guessed values.

Pritchard's owned NPC record has an explicit stock voice identifier `023324:Fallout4.esm` plus template fields. That is record metadata, not the current actor's inherited/runtime voice. The script's voice override and the observed native dispatch path must not be diagnosed from that base field or a filename alone. The INFO's parent Topic is also verified from its raw group, not inferred from similar editor IDs.

## Interface and recording metadata

`sdk-interfaces.json` records the four exact local SDK declarations, source filenames/lines and full source-file hashes for Say, GetRace, SetActive and IsActive. It includes no SDK/vendor file. A signature gives argument/return shape; it does not establish playback or engine timing.

`recording-metadata.json` records all22 exact current WAV hashes and headers. Dunmore's approved hold clip is6.0seconds; its6.25second script value is a playback budget. Ada's account is13.84seconds and Talbot's current clip5.20. Header metadata is not hearing, acting, accent or lip-sync acceptance. Do not regenerate approved voices to make a stale catalog or timeout number match.

## Corrections and scope of audit047

The prior audit's nine missing bindings concern the builders/data currently present in that cloud branch. They are present in the exported playable private attachment. Object properties absent from a binding default to None; the absent float would default to0. Script playback budgets are not necessarily exact WAV lengths. Pritchard's winning voice binding is now observed rather than unknown. The unchanged legacy106-property quest remains useful historical data and is not evidence that the playable128-property quest lacks audio.

## Next engineering step

Use typed properties, normalized FormKeys and distinct attachment identities when constructing a current-source fixture. Preserve explicit failures for unresolved stock inheritance, missing actor metadata or unmodelled functions. A future Say model may record a request; it must not claim audio was heard or fabricate IsTalking transitions. Keep historical fixtures and approved recordings unchanged. Renew stale test anchors against the actual current source, without weakening outcome assertions or silently answering menus.

This data does not reconstruct all owned builder transformations or assert a complete current-world fixture. Cloud checks remain red. Walking, ordinary pickup and voice fidelity remain native gates; no new game test was performed for this metadata handoff.

## Transport hash correction052

Git stores the data as LF text, while the first provenance file pinned the reviewed Windows CRLF exports. Schema2 now makes `files` and `subset.publishedSubsetSHA256` match the actual canonical LF Git blobs. `rawExportFiles` retains the original raw export hashes, and `fileRepresentations` enumerates the two exact approved representations. No data value or underlying data blob changes. Mixed line endings, added whitespace or content changes are not approved conversions. This repairs transport provenance; no plugin, recording, gameplay or historical test hash was repinned.
