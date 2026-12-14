# Opening "what should I do next?" cue: Pritchard away at the wagon

## Owner of the behavior

- Menu / interactable: the existing optional **Directions** activators (`GuideWreck`, `GuideRoad`, `GuideMercy`), script `TLM:Act1Guide` (`scripts/Source/User/TLM/Act1Guide.psc`). It reads quest state and shows one help box. It sets no stage, gives no item, coin or evidence and resolves no encounter. No new menu, objective, alias, record or plugin change.
- Journal objectives remain owned by `TLM:MQ01Quest` / `Spec.cs` (objectives 10 and 20). Unchanged.
- State owner: `TLM:Act1Walk`. It gains one read-only accessor, `HelpVisitUnfinished()`, returning its existing `helpReturnDue`. Nothing writes through it.

## Demonstrated defect (stand-in)

`CallSheriffHelp` sets `helpReturnDue` **before** `HelpMove`, and can return when the approach fails; `ReturnHelpSheriff` can also fail after he arrived. In both cases the flag stays true until a later return completes. The directions only read stage state, so they kept saying "take the dispatch to Pritchard in Mercy Crossing ... Fight means combat" for an unfinished visit.

Review correction (Sam, QA654): the first version of this fix said "Pritchard is out at the wagon, not at his cabin". That is false after a failed approach (HelpApproach disabled: his pose never changed, flag true). The flag cannot tell the two cases apart, so the cue must not claim a location.

## Behavior now

While `HelpVisitUnfinished()` (the read-only accessor over `helpReturnDue`) is true, every Directions box says: your call for Pritchard's help is unfinished; speak to Pritchard again when the road is clear; the dispatch is still handed to him at his cabin. No location or arrival claim. When the visit finishes, the earlier state-derived cues apply again. Nothing else changes: precedence, the manual-demo / quiet / `talking` guards and inquiry guards, optional evidence and peaceful routes are as before. No stage, teleport, reward or encounter change.

## Tests (`tools/papyrus_sim/test_act1.py`, class `NextStepCueFromState`)

Each asks for directions through the real alias script and asserts that stages, inventory, evidence, outcomes and globals are identical afterward.

- Failed approach before arrival (HelpApproach disabled; his pose unchanged, no stage 31) and failed return after arrival (HelpHome disabled): both give the same conservative, repeatable cue with no location or arrival claim and no stale cabin / Fight text. The cue returns to the dispatch hand-over once the visit finishes, and sending him home is not the hand-over.
- Dispatch already owned: wreck cue stops saying "look on the barrel"; no second dispatch is ever added.
- Optional evidence: collecting it leaves the cue unchanged and ungated; the evidence-free peaceful route still reaches the hand-over.
- Decline / not-now / re-entry: "Not yet." twice leaves the identical, still-true cue; the hand-over then works.
- Report already accepted: the cue stays the dispatch hand-over, never re-offers the report, and does not change the accepted outcome.
- Released dialogue ownership: no box while `talking` is held; the cue returns when released and after a real talk.

Mutation checks run locally: removing the new guide branch fails the unfinished-visit tests; removing `!talking` from `CanReadGuide` fails the ownership test.

## Limits

Stand-in (portable) results only. Not a Papyrus compile, not native Fallout, not a listening or physical-walk pass, and the box text's native readability and fit are unchecked. The unfinished states are produced in the stand-in by disabling the `HelpApproach` or `HelpHome` anchor; their real-world triggers are unobserved. No canon, dialogue meaning, quest outcome, voice asset or Pritchard voice wiring is touched.
