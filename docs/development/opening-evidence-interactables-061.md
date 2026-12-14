# Notice board and stove: say why nothing opens yet

## Evidence of the gap
`TLM:MessageStageAlias` returned silently when `RequireStageDone` was not yet met. On the SQ01 **Notice board** (needs stage 20, the physical comparison) and **Stove** (needs stage 10, the ledger found) the player pressed the prompt and nothing at all happened, so they read as dead objects. Only the already-settled state had feedback (`ResolvedText`).

## Change
- `MessageStageAlias.psc`: new optional `string[] NotYetText`; shown with `Debug.MessageBox` while the require-stage is unmet. Text only: no stage, item, reward or outcome. Unset means the old silence.
- `Spec.cs`: NoticeBoard and Stove aliases set it. Board: nothing to post yet; first compare the ledger with the damaged brake shoes or draw-bar at the wreck; optional, never holds up the dispatch. Stove: a stove for burning papers; no ledger carried; finding one is optional and never holds up the dispatch.
- `last-build.report.txt` regenerated (exactly two added property lines).

No stage, objective, outcome, dialogue, voice asset, guide script or Pritchard wiring changed. Existing objective texts and choices are untouched. This branch does not touch `Act1Guide.psc`, `Act1Walk.psc` or `test_guide.py`.

## Tests (`test_act1.OptionalEvidenceInteractablesSayWhy`)
Board and stove each give one distinct, repeatable cue and change nothing; the peaceful dispatch route still completes after asking; with the ledger found the stove opens its real choice (a "Keep it" burns nothing) and the board still only cues until the comparison. Removing the new branch fails two of the three.

## Limits
Stand-in only: not a Papyrus compile, not native Fallout, no text-fit, listening or walking pass.
