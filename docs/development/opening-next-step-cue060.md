# Opening "what should I do next?" cue: Pritchard away at the wagon

## Owner of the behavior

- Menu / interactable: the existing optional **Directions** activators (`GuideWreck`, `GuideRoad`, `GuideMercy`), script `TLM:Act1Guide` (`scripts/Source/User/TLM/Act1Guide.psc`). It reads quest state and shows one help box. It sets no stage, gives no item, coin or evidence and resolves no encounter. No new menu, objective, alias, record or plugin change.
- Journal objectives remain owned by `TLM:MQ01Quest` / `Spec.cs` (objectives 10 and 20). Unchanged.
- State owner: `TLM:Act1Walk`. It gains one read-only accessor, `SheriffAwayFromCabin()`, returning its existing `helpReturnDue`. Nothing writes through it.

## Demonstrated defect (stand-in)

After the player's explicit **[Call for help]**, Pritchard stands at the wagon until he is spoken to and sent home (`Act1Walk.TalkPritchard` -> `ReturnHelpSheriff`). If his return does not finish ("Pritchard has not finished returning. Speak to him again when the road is clear."), `helpReturnDue` stays true. The road/Mercy directions still read "take the dispatch to Sheriff Owen Pritchard in Mercy Crossing, beyond the timber posts ... Fight means combat; Leave does not". That points the player away from the man they must speak to, and describes a hold-up that is already resolved.

## Behavior now

While `helpReturnDue`, every Directions box says Pritchard is out at the wagon on the caravan road, to speak to him there (he heads back to Mercy once the road is clear), and that the dispatch is still handed to him at his cabin. Talking to him there only sends him home (existing behavior); it is not the hand-over. When he is home the previous state-derived cues apply again. Existing cues, precedence, the manual-demo / quiet / conversation (`talking`) guard and the inquiry guards are unchanged. Optional evidence and the peaceful routes are untouched.

## Tests (`tools/papyrus_sim/test_act1.py`, class `NextStepCueFromState`)

Each asks for directions through the real alias script and asserts that stages, inventory, evidence, outcomes and globals are identical afterward.

- Pritchard away: cue names the wagon, is repeatable, no stale cabin / Fight text; dispatch stays the player's. Cue returns to the dispatch hand-over once he is home, and sending him home is not the hand-over.
- Dispatch already owned: wreck cue stops saying "look on the barrel"; no second dispatch is ever added.
- Optional evidence: collecting it leaves the cue unchanged and ungated; the evidence-free peaceful route still reaches the hand-over.
- Decline / not-now / re-entry: "Not yet." twice leaves the identical, still-true cue; the hand-over then works.
- Report already accepted: the cue stays the dispatch hand-over, never re-offers the report, and does not change the accepted outcome.
- Released dialogue ownership: no box while `talking` is held; the cue returns when released and after a real talk.

Mutation checks run locally: removing the new guide branch fails the two Pritchard-away tests; removing `!talking` from `CanReadGuide` fails the ownership test.

## Limits

Stand-in (portable) results only. Not a Papyrus compile, not native Fallout, not a listening or physical-walk pass, and the box text's native readability and fit are unchecked. The "return fails" state is produced in the stand-in by disabling the `HelpHome` anchor; its real-world trigger in the game is unobserved. No canon, dialogue meaning, quest outcome, voice asset or Pritchard voice wiring is touched.
