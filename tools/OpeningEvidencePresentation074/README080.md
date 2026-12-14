# Preserve the080 flat-part correction

This adds a separate, narrowly scoped source step after079. It changes only `DATA.rotationX` on existing REFR `000903:TLMWorldSlice.esp`, from1.3858011960983276 to−0.18499518930912018 radians. This removes the extra90° that left the existing hubcap surrogate upright. Position, other rotations, base/model/material, scripts, quests, aliases, voices, body and all other references remain literal. No stock asset or binary plugin is included.

The frozen075 geometry analysis had used a parent-transformed mesh proxy that disagreed with the actual upright native appearance. This correction follows that observed appearance rather than treating the earlier support calculation as a native proof. Root's subsequent082 image showed the part flat with a reflective metal face and the body clear; independent retention review was pending when this source was prepared. This is appearance evidence for that view, without a new claim of ordinary interaction, physical walking, complete quest acceptance or audio quality. It remains an existing internal hubcap surrogate, rather than an authentic new rail-part mesh.

## Explicit input and exclusive output

Python3 standard library only, with sibling `apply_pose.py` available. Supply your own authorized private079 addon and a NEW output filename in an existing directory:

```text
python3 tools/OpeningEvidencePresentation074/apply_part080.py --input <exact-private079-addon> --output <NEW-private080-addon>
```

Input SHA256:
`E3EF2CC595A0D84357B59436A48CFF9769E1B98B7C9C2CAFB485BB751FC3FD84`

Output SHA256:
`F71C079C3149326729C72CF2DBA85D495C5E10FDBDE082F471BF5FAFF2D91759`

Both are675893 bytes. `part080.json` records exact float32 before/after poses and record/header hashes. The code independently restricts the normalized record, type and four-byte rotation-X field. Exact input and output hashes, record/group boundaries, target shape and original fields are validated before creating output. A full-byte inverse must recover the original. Unexpected or duplicate records/target subrecords and compressed/extended target/header records are refused; unselected compressed records remain opaque and literal. Existing output files/symlinks are refused, with exclusive creation as the final step. No install path, overwrite option or game call exists; safety checks do not rely on Python assertions.

`validation080.json` records exact private-fixture reproduction, full inverse, same-size wrong-input refusal without output, existing-output preservation and retained074/079 reproduction. Private fixtures and generated binaries stay in the ignored local build directory. The prior074 and079 source files and separate acceptance boundaries remain unchanged. Source checks neither install nor launch the game.
