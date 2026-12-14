# Ada private voice fallback 195

The original Ada voice binding is optional. If it is unfilled, the opening previously left her default voice identity unchanged. This source resolves the current authored private VoiceType894 from TLMCommonwealthOpening141.esp only in that missing case, then checks the original actor/alias and living state again before assigning and reading it back. A populated binding retains the exact earlier path. Absent or wrong-type lookup means no new override; no stock voice substitution or automatic dialogue is added.

Voice setup intentionally runs before SwitchOn enables the actors. The missing case follows the same pre-enable eligibility as the populated path. It does not enable Ada or weaken any interaction/playback disabled/combat/death/epoch guards. This source adds no voice asset, changes no recorded words, quest target, stage/outcome, timer, movement or player choice. The addon still owns the stable894 type; a future version that reuses that ID for a different type must revise the contract explicitly.

## Reproduction and focused checks

The repository Act1Walk.psc is exact reviewed 195 after CRLF-to-LF conversion. Compile/package it through the project's normal authorized local SDK process; this folder does not contain a compiler, SDK implementation, PEX, plugin or complete mod. The native catalog gains only the exact official GetFormFromFile signature, not simulator behavior. The local selected source compiled: 1 succeeded, 0 failed.

Run only the focused synthetic helper tests with:

```text
python -m unittest discover -s tools/OpeningRecovery195 -p test_resolution195.py -v
```

Tests extract the actual helper from the current source. Typed lookup return is explicitly stubbed; existing interpreter cast/control flow is exercised. Nine tests cover a missing valid binding, missing/wrong-type lookup, already-bound path, wrong original/alias, dead original, living initiallydisabled original without enabling, alias changed during lookup and binding filled during lookup. These are not native readback or a full-suite pass. No full check/baseline result is repinned by this publication.

## Actual bounded native evidence

The earlier populated-binding control 189 kept the normal private voice readback. Controlled fault fixture 190 removed only the optional property while retaining the voice record. Initial 185 was too strict for pre-enable setup; trial 191 produced no fallback/readback receipt. Revision 195 corrected only that introduced lifecycle mismatch. In actual 197 fresh setup, the original Pike activation receipt was followed by fallback actual/resolved privateAda09000894 matchTrue, then setup completed with zero missing actors/aliases. This proves the missing-case assignment/readback in that controlled setup, not why 183 naturally initializedNone or general reliability.

Root retained 195 as development 200, manifest055C28AF58D23A35B6E10E334CBD7EFCE23B7C3268706E52F1CBF0B6DB80BE0D; other 68 product files were unchanged. Actual 197 was closed without save and the fault fixture removed before retention. No fault plugin, raw native log, private path or licensed asset is distributed here. validation.json stores hashes and selected owned trace evidence.

This is no new audio/acting, physical walk, full prologue, report completion or Dunmore busy-recovery pass. Reviewed retry feedback 186 / union 196 are separate candidates and are intentionally absent from this source. Preserve them by checked source composition if selected later; never overwrite a successor with a sibling PEX.
