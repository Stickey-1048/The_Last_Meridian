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

`python3 tools/OpeningFixture/test_opening_fixture.py`: 19 tests, run once: 19 passed,
0 failed, 0 skipped (Linux, LF checkout). They cover: the reviewed counts and that all 103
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
- Stage fragments are stored empty, so a stage that is set runs the scripts' own handlers and
  nothing else.

## Next blocker, in order

1. Content of the quest `00091C:TLMWorldSlice.esp` (`TLM_WS_Entry`), and of the other owned
   quests the three attachments are bound to and the packets only index.
2. `Quest.GetCurrentStageID`: no engine rule; it needs an observed one.
3. For the prologue to go further: its three alias definitions, the seven placed objects and
   the cell it is bound to, and what starts it.
4. For dispatch and inquiry in `TLM_WS_A1`: the 28 references its aliases name that are not
   in the packet, and `Say`, `GetRace`, `SetActive`/`IsActive`, which stay unmodelled.
