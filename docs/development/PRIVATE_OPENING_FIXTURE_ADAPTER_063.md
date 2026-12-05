# Current opening: metadata-to-stand-in fixture adapter (task 063)

Base: `feat/private-opening-runtime-metadata-059` at `b455685224ef4fc3847f63a13a73c5859256de7b` (draft PR 57).

**What this is.** `tools/OpeningFixture/opening_fixture.py` joins the two reviewed packets —
the property bindings (`private-opening-050`, through `tools/BindingGraph`) and the stored
runtime records (`private-opening-059`) — and writes a description in the form the existing
stand-in engine reads, then opens an engine session over it. It is apart from the older
builders and uses none of their output. `tools/papyrus_sim/sim.py` is not changed and no
native is added. `tools/OpeningFixture/test_opening_fixture.py` holds its tests.

**What this is not.** Not a compile, not a game test, not a gameplay pass, and not native
audio or walking acceptance. Nothing speaks, plays or moves. The one observed race
(`native-state061.json`) is pinned and otherwise unused: it is evidence about one actor at one
moment and is not made a rule for anybody.

Run it: `python3 tools/OpeningFixture/opening_fixture.py` (prints what is made, what is not,
and the one attempt below).

## What is made, from what

| Made as | Count | From |
|---|---|---|
| engine `Quest` with stored stages, objectives, flags | 5 | 059 `questContent` (MQ01 20 stages / 2 objectives, SQ01 17 / 2, prologue 0 / 3, the two wrappers 0 / 0) |
| engine `Message`, buttons in stored order | 69 (66 boxes) | 059, the winning record of each |
| engine `GlobalVariable` at its stored value | 11 (all 0) | 059 |
| engine `Sound` with its file name | 16 | 050 descriptors |
| engine `VoiceType` | 2 | 050 descriptors (owned; given through the engine's by-FormKey list, the one way it makes that class) |
| generic `Form` of kind Topic | 1 | 050 descriptor |
| placed `Actor` on its owned base | 11 on 7 bases | 059; starts disabled / dead as stored |
| alias definitions | 110 | 059 `aliasTables` |
| script instances with their bindings | 3 | by (quest FormKey, whole script name): 106, 128 and 33 properties |

The two `TLM:Act1Walk` attachments are two instances on two quests (`TLM_A1`, `TLM_WS_A1`),
each with its own bindings. The older one keeps its 106 and its 22 unbound properties stay at
the engine's default (`None`, `0.0`); nothing is filled in for it.

The hold-up menu `TLM_MSG_A1_DunmoreHold` is the winning record's five buttons in order:
0 call for help, 1 leave the caravan, 2 share, 3 risk combat, 4 fight.

## Aliases: a stored selector is not a fill

Before a quest starts every alias is empty. No quest has `StartGameEnabled`; entering the game
starts none.

| Quest | engine's forced rule can follow | stored empty | unresolved |
|---|---|---|---|
| `TLM_WS_A1` (35) | 7 | 0 | 28 |
| `TLM_A1` (42) | 4 | 0 | 38 |
| `TLM_MQ01` (21) | 0 | 19 | 2 |
| `TLM_SQ01` (12) | 0 | 10 | 2 |

- *Forced rule*: the selector names a placed actor that is itself in the packet. When the
  quest is started the engine's existing rule (`sim.Session.start_quest`) gives the alias that
  reference; the rule's reading of `AllowDisabled` is marked `[assumed]` in the engine. That is
  the engine's rule, not an observed fill.
- *Unresolved*: the selector names a reference whose record is not in the packets, or creates
  one. Asking such an alias what it holds stops the session, before and after the quest starts.

## Unsupported, listed and not stood in for

| Kind | Count | |
|---|---|---|
| `alias-fill` | 70 | selectors the fixture cannot follow (above) |
| `record` | 32 uses | owned records indexed by hash only: quests, placed objects, a cell, a misc item, books |
| `stock` | 11 uses | records of the game's: identifier and header kind only |
| `alias-script` | 7 | the prologue's three aliases are not defined in the packet; four other alias scripts are bound to something undescribed |
| `quest-script` | 2 | the scripts of `TLM_MQ01` and `TLM_SQ01`: their bindings are not among the three exported attachments |
| `template` | 7 | each actor base's packages, voice and traits come from templates of the game's |

By default a session is **refused** while any of these exist. Asked for explicitly
(`unresolved="explicit"`), each is bound as a thing that is not `None` and is nothing else: a
call on it, a read of it, a comparison with it or a cast of it stops the session and names it.
Two refusals are put around the engine for that purpose (a cast of such a thing; whether an
owned actor has packages); neither answers anything.

## One attempt at the prologue

Nothing is set by the attempt: no global, stage, answer, alias or actor.

1. Enter the game. Quests started by stored flags: none.
2. Call the prologue script's own entry, `TLM_OpeningPrologue.QueuePrologue()`, as the
   console's `cqf` would. What starts the prologue in the product is not in the metadata; the
   call is the attempt's own act.
3. It stops in `OldQuestsFresh()`:

   `TLM:OpeningPrologue line 104: Unresolved<owned Quest TLM_WS_Entry 00091C:TLMWorldSlice.esp>.IsRunning is not modelled by the stand-in`

   `Bindings()` passed (all bound), `Preview`, `MainQuest`, `SideQuest` and `Section` answered
   "not running" from quests that are made, and `WreckEntry` is a quest the packets index and
   do not describe. No quest was started, no message shown, no box answered.

The same line goes on to `MainQuest.GetCurrentStageID()`, which the 047 audit found the engine
does not model; this attempt did not reach it.

## Tests

`python3 tools/OpeningFixture/test_opening_fixture.py`: 28 tests after corrective 071 (19
before it), run once after the correction: 28 passed, 0 failed, 0 skipped (Linux, LF
checkout). The first 19 cover: the reviewed counts and that all 103
named aliases are defined; the packet's pins (both pinned forms; six changes refused); current
against legacy identity and the older attachment's incompleteness; lookup by quest and whole
script only; the hold-up menu's exact order and all 69 messages' stored buttons, with nobody
answering for a player; globals, stages, objectives and flags; that selectors are not fills;
refusal by default with the counts above; that each stand-in stops the session; fifteen ways
the two packets can disagree; the attempt's exact stop; and that the fixture adds no native.

Not run: the full suite, `tools/run_checks.sh`, any replay. The module is not part of the
portable checks.

## Limits

- The player stands in the engine's default test room, not at the product's start; the
  fixture does not know where the player is.
- A cell is a label (the game's identifier for it); nothing of its content is known.
- The engine keeps one record per EditorID; a name used by two records is refused.
- Stage fragments are stored empty in the reviewed packet, so a stage that is set runs the
  scripts' own handlers and nothing else. A packet that stores any is not run as if it stored
  none (corrective 071, below).

## Corrective 071: a quest with missing parts is not run

Two gaps found in review of `9954021`, both closed in the adapter only. Neither is a fault of
the installed game: the reviewed packet stores no fragment and no such condition.

**Stored fragments, conditions and flags are no longer dropped.** `describe()` now names, per
quest, each of these if the packet stores it, as an unsupported item of its own kind:

| Kind | What is stored |
|---|---|
| `stage-fragment` | a non-empty `vmadFragmentAndAliasMetadata.Fragments`, or a fragment script with a name or properties |
| `quest-condition` | non-empty `UnusedConditions` on the quest |
| `stage-condition` | conditions on a stage's log entry |
| `stage-flag` | a stage flag other than `0` |
| `objective-condition` | conditions on an objective's target |
| `objective-flag` | an objective flag other than `0` |

The fixture has no callback for a fragment and no evaluator for a condition, and none was
written. In the default mode such a packet is refused outright; in the explicit mode the quest
that carries it is blocked (next paragraph). The reviewed packet has none of the six.

**A quest whose scripts are not all there is blocked.** A quest is blocked when any of the
above is stored on it, when a script on one of its aliases could not be attached, or when its
record carries quest-level script data and no attachment for that quest was asked for. On the
reviewed packet, in the explicit mode with all three attachments:

| Quest | Why |
|---|---|
| `TLM_MQ01` | quest-level script data (VMAD `3934BC89F0B737AC`) with no attachment in the packets |
| `TLM_SQ01` | the same for its own record, and `TLM:MessageStageAlias` on aliases 4, 5, 10 and 11 not attached |
| `TLM_OpeningPrologue` | `TLM:OpeningPrologueInteract` on aliases 0, 1 and 2 not attached |

`TLM_WS_A1` and `TLM_A1` are not blocked while their attachments are asked for; asking for
only one of them blocks the other. The packets do not give the name of the quest-level script
of `TLM_MQ01` or `TLM_SQ01` (the fragment script's name is stored empty), so the refusal names
what is known, the record's script data by its hash, and no name is made up for it.

For a blocked quest these are refused with an engine error that names the quest and every
reason, before anything of the quest is changed: `start_quest`, `stop_quest`, every quest
native of the engine that is not a read (`Start`, `Stop`, `SetStage`, `SetObjectiveDisplayed`,
`SetObjectiveCompleted` and the rest, whether called from a test or from a script), and the
delivery of an event to a script on the quest or on one of its aliases. These still answer
from what is stored: `IsRunning`, `IsCompleted`, `GetStageDone`, `GetAlias`,
`IsObjectiveDisplayed`, `IsObjectiveCompleted`. The guard wraps the engine's own functions on
the session; `sim.py` is not changed, no native is added, and no source is patched.

What this costs, plainly: no event reaches the prologue's own script in the fixture until its
three alias definitions are in the packet, and the two old quests cannot be started or staged
at all. The one attempt is unchanged: `QueuePrologue()` is called as a function and still
stops at line 104 on `TLM_WS_Entry.IsRunning`.

The nine new tests: which quests are blocked and what is named; nine ways of moving a blocked
quest on, and a tenth (an event) where a script of the quest is there to hear one, each refused with running, stages, objectives and completion as they were and no
thread, message or log line made; the stored reads; that every non-read quest native is behind
the refusal; that an unblocked quest starts; that a subset blocks the quest left out; that the
reviewed packet stores none of the six; eight damaged copies of the packet (test-only, in
memory), each named, refused by default and blocking its quest; and the playable quest
starting plainly but not with a fragment.

## Next blocker, in order

1. Content of the quest `00091C:TLMWorldSlice.esp` (`TLM_WS_Entry`), and of the other owned
   quests the three attachments are bound to and the packets only index.
2. `Quest.GetCurrentStageID`: no engine rule; it needs an observed one.
3. For the prologue to go further: its three alias definitions, the seven placed objects and
   the cell it is bound to, and what starts it.
4. For dispatch and inquiry in `TLM_WS_A1`: the 28 references its aliases name that are not
   in the packet, and `Say`, `GetRace`, `SetActive`/`IsActive`, which stay unmodelled.
