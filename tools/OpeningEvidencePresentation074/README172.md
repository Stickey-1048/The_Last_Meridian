# Clear local inquiry directions 172

Candidate only, not installed or tested in Fallout. This small change gives the existing journal a named place, precise question and return destination. It changes only the two objective captions on the owned `000B6B:TLMWorldSlice.esp` quest, `TLM_FirstBrakeInquiry`.

| Objective | Before | After |
| --- | --- | --- |
| 10: original Ada target | Ask Ada Pike about the railway's brake repairs | Ask Ada Pike in Mercy Crossing when the railway last bought brake shoes |
| 20: original Pritchard target | Tell Pritchard what Ada said | Return to Pritchard's cabin in Mercy Crossing with Ada's account |

The named originals, marker targets, stages, guards, completion rules and attributed account are unchanged. No spoken caption, approved recording, voice binding, button, script or landscape is rewritten. This is an existing local task; it adds no people or later-act canon.

The recipe requires the exact approved world-plugin hash and writes only a NEW output file. `--inverse` requires the exact candidate and recovers the full parent byte for byte. Before any write, the recipe checks its whole inverse. The only other byte differences are the quest record size and ancestor group sizes required by the longer text. All unselected records remain literal.

Run with your own exact private input and a new output path:

```text
python tools/OpeningEvidencePresentation074/apply_inquiry_directions172.py --input <exact-private-world-plugin> --output <NEW-candidate-world-plugin>
```

Focused checks reproduced the separately emitted candidate exactly, recovered the full parent, rejected a wrong input without output, and refused an existing output without modifying it. `validation172.json` pins these source and payload hashes. No full suite or native claim follows. Root must independently review and verify the two visible journal directions before retaining this candidate.
