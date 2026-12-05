#102 — bounded modeled quest-state read

Base: exactPR58 commit `c31453c`, isolated branch `feat/quest-state-adapter-102`. No change to that existing PR worktree, product, metadata, workflow, dependencies, prompts or outcomes.

The core engine already implemented IsRunning by reading `Quest.running`; it was not missing. The current prologue blocker is a different fact: WreckEntry91C is an **Unresolved** record because the fixture's currently selected packets contain only its indexed identity/hash. It has no modeled Quest state. That refusal remains literal; a type name is not used to invent its running state.

The one new core native implementation is GetCurrentStageID, returning the maximum of the modeled quest's existing completed-stage list. Installed authoritative Quest.psc says **highest completed stage**, so setting20 then10 still reads20. Empty-list0 is an explicit stand-in convention, not a newly observed native value. Reading it does not start, stop, fill aliases, execute fragments or create state. The adapter's read-only allowlist includes that new read for already modeled quests, preserving every mutation/event refusal on quests with missing source or stored fragments.

Two meaningful checks cover fresh/running/stopped state; completed stages set out of order; retention after stop; separation between two synthetic quest objects; and safe reads on an actual script-blocked fixture quest while its start remains refused. Existing28 focused adapter checks remain, including unresolved91C, exact packet pins, missing scripts/fragments, unsupported APIs, aliases and separate legacy/current script instances. The existing “adapter adds no natives” assertion still compares adapter/core sets; only its obsolete absence assertion for this now explicitly implemented core method changes. Race/Say remain unsupported.

## Observed validation

- Full focused adapter suite: **30 tests PASS**.
- Same unforced prologue attempt still stops at `TLM:OpeningPrologue line104: Unresolved<owned Quest TLM_WS_Entry 00091C:TLMWorldSlice.esp>.IsRunning is not modelled by the stand-in`. No quests started, no boxes answered, no messages shown. There is no next later unsupported call yet, because this exact earlier blocker correctly remains.
- Additional legacy core `test_sim.py` invocation did **not pass**:29 tests ran,14 failures report the fresh worktree's missing generated `build/sim/TheLastMeridian.json` fixture. No full producer/aggregate build was performed. The focused adapter builds its own description from the frozen packets and does not require that legacy generated file. No broader regression pass is claimed.
- `validation102.json` records the SDK source hash/signatures, canonical LF source pins, exact honest attempt and check boundaries. No vendor source is republished.

The reviewed070 packet may support a later separately scoped metadata selection, but102 neither imports it nor silently promotes91C into a Quest. No full opening, dispatch, audio, native lifecycle or physical game test is claimed.
