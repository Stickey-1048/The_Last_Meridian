"""Act I, first section, on the stand-in engine: the rough cut a person can
walk through (docs/design/TLM_ACT1_first_section.md).

Two things are tested.

The unattended check, self-test scenario 12 (TLM:Act1Walk.Audit): that it
passes on the plugin as built, that it never opens a box (nobody is there to
answer one), and that it notices what it is there to notice.

And the section as a person plays it: the stand-in's person walks the player
somewhere, presses the button on somebody or something, and answers the box
that opens. Every road through the chapter is played that way and compared,
after every step, with what the logic model says the two quests should then
hold. The model is the reference: these tests do not say what should happen,
they say that the boxes and buttons do what the model's events do.

NONE OF THIS HAS BEEN SEEN IN THE GAME. The stand-in's rules for a person
pressing a button, for a box with buttons and for EnableNoWait are assumed
(sim.py says so where they are written). A pass here means the scripts, the
plugin and the logic model agree with each other.
"""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from sim import Session, SimError, run_scenario
from test_sim import NATIVES, PLUGIN, ROOT, SCRIPTS, VANILLA, need_build, summary
import dunmore_pairing

sys.path.insert(0, str(ROOT / "tools" / "logic_model"))
sys.path.insert(0, str(ROOT / "tools"))
import tlm_model as model                                         # noqa: E402
from gen_matrix_cases import ANSWER_CODE, ANSWER_LYING, VARIANT_CODE   # noqa: E402

# What scenario 12 scores on the plugin as built against the stand-in master.
# The physical-comparison expansion added the papers-alone refusal check.
CHECKS = 43
PAPERS_CHECK = "act1: papers alone do not finish the wreck comparison"
PLAY = 900                       # the scenario number that sets the section up for a person
REF = "TLM_REF_A1_"
MSG = "TLM_MSG_A1_"
PEOPLE = 13
# The Mercy briefing's two boxes these roads meet (tools/PluginBuilder/SpecMercyBriefing.cs; its own
# tests are in test_mercy_briefing.py).
BRIEF_HANDOFF = "TLM_MSG_MB_HandOff"
BRIEF_HUB = "TLM_MSG_MB_Hub"
# The stages the logic model keeps for each quest (it has no stage for a
# button that only records an answer).
MODEL_STAGES = (10, 15, 20, 30, 31, 32, 33, 34, 35, 40, 50, 60, 100)
MODEL_SQ_STAGES = (5, 10, 20, 25, 50, 100)


def need_act1_build(test):
    need_build(test)
    data = json.loads(PLUGIN.read_text())
    cells = [p for c in data.get("Cells", []) for p in c["Placed"] if (p["EditorId"] or "").startswith(REF)]
    if not cells:
        test.skipTest("the plugin description holds nothing placed for the first section: run tools/run_checks.sh first")
    return data


def changed_plugin(change):
    """A copy of the plugin description with something changed, beside copies
    of the two files that go with it."""
    data = json.loads(PLUGIN.read_text())
    change(data)
    folder = Path(tempfile.mkdtemp(prefix="tlm-act1-"))
    (folder / PLUGIN.name).write_text(json.dumps(data))
    for name in ("TheLastMeridian.vanilla.json", "TheLastMeridian.arrivals.json"):
        shutil.copy(PLUGIN.with_name(name), folder / name)
    return folder / PLUGIN.name, folder / "TheLastMeridian.vanilla.json"


def changed_scripts(file_name, old, new):
    """The scripts folder with one piece of one script changed."""
    folder = Path(tempfile.mkdtemp(prefix="tlm-act1-scripts-"))
    for f in SCRIPTS.glob("*.psc"):
        shutil.copy(f, folder / f.name)
    text = (folder / file_name).read_text()
    if text.count(old) != 1:
        raise AssertionError("%s: %r is there %d times" % (file_name, old, text.count(old)))
    (folder / file_name).write_text(text.replace(old, new))
    return folder


def failures(session):
    return [l for l in session.user_logs.get("TLM", []) if l.startswith("FAIL")]


def placed(data, name):
    return [p for c in data["Cells"] for p in c["Placed"] if p["EditorId"] == REF + name][0]


class TheAuditAsBuilt(unittest.TestCase):
    """Scenario 12 on the plugin as it is built."""

    def setUp(self):
        need_act1_build(self)

    def test_it_passes_and_scores_what_it_should(self):
        s = run_scenario(12, SCRIPTS, PLUGIN, VANILLA, NATIVES)
        got = summary(s)
        self.assertEqual((got["passed"], got["failed"], got["ends_by_itself"], got["result_line"]), (CHECKS, 0, True, True), failures(s))
        self.assertEqual(s.user_logs["TLM"].count("PASS  not: " + PAPERS_CHECK), 1)

    def test_it_opens_no_box(self):
        # A box that opened would have stopped the session with an error (and
        # in the game the run, for good). This says so in so many words.
        s = run_scenario(12, SCRIPTS, PLUGIN, VANILLA, NATIVES)
        boxes = {m["EditorId"] for m in s.plugin["Messages"] if m["Box"]}
        self.assertEqual([m for m in s.messages_shown if m in boxes], [])
        self.assertEqual(s.boxes_answered, [])

    def test_it_says_how_long_each_person_took(self):
        s = run_scenario(12, SCRIPTS, PLUGIN, VANILLA, NATIVES)
        lines = [l for l in s.user_logs["TLM"] if " was there after " in l]
        self.assertEqual(len(lines), PEOPLE)

    def test_with_every_call_taking_a_frame(self):
        s = run_scenario(12, SCRIPTS, PLUGIN, VANILLA, NATIVES, native_delay=1.0 / 60.0)
        self.assertEqual((summary(s)["passed"], summary(s)["failed"]), (CHECKS, 0), failures(s))


class WhatTheAuditCatches(unittest.TestCase):
    def setUp(self):
        need_act1_build(self)

    def run_with(self, change=None, prepare=None, scripts=SCRIPTS, until=900.0):
        plugin, vanilla = changed_plugin(change) if change else (PLUGIN, VANILLA)
        s = Session(scripts, plugin, vanilla, NATIVES)
        if prepare:
            prepare(s)
        s.set_global("TLM_G_DevScenario", 12)
        s.enter_game()
        s.run(until)
        return s

    def assert_fails_on(self, s, *words):
        failed = failures(s)
        self.assertTrue(failed, "nothing failed")
        for word in words:
            self.assertTrue(any(word in f for f in failed), "%r is in none of: %s" % (word, failed))

    def test_removing_the_papers_only_check_breaks_the_score_contract(self):
        # Removing a check must not silently redefine the expected score.
        old = '\takTest.CheckFalse("' + PAPERS_CHECK + '", TLM_SQ01.GetStageDone(20))\n'
        scripts = changed_scripts("Act1Walk.psc", old,
                                  '\takTest.Note("removed check mutant")\n')
        self.addCleanup(shutil.rmtree, scripts)
        s = self.run_with(scripts=scripts)
        got = summary(s)
        self.assertEqual((got["passed"], got["failed"], got["ends_by_itself"]),
                         (42, 0, True))
        self.assertFalse(any(PAPERS_CHECK in line for line in s.user_logs["TLM"]))
        with self.assertRaises(AssertionError):
            self.assertEqual((got["passed"], got["failed"]), (CHECKS, 0))

    def test_a_marshal_who_is_alive(self):
        def alive(data):
            placed(data, "Marshal")["StartsDead"] = False
        # Normal loaded-section setup now performs the one natural death transition.
        self.assertEqual(summary(self.run_with(alive))["failed"], 0)
        scripts = changed_scripts("Act1Walk.psc", "\t\t\tbody.Kill()\n",
                                  "\t\t\t; mutant: omitted marshal death transition\n")
        self.addCleanup(shutil.rmtree, scripts)
        s = self.run_with(alive, scripts=scripts)
        self.assert_fails_on(s, "the marshal is dead")
        # The audit detects the living marshal without issuing a second death transition.
        self.assertTrue(summary(s)["ends_by_itself"])
        self.assertEqual(summary(s)["failed"], 1, failures(s))

    def test_somebody_who_walks_off(self):
        s = self.run_with(prepare=lambda s: s.stray_override.update({REF + "Pike": True}))
        self.assert_fails_on(s, "more than 64 units from where they were placed")
        self.assertTrue(any("Ada Pike is " in l for l in s.user_logs["TLM"]))

    def test_somebody_who_never_appears(self):
        s = self.run_with(prepare=lambda s: s.never_arrives.add(REF + "Talbot"))
        self.assert_fails_on(s, "not there once everything has been switched on", "still switched off")
        self.assertTrue(any("Jonah Talbot was not there after" in l for l in s.user_logs["TLM"]))
        # It waited its seven minutes and no longer, and the watchdog did not have to end it.
        self.assertTrue(summary(s)["ends_by_itself"])
        self.assertFalse(any("did not come back" in l for l in s.user_logs["TLM"]))

    def test_a_reference_that_is_not_placed(self):
        def unplaced(data):
            ref = placed(data, "Dispatch")
            for q in data["Quests"]:
                for a in q["Aliases"]:
                    if a["Fill"] == "forced " + ref["FormKey"]:
                        a["Fill"] = None
        s = self.run_with(unplaced)
        self.assert_fails_on(s, "this quest does not hold", "do not hold what was put into them", "sets stage 20")

    def test_no_revolver_in_the_game_is_no_failure(self):
        def none(data):
            ref = placed(data, "Revolver")
            for c in data["Cells"]:
                c["Placed"] = [p for p in c["Placed"] if p is not ref]
            for q in data["Quests"]:
                for a in q["Aliases"]:
                    if a["Fill"] == "forced " + ref["FormKey"]:
                        a["Fill"] = None
        s = self.run_with(none)
        self.assertEqual(failures(s), [])
        self.assertEqual(summary(s)["passed"], CHECKS - 2)       # the stage and the rounds
        self.assertTrue(any("no revolver by any of the names" in l for l in s.user_logs["TLM"]))

    def test_a_trigger_put_into_the_wrong_alias(self):
        def swapped(data):
            a1 = [q for q in data["Quests"] if q["EditorId"] == "TLM_A1"][0]
            into = [p for p in a1["Scripts"][0]["Props"] if p["Name"] == "CastInto"][0]["Value"]
            mq = [q for q in data["Quests"] if q["EditorId"] == "TLM_MQ01"][0]
            gate = [a["Id"] for a in mq["Aliases"] if a["Name"] == "TownGate"][0]
            sight = [a["Id"] for a in mq["Aliases"] if a["Name"] == "AmbushTrigger"][0]
            for o in into:
                if o["Target"] == "TLM_MQ01" and o["Alias"] in (gate, sight):
                    o["Alias"] = gate if o["Alias"] == sight else sight
        s = self.run_with(swapped)
        self.assert_fails_on(s, "stage 40 is set before the player has entered the town gate")

    def test_a_script_that_activates_a_book_is_stopped(self):
        # Activating a book opens it to be read. The audit moves the papers
        # by script for that reason; if it ever activates one, this says so.
        scripts = changed_scripts("Act1Walk.psc", "\t\takPlayer.AddItem(paper)\n", "\t\tpaper.Activate(akPlayer)\n")
        with self.assertRaises(SimError) as raised:
            self.run_with(scripts=scripts)
        self.assertIn("a book opens to be read", str(raised.exception))

    def test_a_box_in_the_audit_is_stopped(self):
        scripts = changed_scripts("Act1Walk.psc", "Function Audit(TLM:SelfTest akTest)\n\tquiet = true\n",
                                  "Function Audit(TLM:SelfTest akTest)\n\tquiet = true\n\tShowLine(SayHaskell)\n")
        with self.assertRaises(SimError) as raised:
            self.run_with(scripts=scripts)
        self.assertIn("nobody is there to answer it", str(raised.exception))


# ------------------------------------------------------------ a person plays

class Person:
    """Somebody at the keyboard, and the logic model keeping step."""

    def __init__(self, test, coin=None, scripts=SCRIPTS):
        self.test = test
        # The current scripts read the hold-up menu in the world-slice build's
        # order, not the base plugin's: the person plays on a copy that holds
        # the paired menu, and only once every button is shown to say what
        # these scripts do with it (dunmore_pairing.py; refused otherwise).
        plugin, _, self.hold = dunmore_pairing.paired_plugin(PLUGIN, scripts)
        s = Session(scripts, plugin, VANILLA, NATIVES)
        # Whatever is about to answer the hold-up box is checked as the box
        # opens, also an answer put straight into s.answers.
        dunmore_pairing.guard(s, self.hold)
        s.enable_seconds = {}            # nobody waits for the people in these tests
        s.random_int = coin
        s.set_global("TLM_G_DevScenario", PLAY)
        s.enter_game()
        s.run(10.0)
        self.s = s
        self.state = model.run(["start"])
        self.caps = [f for f in s.by_formkey.values() if getattr(f, "editor_id", "") == "Caps001"][0]
        self.same("the section set up")

    # ---- what the person does
    def pause(self, seconds=2.0):
        self.s.run(self.s.now + seconds)
        if self.s.ended == "quit":
            raise AssertionError("the game was closed")

    def then(self, *events):
        for e in events:
            self.state = model.apply(self.state, e)

    def go(self, where, *events):
        self.s.walk_to(REF + where)
        self.pause()
        self.then(*events)
        self.same("walked to " + where)

    def press(self, what, answers=None, events=(), boxes=None):
        """Walks up to something, presses the button on it, and answers the
        boxes that open: answers are for the first section's own lines
        (without their prefix), boxes for any other message by its full id."""
        waiting = {MSG + m: list(b) for m, b in (answers or {}).items()}
        waiting.update({m: list(b) for m, b in (boxes or {}).items()})
        if MSG + "DunmoreHold" in waiting:
            # By road ("leave", "risk", ...), never by a bare number, whether
            # the menu is named short or in full: the number is the proven
            # pairing's to give. A number on purpose is dunmore_pairing.RawButton.
            waiting[MSG + "DunmoreHold"] = [dunmore_pairing.button_for(self.hold, a) for a in waiting[MSG + "DunmoreHold"]]
        self.s.answers = waiting
        before = len(self.s.boxes_answered)
        self.s.walk_to(REF + what)
        self.s.press_activate(REF + what)
        self.pause()
        unanswered = {m: b for m, b in waiting.items() if b}
        self.test.assertEqual(unanswered, {}, "boxes the person expected and never saw, at " + what)
        self.then(*events)
        self.same("pressed " + what)
        return [m.replace(MSG, "") for m, _ in self.s.boxes_answered[before:]]

    def kill(self, who, *events, unprotect=False, by_player=True):
        actor = self.s.placed[REF + who]
        if unprotect:
            actor.protected_override = False
        self.s.n_actor_kill(actor, None, self.s.player if by_player else None)
        self.pause()
        self.test.assertTrue(actor.dead, who + " did not die")
        self.then(*events)
        self.same("killed " + who)

    def wait(self, seconds, *events):
        self.pause(seconds)
        self.then(*events)
        self.same("waited %d seconds" % seconds)

    # ---- what the game then holds
    def g(self, name):
        return self.s.get_global(name)

    def has(self, form_or_id):
        form = self.s.forms.get(form_or_id, form_or_id) if isinstance(form_or_id, str) else form_or_id
        return self.s.player.inventory.get(form, 0)

    def shown(self):
        return [m.replace(MSG, "") for m in self.s.messages_shown if m.startswith(MSG)]

    def same(self, where):
        """The two quests as the stand-in holds them, against the model."""
        s, m, t = self.s, self.state, self.test
        mq, sq = s.quests["TLM_MQ01"], s.quests["TLM_SQ01"]
        got = {
            "stages": [x for x in MODEL_STAGES if x in mq.done],
            "outcome": self.g("TLM_G_CaravanOutcome"), "method": self.g("TLM_G_CaravanMethod"),
            "alive at Mercy": self.g("TLM_G_CaravanAliveAtMercy"), "regard": self.g("TLM_G_Rep_MercyCrossing"),
            "done": self.g("TLM_G_MQ01_Done"), "variant": self.g("TLM_G_MQ01_DebriefVariant"),
            "answer": self.g("TLM_G_MQ01_DebriefAnswer"),
            "truth": self.g("TLM_Truth"), "competence": self.g("TLM_Competence"),
            "accountability": self.g("TLM_Accountability"), "mutual trust": self.g("TLM_MutualTrust"),
            "side stages": [x for x in MODEL_SQ_STAGES if x in sq.done],
            "evidence": [e for e, st in (("e1", 11), ("e2", 12), ("e3", 13), ("e4", 14)) if st in sq.done],
            "side outcome": self.g("TLM_G_SQ01_Outcome"), "yard alerted": self.g("TLM_G_SQ01_YardAlerted"),
            "Vane has it": self.g("TLM_G_SQ01_VaneHasLedger"), "Haskell blamed": self.g("TLM_G_SQ01_HaskellScapegoated"),
            "in a fight": s.player_in_combat(),
            "Nell alive": not s.placed[REF + "Nell"].dead, "Abel alive": not s.placed[REF + "Abel"].dead,
            "dispatch in hand": self.has("TLM_MISC_Dispatch") > 0,
        }
        answer = ANSWER_CODE[m.debrief_answer]
        if m.debrief_answer == "deny" and m.debrief_variant == model.V_WITNESS:
            answer = ANSWER_LYING
        want = {
            "stages": [x for x in MODEL_STAGES if m.done(x)],
            "outcome": m.outcome, "method": m.method, "alive at Mercy": m.alive_at_mercy, "regard": m.rep,
            "done": m.mq01_done, "variant": VARIANT_CODE[m.debrief_variant], "answer": answer,
            "truth": m.truth, "competence": m.competence, "accountability": m.accountability, "mutual trust": m.mutual_trust,
            "side stages": [x for x in MODEL_SQ_STAGES if m.sq_done(x)],
            "evidence": [e for e in ("e1", "e2", "e3", "e4") if getattr(m, e)],
            "side outcome": m.sq_outcome, "yard alerted": m.yard_alerted, "Vane has it": m.vane_has_ledger,
            "Haskell blamed": m.haskell_scapegoated,
            "in a fight": m.in_combat, "Nell alive": m.nell_alive, "Abel alive": m.abel_alive,
            "dispatch in hand": m.has_dispatch,
        }
        differ = {k: (got[k], want[k]) for k in got if got[k] != want[k]}
        t.assertEqual(differ, {}, "the game against the model (game, model) after: " + where)
        t.assertEqual([l for l in s.papyrus_log if l.startswith("error")], [], "after: " + where)

    # ---- pieces of road
    def to_the_ambush(self):
        self.press("Dispatch", events=["take_dispatch"])
        self.go("AmbushSight", "goto_ambush")

    def to_town(self):
        self.go("TownGate", "goto_town")

    def hand_over(self, debrief, button=0, answer_event=None, more=False):
        """The dispatch to Pritchard, what he makes of the road, and the three towns.
        With the Mercy briefing bound (ACT1-RUNTIME-001) the hand-off is that quest's
        message: the same speech with a footer that says he can be asked again."""
        events = ["pritchard_handover"] + ([answer_event] if answer_event else []) + ["pritchard_handoff"]
        case = "PritchardCaseAndMore" if more else "PritchardCase"
        return self.press("Pritchard", {case: [0], debrief: [button]}, events, boxes={BRIEF_HANDOFF: [0]})


class TheSectionSetUpForAPerson(unittest.TestCase):
    def setUp(self):
        need_act1_build(self)

    def test_everything_is_there_and_cast(self):
        p = Person(self)
        s = p.s
        self.assertEqual([e for e, r in s.placed.items() if e.startswith(REF) and r.disabled], [])
        self.assertTrue(s.placed[REF + "Marshal"].dead)
        mq, sq = s.quests["TLM_MQ01"], s.quests["TLM_SQ01"]
        held = {a.name: a.ref.editor_id for q in (mq, sq) for a in q.aliases.values() if a.ref is not None and a.ref is not s.player}
        self.assertEqual(held["CutterLead"], REF + "Dunmore")
        self.assertEqual(held["SheriffPritchard"], REF + "Pritchard")
        self.assertEqual(held["AmbushTrigger"], REF + "AmbushSight")
        self.assertEqual(held["Ledger"], REF + "Ledger")
        self.assertEqual(len(held), 25)      # 26 puts; the marshal is in two aliases of one name
        self.assertEqual(s.notifications, ["The Last Meridian test build is loaded."])
        self.assertEqual(p.shown(), ["Begin"])
        self.assertNotEqual(s.ended, "quit")  # the game is still open
        self.assertEqual(len(s.player.equipped), 1)

    def test_setting_it_up_twice_does_nothing_more(self):
        p = Person(self)
        p.s.invoke("TLM_A1", "Begin", [])
        self.assertEqual(p.shown(), ["Begin"])

    def test_it_is_not_set_up_in_any_other_scenario(self):
        s = run_scenario(11, SCRIPTS, PLUGIN, VANILLA, NATIVES)
        self.assertFalse(s.quests["TLM_A1"].running)
        self.assertEqual([e for e, r in s.placed.items() if e.startswith(REF) and not r.disabled], [])

    def test_orientation_decor_is_additive_disabled_and_only_enabled_for_the_demo(self):
        # Static placement/enable wiring only. The stand-in does not simulate
        # collision, sightlines or whether a human recognizes the three areas.
        names = ["DecorWreckOuter", "DecorWreckRear", "DecorRoadLeft", "DecorRoadRight",
                 "DecorMercyLeft", "DecorMercyRight", "DecorMercyCounter"]
        s = Session(SCRIPTS, PLUGIN, VANILLA, NATIVES)
        for name in names:
            self.assertIn(REF + name, s.placed)
            self.assertTrue(s.placed[REF + name].disabled)
        s.set_global("TLM_G_DevScenario", PLAY)
        s.enter_game()
        s.run(60.0)
        for name in names:
            self.assertFalse(s.placed[REF + name].disabled)
        self.assertNotIn(30, s.quests["TLM_MQ01"].done)  # decoration does not trigger the ambush
        self.assertNotIn(40, s.quests["TLM_MQ01"].done)  # or a caravan outcome

    def test_the_people_take_their_time_and_are_then_there(self):
        s = Session(SCRIPTS, PLUGIN, VANILLA, NATIVES)
        s.set_global("TLM_G_DevScenario", PLAY)
        s.enter_game()
        s.run(20.0)
        self.assertTrue(s.placed[REF + "Pritchard"].disabled)
        s.run(40.0)
        self.assertFalse(s.placed[REF + "Pritchard"].disabled)
        self.assertEqual([m for m in s.messages_shown if m == MSG + "Begin"], [MSG + "Begin"])


    def test_the_two_boxes_come_on_last(self):
        # A player who wanders into the place the ambush is seen from before
        # there is an ambush must not start its clock.
        s = Session(SCRIPTS, PLUGIN, VANILLA, NATIVES)
        s.set_global("TLM_G_DevScenario", PLAY)
        s.enter_game()
        s.run(15.0)
        self.assertFalse(s.placed[REF + "Dispatch"].disabled)
        self.assertTrue(s.placed[REF + "AmbushSight"].disabled)
        self.assertTrue(s.placed[REF + "TownGate"].disabled)
        s.walk_to(REF + "AmbushSight")
        s.run(20.0)
        self.assertNotIn(30, s.quests["TLM_MQ01"].done)
        s.player.pos = (0.0, 0.0, s.player.pos[2])
        s.run(40.0)
        self.assertFalse(s.placed[REF + "AmbushSight"].disabled)
        self.assertFalse(s.placed[REF + "TownGate"].disabled)
        self.assertNotIn(30, s.quests["TLM_MQ01"].done)


class TheOpeningCue(unittest.TestCase):
    """What a player is told to do first (issue 3, task DEMO-ONBOARD-001).

    The owner tried the section on 2026-11-14 and reported that it was
    unclear what to do. The script log of that session recorded main-quest
    stages 10, 40, 34 and side-quest stages 5, 12, 11, 10, 20, 13, 25, 14, 41,
    50, 100, and no stage 20, which picking up the dispatch sets (the
    runner's report, SHA-256 FE89CE4B...A3337F; docs/design/VERIFY_LOG.md).
    Two texts were changed for it and nothing else: the notice that comes up
    when everybody is there, and the main quest's first objective, which is
    the persistent one. These tests hold the two texts to saying what to do,
    and hold everything about them that was not to change: which objective it
    is, what it points at, what displays it and what completes it, and that
    nothing is picked up for the player.

    "Displayed" here is the objective's flag, as Quest.SetObjectiveDisplayed
    sets it: the objective is in the quest's journal entry. Whether it is on
    the HUD depends on the quest being tracked, which the scripts do not set
    and these tests do not model.

    They say nothing about whether a person now finds the dispatch. That is
    for a person to say.
    """

    def setUp(self):
        self.data = need_act1_build(self)
        self.mq = [q for q in self.data["Quests"] if q["EditorId"] == "TLM_MQ01"][0]
        self.notice = [m for m in self.data["Messages"] if m["EditorId"] == MSG + "Begin"][0]
        self.objectives = {o["Index"]: o for o in self.mq["Objectives"]}

    def plain(self, text, most):
        self.assertLessEqual(len(text), most, text)
        self.assertTrue(all(32 <= ord(c) <= 126 for c in text), text)
        for c in ('"', "%"):
            self.assertNotIn(c, text)

    def test_the_opening_notice_says_what_to_do_at_the_wreck(self):
        text = self.notice["Text"]
        self.assertFalse(self.notice["Box"], "the opening line must not be a box: nothing may stop the player there")
        self.assertEqual(self.notice["Buttons"], [])
        for words in ("look around", "wreck", "investigate", "ground", "marshal's dispatch case", "anything useful"):
            self.assertIn(words, text.lower())
        self.plain(text, 120)

    def test_the_first_objective_says_what_to_do_and_names_the_dispatch_case(self):
        text = self.objectives[10]["Text"]
        for words in ("investigate", "wreck", "search", "ground", "marshal's dispatch case"):
            self.assertIn(words, text.lower())
        self.plain(text, 100)

    def test_the_notice_and_the_objective_ask_for_the_same_thing(self):
        # The objective is what is left in the journal when the notice has gone: it must not ask for less.
        for words in ("investigate", "wreck", "ground", "marshal's dispatch case"):
            self.assertIn(words, self.notice["Text"].lower())
            self.assertIn(words, self.objectives[10]["Text"].lower())

    def test_the_objective_is_the_one_it_was(self):
        aliases = {a["Name"]: a["Id"] for a in self.mq["Aliases"]}
        self.assertEqual(sorted(self.objectives), [10, 20])
        self.assertEqual(self.objectives[10]["TargetAliases"], [aliases["Marshal"]])
        self.assertEqual(self.objectives[20]["Text"], "Take the dispatch uphill to Sheriff Owen Pritchard's cabin in Mercy Crossing.")
        self.assertEqual(self.objectives[20]["TargetAliases"], [aliases["SheriffPritchard"]])

    def test_neither_text_says_more_than_the_first_chapter_knows(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import check_story_intake as intake
        for text in (self.notice["Text"], self.objectives[10]["Text"]):
            for word in intake.NOT_IN_ACT_ONE:
                self.assertFalse(intake.names(word, text), "%r in %r" % (word, text))

    def test_the_objective_is_displayed_from_the_start_and_the_notice_comes_when_everybody_is_there(self):
        s = Session(SCRIPTS, PLUGIN, VANILLA, NATIVES)
        s.set_global("TLM_G_DevScenario", PLAY)
        s.enter_game()
        s.run(20.0)
        mq = s.quests["TLM_MQ01"]
        self.assertTrue(mq.displayed.get(10), "the first objective is not flagged as displayed while the section is being set up")
        self.assertTrue(s.placed[REF + "Pritchard"].disabled)
        self.assertNotIn(MSG + "Begin", s.messages_shown)
        s.run(60.0)
        self.assertFalse(s.placed[REF + "Pritchard"].disabled)
        self.assertEqual([m for m in s.messages_shown if m == MSG + "Begin"], [MSG + "Begin"])
        self.assertEqual(s.boxes_answered, [], "the opening opened a box")

    def test_nothing_is_picked_up_or_decided_for_the_player(self):
        p = Person(self)
        mq = p.s.quests["TLM_MQ01"]
        p.wait(60)
        self.assertEqual(mq.done, [10])
        self.assertEqual(p.has("TLM_MISC_Dispatch"), 0)
        self.assertFalse(p.s.placed[REF + "Dispatch"].disabled, "the dispatch is not lying at the wreck")
        self.assertTrue(mq.displayed.get(10))
        self.assertFalse(mq.completed_objectives.get(10, False))
        self.assertFalse(mq.displayed.get(20, False))
        self.assertEqual(p.g("TLM_G_CaravanOutcome"), 0)
        self.assertEqual(p.shown(), ["Begin"])

    def test_taking_the_dispatch_moves_the_objective_on_as_it_did(self):
        p = Person(self)
        mq = p.s.quests["TLM_MQ01"]
        p.press("Dispatch", events=["take_dispatch"])
        self.assertEqual(mq.done, [10, 20])
        self.assertEqual(p.has("TLM_MISC_Dispatch"), 1)
        self.assertTrue(mq.completed_objectives.get(10))
        self.assertTrue(mq.displayed.get(20))
        self.assertFalse(mq.completed_objectives.get(20, False))
        p.to_town()
        p.hand_over("DebriefMissed")
        self.assertTrue(mq.completed_objectives.get(20))
        self.assertTrue(mq.completed)

    def test_the_stages_of_the_owners_session(self):
        # The stages the game's script log recorded in the owner's session of 2026-11-14, in their order. The
        # actions below are an inference: the ones that, by the design, set those stages. Nobody watched the
        # session, so this does not say the owner did them. It says that these actions give exactly those stages
        # in the scripts, that no stage 20 comes of them, and that the first objective is then still flagged as
        # displayed, which is why it has to say what to do.
        p = Person(self)
        mq, sq = p.s.quests["TLM_MQ01"], p.s.quests["TLM_SQ01"]
        p.press("DrawBar", boxes={"TLM_MSG_E2": [0]}, events=["examine_e2"])
        p.press("BrakeShoes", boxes={"TLM_MSG_E1": [0]}, events=["examine_e1"])
        p.press("Ledger", events=["take_ledger"])
        p.press("Journal", events=["take_journal"])
        p.to_town()
        p.press("Pike", {"PikeBook": [0]}, ["pike_parts_book"])
        p.press("Pritchard", {"PritchardNoCaseAndMore": [3], "PritchardReported": [0]}, ["sq_report"])
        self.assertEqual(mq.done, [10, 40, 34], "the main quest's stages, in the order the owner's session recorded")
        self.assertEqual(sq.done, [5, 12, 11, 10, 20, 13, 25, 14, 41, 50, 100], "the side quest's stages, in the order the owner's session recorded")
        self.assertTrue(sq.completed)
        self.assertFalse(mq.completed)
        self.assertEqual(p.has("TLM_MISC_Dispatch"), 0)
        self.assertNotIn(15, mq.done)
        self.assertTrue(mq.displayed.get(10))
        self.assertFalse(mq.completed_objectives.get(10, False))
        self.assertFalse(mq.displayed.get(20, False))
        # and it can still be put right from there: back to the wreck, the dispatch, the sheriff
        p.go("Marshal", "goto_wreck")
        p.press("Dispatch", events=["take_dispatch"])
        self.assertTrue(mq.completed_objectives.get(10))
        p.to_town()
        p.hand_over("DebriefMissed")
        self.assertTrue(mq.completed)
        self.assertEqual(mq.done[:4], [10, 40, 34, 20])


class EveryRoadThroughTheChapter(unittest.TestCase):
    """Each test is one road. After every step the two quests are compared
    with the logic model (Person.same)."""

    def setUp(self):
        need_act1_build(self)

    # ---- the wagon saved
    def test_talked_down(self):
        p = Person(self, coin=1)
        p.press("Revolver", events=["take_revolver"])
        self.assertEqual(p.has([f for f in p.s.by_formkey.values() if getattr(f, "kind", "") == "Ammunition"][0]), 6)
        p.to_the_ambush()
        said = p.press("Dunmore", {"DunmoreHold": ["risk"], "DunmoreBreaks": [0]}, ["dunmore_speech_success"])
        self.assertEqual(said, ["DunmoreHold", "DunmoreBreaks"])
        self.assertEqual(p.g("TLM_G_CaravanOutcome"), 1)
        # Her thanks: who hit them, then the caps, once.
        p.press("Nell", {"NellSaved": [2], "NellWho": [0], "NellOffer": [0]}, ["nell_reward"])
        self.assertEqual(p.has(p.caps), 30)
        p.press("Nell", {"NellSavedAfter": [0]})
        self.assertEqual(p.has(p.caps), 30)
        p.press("Abel", {"AbelSaved": [0]})
        p.press("Dunmore", {"DunmoreAfter": [0]})
        p.to_town()
        p.press("Talbot", {"TalbotGate": [0]})
        p.hand_over("DebriefSaved")
        self.assertEqual((p.g("TLM_G_Rep_MercyCrossing"), p.g("TLM_G_MQ01_Done")), (2, 1))
        p.press("Talbot", {"TalbotAfter": [0]})
        # After the chapter he offers the Mercy briefing instead of his last line. "Not now."
        p.press("Pritchard", boxes={BRIEF_HUB: [3]})
        p.press("Keene", {"KeeneHello": [0]})

    def test_her_thanks_can_be_turned_down_once(self):
        p = Person(self, coin=1)
        p.to_the_ambush()
        p.press("Dunmore", {"DunmoreHold": ["risk"], "DunmoreBreaks": [0]}, ["dunmore_speech_success"])
        p.press("Nell", {"NellSaved": [1]}, ["nell_reward"])
        self.assertEqual(p.has(p.caps), 0)
        p.press("Nell", {"NellSavedAfter": [0]})

    def test_the_speech_fails_and_it_is_a_fight(self):
        p = Person(self, coin=0)
        p.to_the_ambush()
        p.press("Dunmore", {"DunmoreHold": ["risk"], "DunmoreTurns": [0]}, ["dunmore_speech_fail"])
        self.assertTrue(p.s.player_in_combat())
        # He does not talk while he fights.
        p.press("Dunmore")
        p.kill("Dunmore", "player_kills_lead")
        self.assertEqual(p.g("TLM_G_CaravanOutcome"), 1)
        p.to_town()
        p.hand_over("DebriefSaved")

    def test_let_them_go_is_a_fight(self):
        p = Person(self)
        p.to_the_ambush()
        p.press("Dunmore", {"DunmoreHold": ["fight"], "DunmoreTurns": [0]}, ["attack_cutter"])
        self.assertIn(37, p.s.quests["TLM_MQ01"].done)
        self.assertTrue(p.s.player_in_combat())
        p.kill("Dunmore", "player_kills_lead")
        p.to_town()
        p.hand_over("DebriefSaved")

    def test_shooting_first(self):
        p = Person(self)
        p.to_the_ambush()
        p.press("Cutter1", {"CutterLive": [0]})
        p.press("Nell", {"NellLive": [0]})
        p.press("Abel", {"AbelLive": [0]})
        p.kill("Dunmore", "player_kills_lead")
        p.to_town()
        p.hand_over("DebriefSaved")

    # ---- a share taken
    def deal(self, coin=None):
        p = Person(self, coin=coin)
        p.to_the_ambush()
        p.press("Dunmore", {"DunmoreHold": ["share"], "DunmoreShare": [0], "DunmoreDeal": [0]}, ["dunmore_deal"])
        self.assertEqual((p.g("TLM_G_CaravanOutcome"), p.g("TLM_G_CaravanMethod")), (3, 1))
        self.assertEqual(p.has(p.caps), 20)
        self.assertEqual(p.s.placed[REF + "Wagon"].inventory, {})
        return p

    def test_a_deal_and_a_confession(self):
        p = self.deal()
        # She looks through the player: a line on the screen's edge, no box.
        p.press("Nell")
        self.assertEqual(p.shown()[-1], "NellSilent")
        p.to_town()
        p.press("Keene", {"KeeneNell": [0]})
        p.hand_over("DebriefWitness", 0, "debrief_confess")
        self.assertEqual(p.g("TLM_G_MQ01_DebriefAnswer"), 3)

    def test_a_deal_and_the_blame_on_the_cutters(self):
        p = self.deal()
        p.to_town()
        p.hand_over("DebriefWitness", 1, "debrief_blame")
        self.assertEqual(p.g("TLM_G_MQ01_DebriefAnswer"), 4)

    def test_a_deal_and_she_is_lying(self):
        p = self.deal()
        p.to_town()
        p.hand_over("DebriefWitness", 2, "debrief_deny")
        self.assertEqual(p.g("TLM_G_MQ01_DebriefAnswer"), 5)

    def test_a_deal_and_nothing_said(self):
        p = self.deal()
        p.to_town()
        p.hand_over("DebriefWitness", 3)
        self.assertEqual(p.g("TLM_G_MQ01_DebriefAnswer"), 9)

    def refuse_share(self):
        p = Person(self)
        p.to_the_ambush()
        said = p.press("Dunmore", {"DunmoreHold": ["share"], "DunmoreShare": [1]}, ["dunmore_refuse"])
        self.assertEqual(said, ["DunmoreHold", "DunmoreShare"])
        self.assertEqual(p.has(p.caps), 0)
        self.assertFalse(p.s.player_in_combat())
        self.assertNotIn(37, p.s.quests["TLM_MQ01"].done)
        self.assertEqual(p.g("TLM_G_CaravanOutcome"), 0)
        self.assertEqual(p.g("TLM_G_CaravanMethod"), 0)
        self.assertFalse(p.s.placed[REF + "Abel"].dead)
        return p

    def test_refusing_share_leaves_peacefully_then_times_out(self):
        p = self.refuse_share()
        p.wait(95, "evade_timer")
        self.assertEqual(p.g("TLM_G_CaravanOutcome"), 2)
        p.to_town()
        p.hand_over("DebriefEvaded", 0, "debrief_admit")

    def test_refusing_share_then_walking_to_town_can_finish(self):
        p = self.refuse_share()
        p.to_town()
        p.hand_over("DebriefEvaded", 2)

    def test_refusing_share_does_not_disable_a_later_fight(self):
        p = self.refuse_share()
        p.press("Dunmore", {"DunmoreHold": ["fight"], "DunmoreTurns": [0]}, ["attack_cutter"])
        self.assertTrue(p.s.player_in_combat())
        self.assertIn(37, p.s.quests["TLM_MQ01"].done)
        p.kill("Dunmore", "player_kills_lead")
        p.to_town()
        p.hand_over("DebriefSaved")

    # ---- walked past
    def walked_past(self):
        p = Person(self)
        p.to_the_ambush()
        p.press("Dunmore", {"DunmoreHold": ["leave"]}, ["dunmore_talk", "walk_away_from_dunmore"])
        self.assertFalse(p.s.player_in_combat())
        self.assertNotIn(37, p.s.quests["TLM_MQ01"].done)
        self.assertEqual(p.has(p.caps), 0)
        self.assertEqual(p.g("TLM_G_CaravanOutcome"), 0)
        p.wait(95, "evade_timer")
        self.assertEqual(p.g("TLM_G_CaravanOutcome"), 2)
        p.press("Nell", {"NellEvaded": [1]})
        p.to_town()
        return p

    def test_walked_past_and_admitted(self):
        p = self.walked_past()
        p.hand_over("DebriefEvaded", 0, "debrief_admit")
        self.assertEqual(p.g("TLM_G_MQ01_DebriefAnswer"), 1)

    def test_walked_past_and_denied(self):
        p = self.walked_past()
        p.hand_over("DebriefEvaded", 1, "debrief_deny")
        self.assertEqual(p.g("TLM_G_MQ01_DebriefAnswer"), 2)

    def test_walked_past_and_nothing_said(self):
        p = self.walked_past()
        p.hand_over("DebriefEvaded", 2)
        self.assertEqual(p.g("TLM_G_MQ01_DebriefAnswer"), 9)

    def test_walking_on_to_town_is_walking_past(self):
        p = Person(self)
        p.to_the_ambush()
        p.to_town()
        self.assertEqual(p.g("TLM_G_CaravanOutcome"), 2)
        p.hand_over("DebriefEvaded", 2)

    # ---- never met, lost, nobody left
    def test_the_ambush_never_met(self):
        p = Person(self)
        p.press("Dispatch", events=["take_dispatch"])
        p.to_town()
        self.assertEqual(p.g("TLM_G_CaravanOutcome"), 4)
        p.press("Nell", {"NellMissed": [0]})
        p.hand_over("DebriefMissed")

    def test_the_wagon_saved_and_its_owner_lost(self):
        p = Person(self, coin=1)
        p.to_the_ambush()
        p.press("Dunmore", {"DunmoreHold": ["risk"], "DunmoreBreaks": [0]}, ["dunmore_speech_success"])
        p.kill("Nell", "nell_dies_other", unprotect=True, by_player=False)
        p.to_town()
        p.hand_over("DebriefLost")

    def test_the_player_shoots_the_caravan_and_nobody_is_left(self):
        p = Person(self)
        p.to_the_ambush()
        p.kill("Nell", "player_kills_nell")
        self.assertEqual((p.g("TLM_G_CaravanOutcome"), p.g("TLM_G_CaravanMethod")), (3, 2))
        p.to_town()
        p.hand_over("DebriefNoWitness")

    def test_the_one_left_to_speak_is_abel(self):
        p = Person(self, coin=1)
        p.to_the_ambush()
        p.press("Dunmore", {"DunmoreHold": ["risk"], "DunmoreBreaks": [0]}, ["dunmore_speech_success"])
        p.kill("Nell", "player_kills_nell")
        p.to_town()
        said = p.hand_over("DebriefWitnessAbel", 2, "debrief_deny")
        self.assertNotIn("DebriefWitness", said)
        self.assertEqual(p.g("TLM_G_MQ01_DebriefAnswer"), 5)

    # ---- Pritchard before the dispatch
    def test_pritchard_before_the_dispatch_changes_nothing(self):
        p = Person(self)
        p.to_town()
        p.press("Pritchard", {"PritchardNoCase": [1], "PritchardMark": [0]}, ["pritchard_no_dispatch"])
        p.press("Pritchard", {"PritchardNoCase": [2], "PritchardMark": [0]}, ["pritchard_no_dispatch"])
        self.assertFalse(p.s.quests["TLM_MQ01"].completed)

    def test_not_yet(self):
        p = Person(self)
        p.press("Dispatch", events=["take_dispatch"])
        p.to_town()
        p.press("Pritchard", {"PritchardCase": [1]})
        self.assertNotIn(50, p.s.quests["TLM_MQ01"].done)
        p.hand_over("DebriefMissed")

    # ---- Signed Clean
    def with_the_ledger(self, p):
        p.press("Ledger", events=["take_ledger"])
        return p

    def test_the_evidence_one_piece_at_a_time(self):
        p = Person(self)
        p.press("Pike", {"PikeHello": [0]})
        p.press("Vane", {"VaneHello": [0]})
        p.press("BrakeShoes", boxes={"TLM_MSG_E1": [0]}, events=["examine_e1"])
        self.with_the_ledger(p)
        self.assertEqual(p.g("TLM_G_SQ01_EvidenceLevel"), 1)
        p.press("DrawBar", boxes={"TLM_MSG_E2": [0]}, events=["examine_e2"])
        p.press("Journal", events=["take_journal"])
        self.assertEqual(p.g("TLM_G_SQ01_EvidenceLevel"), 2)
        p.to_town()
        p.press("Pike", {"PikeBook": [1]})
        self.assertNotIn(14, p.s.quests["TLM_SQ01"].done)
        p.press("Pike", {"PikeBook": [0]}, ["pike_parts_book"])
        p.press("Pike", {"PikeAfter": [0]})

    def test_reported_while_carrying_the_dispatch(self):
        p = Person(self)
        p.press("Dispatch", events=["take_dispatch"])
        self.with_the_ledger(p)
        p.press("Journal", events=["take_journal"])
        self.assertNotIn(20, p.s.quests["TLM_SQ01"].done, "papers alone do not finish the wreck comparison")
        p.press("BrakeShoes", boxes={"TLM_MSG_E1": [0]}, events=["examine_e1"])
        self.assertIn(20, p.s.quests["TLM_SQ01"].done, "the actual physical comparison makes the case ready")
        p.to_town()
        said = p.press("Pritchard", {"PritchardCaseAndMore": [2], "PritchardReported": [0]}, ["sq_report"])
        self.assertEqual(said, ["PritchardCaseAndMore", "PritchardReported"])
        self.assertEqual((p.g("TLM_G_SQ01_Outcome"), p.g("TLM_G_SQ01_YardAlerted")), (1, 1))
        # Nothing more to report: the plain box again.
        p.hand_over("DebriefMissed")

    def test_reported_before_the_dispatch_and_after_the_chapter(self):
        p = Person(self)
        self.with_the_ledger(p)
        p.press("Journal", events=["take_journal"])
        self.assertNotIn(20, p.s.quests["TLM_SQ01"].done, "papers alone do not finish the wreck comparison")
        p.press("BrakeShoes", boxes={"TLM_MSG_E1": [0]}, events=["examine_e1"])
        self.assertIn(20, p.s.quests["TLM_SQ01"].done, "the actual physical comparison makes the case ready")
        p.to_town()
        p.press("Pritchard", {"PritchardNoCaseAndMore": [3], "PritchardReported": [0]}, ["sq_report"])
        self.assertEqual(p.g("TLM_G_SQ01_Outcome"), 1)

        q = Person(self)
        q.press("Dispatch", events=["take_dispatch"])
        self.with_the_ledger(q)
        q.press("BrakeShoes", boxes={"TLM_MSG_E1": [0]}, events=["examine_e1"])
        q.to_town()
        q.hand_over("DebriefMissed", more=True)
        # Continue goes on to the Mercy briefing ("Not now."); the report keeps its own button.
        q.press("Pritchard", {"PritchardAfterAndMore": [0]}, boxes={BRIEF_HUB: [3]})
        self.assertEqual(q.g("TLM_G_SQ01_Outcome"), 0)
        q.press("Pritchard", {"PritchardAfterAndMore": [1], "PritchardReported": [0]}, ["sq_report"])
        self.assertEqual(q.g("TLM_G_SQ01_Outcome"), 1)

    def test_sold_to_vane(self):
        p = Person(self)
        self.with_the_ledger(p)
        p.press("Journal", events=["take_journal"])
        self.assertNotIn(20, p.s.quests["TLM_SQ01"].done, "papers alone do not finish the wreck comparison")
        p.press("BrakeShoes", boxes={"TLM_MSG_E1": [0]}, events=["examine_e1"])
        self.assertIn(20, p.s.quests["TLM_SQ01"].done, "the actual physical comparison makes the case ready")
        p.to_town()
        p.press("Vane", {"VaneOffer": [1]})
        self.assertEqual(p.g("TLM_G_SQ01_Outcome"), 0)
        p.press("Vane", {"VaneOffer": [0]}, ["sq_sell"])
        self.assertEqual((p.g("TLM_G_SQ01_Outcome"), p.g("TLM_G_SQ01_VaneHasLedger"), p.has(p.caps)), (5, 1, 120))
        self.assertEqual((p.has("TLM_BOOK_RailMaintLedger"), p.has("TLM_BOOK_MarshalLog")), (0, 0))
        p.press("Vane", {"VanePaid": [0]})

    def test_posted_naming_the_yard_office(self):
        p = Person(self)
        self.with_the_ledger(p)
        p.press("Journal", events=["take_journal"])
        self.assertNotIn(20, p.s.quests["TLM_SQ01"].done, "papers alone do not finish the wreck comparison")
        p.press("BrakeShoes", boxes={"TLM_MSG_E1": [0]}, events=["examine_e1"])
        self.assertIn(20, p.s.quests["TLM_SQ01"].done, "the actual physical comparison makes the case ready")
        p.to_town()
        p.press("Pike", {"PikeBook": [0]}, ["pike_parts_book"])
        p.press("NoticeBoard", boxes={"TLM_MSG_PublishChoice": [3]})
        self.assertEqual(p.g("TLM_G_SQ01_Outcome"), 0)
        p.press("NoticeBoard", boxes={"TLM_MSG_PublishChoice": [1]}, events=["sq_post_yard"])
        self.assertEqual(p.g("TLM_G_SQ01_Outcome"), 3)
        # And the board has nothing more to offer.
        p.press("NoticeBoard")

    def test_the_yard_office_cannot_be_named_on_thin_evidence(self):
        p = Person(self)
        self.with_the_ledger(p)
        p.press("BrakeShoes", boxes={"TLM_MSG_E1": [0]}, events=["examine_e1"])
        p.to_town()
        with self.assertRaises(SimError) as raised:
            p.press("NoticeBoard", boxes={"TLM_MSG_PublishChoice": [1]})
        self.assertIn("not shown as things stand", str(raised.exception))

    def test_posted_naming_haskell(self):
        p = Person(self)
        self.with_the_ledger(p)
        p.press("BrakeShoes", boxes={"TLM_MSG_E1": [0]}, events=["examine_e1"])
        p.to_town()
        p.press("Haskell", {"Haskell": [0]})
        p.press("NoticeBoard", boxes={"TLM_MSG_PublishChoice": [2]}, events=["sq_post_haskell"])
        self.assertEqual((p.g("TLM_G_SQ01_Outcome"), p.g("TLM_G_SQ01_HaskellScapegoated")), (4, 1))
        self.assertTrue(p.s.placed[REF + "Haskell"].disabled)
        p.press("Pike", {"PikeHaskell": [0]})
        p.press("Keene", {"KeeneHaskell": [0]})

    def test_posted_with_no_name(self):
        p = Person(self)
        self.with_the_ledger(p)
        p.press("DrawBar", boxes={"TLM_MSG_E2": [0]}, events=["examine_e2"])
        p.to_town()
        p.press("NoticeBoard", boxes={"TLM_MSG_PublishChoice": [0]}, events=["sq_post"])
        self.assertEqual(p.g("TLM_G_SQ01_Outcome"), 2)

    def test_burned(self):
        p = Person(self)
        # The stove does nothing for somebody without the ledger.
        p.press("Stove")
        self.with_the_ledger(p)
        p.to_town()
        p.press("Stove", boxes={"TLM_MSG_BurnLedger": [1]})
        self.assertEqual(p.g("TLM_G_SQ01_Outcome"), 0)
        p.press("Stove", boxes={"TLM_MSG_BurnLedger": [0]}, events=["sq_destroy"])
        self.assertEqual((p.g("TLM_G_SQ01_Outcome"), p.has("TLM_BOOK_RailMaintLedger")), (6, 0))


class WhatThePlayCatches(unittest.TestCase):
    """Faults put into TLM:Act1Walk on purpose: the comparison with the logic
    model, or a count of what the player was given, has to notice each."""

    def setUp(self):
        need_act1_build(self)

    def road(self, scripts, coin=1):
        p = Person(self, coin=coin, scripts=scripts)
        p.to_the_ambush()
        return p

    def test_two_answers_the_wrong_way_round(self):
        scripts = changed_scripts("Act1Walk.psc", "If told == 0\n\t\t\tTLM_MQ01.SetStage(53)", "If told == 0\n\t\t\tTLM_MQ01.SetStage(54)")
        p = self.road(scripts)
        p.press("Dunmore", {"DunmoreHold": ["share"], "DunmoreShare": [0], "DunmoreDeal": [0]}, ["dunmore_deal"])
        p.to_town()
        with self.assertRaises(AssertionError):
            p.hand_over("DebriefWitness", 0, "debrief_confess")

    def test_a_coin_that_always_falls_one_way(self):
        scripts = changed_scripts("Act1Walk.psc", "Return Utility.RandomInt(0, 1) == 1", "Return true")
        p = self.road(scripts, coin=0)
        # The coin fell tails and he breaks all the same: a box the person did not expect.
        with self.assertRaises((AssertionError, SimError)):
            p.press("Dunmore", {"DunmoreHold": ["risk"], "DunmoreTurns": [0]}, ["dunmore_speech_fail"])

    def test_walking_on_that_settles_something(self):
        from sim import parsed
        # First prove and play the current peaceful button with unmodified scripts.
        quiet = self.road(SCRIPTS)
        quiet.press("Dunmore", {"DunmoreHold": ["leave"]}, ["dunmore_talk", "walk_away_from_dunmore"])
        self.assertEqual(quiet.g("TLM_G_CaravanOutcome"), 0)
        self.assertNotIn(32, quiet.s.quests["TLM_MQ01"].done)
        self.assertFalse(quiet.s.player.combat_target)
        self.assertTrue(all(not quiet.s.placed[REF + name].combat_target
                            for name in ("Dunmore", "Cutter1", "Cutter2", "Cutter3")))
        marker = '\t; "[Leave the caravan] I\'m walking away.": the same non-escalating exit.'
        scripts = changed_scripts("Act1Walk.psc", marker, "\tIf answer == 1\n\t\tTLM_MQ01.SetStage(32)\n\tEndIf\n" + marker)
        self.addCleanup(shutil.rmtree, scripts)
        p = self.road(SCRIPTS)
        self.assertEqual(int(p.hold["leave"]), 1)
        # Inject only into this test instance AFTER the real menu pairing is proven.
        # Otherwise the pairing precheck, rather than actual play, rejects the fault.
        walks = [i for i in p.s.quests["TLM_A1"].scripts if i.script.name.lower() == "tlm:act1walk"]
        self.assertEqual(len(walks), 1)
        walk = walks[0]
        definitions_before = dict(p.s.scripts)
        instances_before = [(i, i.script) for q in p.s.quests.values()
                            for i in q.scripts + [s for a in q.aliases.values() for s in a.scripts]]
        props_before, vars_before = walk.props, walk.vars
        mutant = parsed(scripts)["tlm:act1walk"]
        # Keep this session's identity-based casts consistent with its one replaced instance.
        p.s.scripts = dict(p.s.scripts)
        p.s.scripts["tlm:act1walk"] = mutant
        walk.script = mutant
        self.assertEqual([n for n, definition in definitions_before.items()
                          if p.s.scripts[n] is not definition], ["tlm:act1walk"])
        self.assertIs(parsed(SCRIPTS)["tlm:act1walk"], definitions_before["tlm:act1walk"])
        self.assertTrue(all(i.script is definition for i, definition in instances_before if i is not walk))
        self.assertIs(walk.script, p.s.scripts["tlm:act1walk"])
        self.assertIs(walk.props, props_before)
        self.assertIs(walk.vars, vars_before)
        with self.assertRaisesRegex(AssertionError, "pressed Dunmore"):
            p.press("Dunmore", {"DunmoreHold": ["leave"]}, ["dunmore_talk", "walk_away_from_dunmore"])
        self.assertIn((MSG + "DunmoreHold", 1), p.s.boxes_answered, "the paired leave button must be answered")
        self.assertIn(32, p.s.quests["TLM_MQ01"].done, "the fault must actually execute")
        self.assertFalse([line for line in p.s.papyrus_log if line.startswith("error:")])

    def test_a_share_paid_whatever_became_of_the_deal(self):
        # The player says "Done.", and before the deal is struck the wagon is
        # saved some other way (here: by a stage set while the last box is
        # open). The quest lets the first resolution stand, so there is no
        # deal and no share. The fault pays one all the same.
        def played(scripts):
            p = self.road(scripts)
            mq = p.s.quests["TLM_MQ01"]

            def meanwhile(message):
                if message == MSG + "DunmoreDeal":
                    p.s.spawn(p.s.n_quest_setstage(mq, None, 31), "the wagon is saved meanwhile")
            p.s.on_box = meanwhile
            p.s.answers = {MSG + "DunmoreHold": [p.hold["share"]], MSG + "DunmoreShare": [0], MSG + "DunmoreDeal": [0]}
            p.s.walk_to(REF + "Dunmore")
            p.s.press_activate(REF + "Dunmore")
            p.pause()
            self.assertEqual((p.g("TLM_G_CaravanOutcome"), p.g("TLM_G_CaravanMethod")), (1, 0))
            return p.has(p.caps)
        fault = changed_scripts("Act1Walk.psc", "If Caps && Outcome() == OUT_EXPLOITED && TLM_G_CaravanMethod.GetValueInt() == METHOD_DEAL", "If Caps")
        self.assertEqual(played(fault), 20, "the fault was not put in")
        self.assertEqual(played(SCRIPTS), 0)

    def test_thanks_given_twice(self):
        scripts = changed_scripts("Act1Walk.psc", "\t\t\t\tnellThanked = true\n", "")
        p = self.road(scripts)
        p.press("Dunmore", {"DunmoreHold": ["risk"], "DunmoreBreaks": [0]}, ["dunmore_speech_success"])
        p.press("Nell", {"NellSaved": [0]}, ["nell_reward"])
        p.press("Nell", {"NellSaved": [0]})
        self.assertEqual(p.has(p.caps), 60, "the fault was not put in")

    def test_a_line_shown_to_somebody_dead(self):
        scripts = changed_scripts("Act1Walk.psc", "If akWho && !akWho.IsDead() && !akWho.IsInCombat()", "If akWho && !akWho.IsInCombat()")
        p = self.road(scripts)
        p.kill("Dunmore", "player_kills_lead")
        # The stand-in's person does not press the button on the dead (their
        # pockets open), so the call is made as the alias's script would make it.
        p.s.answers = {MSG + "DunmoreAfter": [0]}
        p.s.invoke("TLM_A1", "Spoken", [1, p.s.placed[REF + "Dunmore"]])
        self.assertEqual(p.shown()[-1], "DunmoreAfter", "the fault was not put in")
        q = self.road(SCRIPTS)
        q.kill("Dunmore", "player_kills_lead")
        q.s.invoke("TLM_A1", "Spoken", [1, q.s.placed[REF + "Dunmore"]])
        self.assertNotIn("DunmoreAfter", q.shown())


class TheLinesAndTheScript(unittest.TestCase):
    """The plugin's messages for the section, the script that shows them and
    the numbers the two scripts share."""

    def setUp(self):
        self.data = need_act1_build(self)
        self.source = (SCRIPTS / "Act1Walk.psc").read_text()
        self.a1 = [q for q in self.data["Quests"] if q["EditorId"] == "TLM_A1"][0]

    def test_every_line_is_a_property_and_is_shown_somewhere(self):
        props = {p["Name"]: p["Target"] for p in self.a1["Scripts"][0]["Props"] if p["Kind"] == "object" and (p["Target"] or "").startswith(MSG)}
        lines = [m["EditorId"] for m in self.data["Messages"] if m["EditorId"].startswith(MSG)]
        self.assertEqual(sorted(props.values()), sorted(lines))
        body = self.source.split("; ================================================================== set-up")[1]
        for name, target in props.items():
            self.assertEqual(name, "Say" + target[len(MSG):])
            self.assertIn(name, body, "%s is never shown" % name)

    def test_every_road_played_here_shows_every_line(self):
        # Ordinary lines stay here; only the staged warning has a dedicated owner.
        tests = Path(__file__).read_text()
        for m in self.data["Messages"]:
            if m["EditorId"].startswith(MSG):
                name = m["EditorId"][len(MSG):]
                if name == "SheriffWarning":
                    owner = Path(__file__).with_name("test_dunmore_pairing.py").read_text()
                    self.assertIn('"%s"' % name, owner, "no dedicated test brings up the line %s" % name)
                else:
                    self.assertIn('"%s"' % name, tests, "no test here brings up the line %s" % name)

    def test_the_two_scripts_agree_on_who_is_who(self):
        import re
        numbers = dict(re.findall(r"int WHO_(\w+) = (\d+) Const", self.source))
        on_aliases = {a["Name"]: s["Props"][0]["Value"] for a in self.a1["Aliases"] for s in a["Scripts"] if s["Name"] == "TLM:Act1Talk"}
        want = {"Dunmore": "DUNMORE", "Nell": "NELL", "Abel": "ABEL", "Cutter1": "CUTTER", "Cutter2": "CUTTER", "Cutter3": "CUTTER",
                "Pritchard": "PRITCHARD", "Pike": "PIKE", "Vane": "VANE", "Keene": "KEENE", "Talbot": "TALBOT", "Haskell": "HASKELL",
                "Revolver": "REVOLVER"}
        self.assertEqual(on_aliases, {alias: int(numbers[who]) for alias, who in want.items()})

    def test_no_line_names_what_act_one_does_not_know(self):
        # CANON: nobody in Act I knows of the Deep or of MERIDIAN.
        for m in self.data["Messages"]:
            if m["EditorId"].startswith(MSG):
                for word in ("Deep", "Meridian", "MERIDIAN", "Rider", "Charter", "Open Ledger", "vault", "Vault", "%"):
                    self.assertNotIn(word, m["Text"], m["EditorId"])

    def test_box_limits_allow_only_the_reviewed_five_choice_dunmore_menu(self):
        for m in self.data["Messages"]:
            if m["EditorId"].startswith(MSG) and m["Box"]:
                if m["EditorId"] == MSG + "DunmoreHold":
                    self.assertEqual(len(m["Buttons"]), 5, m["EditorId"])
                else:
                    self.assertTrue(1 <= len(m["Buttons"]) <= 4, m["EditorId"])
                self.assertTrue(all(not b["Conditions"] for b in m["Buttons"]), m["EditorId"])

    def test_dunmore_buttons_disclose_combat_and_leave_routes(self):
        messages = {m["EditorId"]: m for m in self.data["Messages"]}
        hold = messages[MSG + "DunmoreHold"]["Buttons"]
        share = messages[MSG + "DunmoreShare"]["Buttons"]
        self.assertEqual([b["Text"] for b in hold], [
            "[Risk combat] Pritchard hangs road-takers. Leave.",
            "[Fight] Let them go.", "What kind of share?", "[Leave] I'm walking away.",
            "[Call for help] Sheriff! Over here!"])
        self.assertEqual([b["Text"] for b in share], ["[Help rob the wagon] Take the share.", "[Leave] No deal. I'm leaving."])

    def test_handoff_and_repeat_talk_explain_the_demo_boundary(self):
        messages = {m["EditorId"]: m for m in self.data["Messages"]}
        for name in ("PritchardHandOff", "PritchardAfter", "PritchardAfterAndMore"):
            message = messages[MSG + name]
            # GREENWATER-STORY-001 (order, item 1): in this candidate one later road is playable, and the
            # first section's own ending says so instead of saying that none is.
            self.assertTrue(message["Text"].endswith('"\n\n[Speak to Pritchard again for directions to the three roads.]'), message["Text"])
            self.assertNotIn('Later routes are not playable', message["Text"])
            self.assertLessEqual(len(message["Text"].encode('ascii')), 240, name)
            expected = ["Continue"] + (["[Optional] Report the maintenance ledger."] if name.endswith("AndMore") else [])
            self.assertEqual([b["Text"] for b in message["Buttons"]], expected)




class OptionalOpeningGreetingRecordings(unittest.TestCase):
    """Real controller/activation paths with synthetic optional Sound/native outcomes.

    Role-matched original bindings are component data in the normal Person fixture;
    these checks do not reproduce the private world layout or native audio output.
    """

    def setUp(self):
        need_act1_build(self)

    def greeting_case(self, actor_name, mode="normal"):
        import sim
        p = Person(self, coin=1, scripts=SCRIPTS)
        s = p.s
        walk = s.quests["TLM_A1"].scripts[0]
        actor = s.placed[REF + actor_name]
        other = s.placed[REF + "Abel"]
        listener = s.player
        ada = actor_name == "Pike"
        message = MSG + ("PikeHello" if ada else "NellLive")
        sound_name = "OptionalGreetingTest" + actor_name
        sound_property = "recordedpikehello" if ada else "nelllivesound"
        original_property = "openingoriginalpike" if ada else "openingoriginalnell"
        alias_property = "alias_pike" if ada else "alias_nell"
        walk.props[sound_property] = None if mode == "absent" else sim.Sound(sound_name)
        walk.props[original_property] = actor
        if ada:
            walk.props["recordedpikehelloseconds"] = 0.0 if mode == "invalid" else 10.96
        if mode == "book":
            s.quests["TLM_SQ01"].done = [5, 10]
        elif mode == "after":
            s.quests["TLM_SQ01"].done = [5, 10, 14]
        elif mode == "haskell":
            s.set_global("TLM_G_SQ01_HaskellScapegoated", 1)
        s.answers = {message: [0], MSG + "PikeBook": [0],
                     MSG + "PikeAfter": [0], MSG + "PikeHaskell": [0]}
        s.walk_to(REF + actor_name)
        before = (p.has(p.caps), list(s.quests["TLM_MQ01"].done),
                  list(s.quests["TLM_SQ01"].done), walk.vars.get("inquirystate"),
                  walk.vars.get("nellthanked"))
        native = s.native
        shown = []

        def outcomes(gs, obj, ctx, name, args, frame, line):
            key = name.lower()
            if key == "play" and getattr(obj, "editor_id", None) == sound_name:
                if mode == "nohandle":
                    return -1
                if mode == "latehandle":
                    result = yield from native(gs, obj, ctx, name, args, frame, line)
                    s.remote_event(listener, "OnPlayerLoadGame", [])
                    yield ("sleep", 0.1)
                    return result
            if key == "show" and getattr(obj, "editor_id", None) == message:
                shown.append(name)
                if mode == "cancel":
                    return -1
                if mode == "combat":
                    actor.combat_target = listener
                if mode == "actor":
                    walk.props[original_property] = other
                if mode == "alias":
                    walk.props[alias_property].ref = other
                if mode == "player":
                    replacement = sim.Actor(sim.Form("ReplacementGreetingTest", "ActorBase", True))
                    replacement.cell, replacement.pos = listener.cell, listener.pos
                    s.player = replacement
                if mode == "load":
                    s.remote_event(listener, "OnPlayerLoadGame", [])
                    yield ("sleep", 0.1)
            return (yield from native(gs, obj, ctx, name, args, frame, line))

        s.native = outcomes
        s.press_activate(REF + actor_name)
        s.run(s.now + 3)
        self.assertFalse([line for line in s.papyrus_log if line.startswith("error:")])
        self.assertEqual(p.has(p.caps), before[0])
        self.assertEqual(s.quests["TLM_MQ01"].done, before[1])
        if mode != "book":
            self.assertEqual(s.quests["TLM_SQ01"].done, before[2])
        self.assertEqual(walk.vars.get("inquirystate"), before[3])
        self.assertEqual(walk.vars.get("nellthanked"), before[4])
        instances = [v for v in s.sound_instances.values()
                     if v["sound"].editor_id == sound_name]
        return p, walk, actor, shown, instances

    def test_unresolved_nell_greeting_plays_once_from_the_original(self):
        p, walk, actor, shown, instances = self.greeting_case("Nell")
        self.assertEqual(len(instances), 1)
        self.assertIs(instances[0]["source"], actor)
        self.assertEqual(len(shown), 1)

    def test_fresh_ada_greeting_plays_once_without_advancing_the_book(self):
        p, walk, actor, shown, instances = self.greeting_case("Pike")
        self.assertEqual(len(instances), 1)
        self.assertIs(instances[0]["source"], actor)
        self.assertEqual(len(shown), 1)
        self.assertNotIn(14, p.s.quests["TLM_SQ01"].done)

    def test_missing_optional_or_invalid_duration_keeps_the_old_caption(self):
        for actor, mode in [("Nell", "absent"), ("Pike", "absent"), ("Pike", "invalid")]:
            with self.subTest(actor=actor, mode=mode):
                p, walk, original, shown, instances = self.greeting_case(actor, mode)
                self.assertEqual(len(shown), 1)
                self.assertFalse(instances)

    def test_refused_or_interrupted_recordings_release_only_their_owner(self):
        for actor in ["Nell", "Pike"]:
            for mode in ["nohandle", "load", "latehandle", "cancel", "combat",
                         "actor", "alias", "player"]:
                with self.subTest(actor=actor, mode=mode):
                    p, walk, original, shown, instances = self.greeting_case(actor, mode)
                    if mode in ["nohandle", "latehandle"]:
                        self.assertFalse(shown)
                    self.assertFalse(walk.vars.get("openingvoicepending"))
                    self.assertLess(walk.vars.get("openingvoiceinstance"), 0)

    def test_ada_book_aftermath_and_haskell_still_precede_the_greeting(self):
        for mode, name in [("book", "PikeBook"), ("after", "PikeAfter"),
                           ("haskell", "PikeHaskell")]:
            with self.subTest(mode=mode):
                p, walk, original, shown, instances = self.greeting_case("Pike", mode)
                self.assertFalse(shown)
                self.assertFalse(instances)
                self.assertIn(MSG + name, p.s.messages_shown)

    def test_greeting_only_reservation_rejects_foreign_or_dead_aliases(self):
        import sim
        for actor_name in ["Nell", "Pike"]:
            for mode in ["greeting", "none", "foreign", "dead"]:
                with self.subTest(actor=actor_name, mode=mode):
                    p = Person(self, coin=1, scripts=SCRIPTS)
                    s = p.s
                    walk = s.quests["TLM_A1"].scripts[0]
                    actor = s.placed[REF + actor_name]
                    other = s.placed[REF + "Abel"]
                    ada = actor_name == "Pike"
                    prefix = "pike" if ada else "nell"
                    sound = sim.Sound("ReservationGreetingTest") if mode != "none" else None
                    voice = sim.VoiceType("ExistingGreetingIdentityTest")
                    if ada:
                        walk.props.update(recordedpikebook=None, recordedpikehello=sound,
                                          openingoriginalpike=actor, pikerecordedvoice=voice)
                    else:
                        walk.props.update(nellsavedsound=None, nelllivesound=sound,
                                          openingoriginalnell=actor, nellrecordedvoice=voice)
                    if mode == "foreign":
                        walk.props["alias_" + prefix].ref = other
                    if mode == "dead":
                        actor.dead = True
                    before = (actor.activation_blocked, actor.voice_override,
                              other.activation_blocked, other.voice_override)
                    method = "ConfigurePikeActivation" if ada else "ConfigureNellActivation"
                    s.invoke("TLM_A1", method, [], until=s.now + 3)
                    self.assertFalse([line for line in s.papyrus_log if line.startswith("error:")])
                    if mode == "greeting":
                        self.assertTrue(actor.activation_blocked)
                        self.assertIs(actor.voice_override, voice)
                    else:
                        self.assertEqual((actor.activation_blocked, actor.voice_override,
                                          other.activation_blocked, other.voice_override), before)


class NextStepCueFromState(unittest.TestCase):
    """The optional "Directions" activators (Act1Guide.psc, read-only; Act1Walk owns
    the state it reads) answer "what do I do next?" from the quests' real state.
    Asking changes nothing: no stage, item, coin, evidence or outcome. Stand-in logic
    only: not a Papyrus compile, not native text readability, not a physical walk."""

    MQ = "TLM_MQ01"
    NO_COIN = 99           # same "no coin flip" value the hold-up tests use
    HOLD = MSG + "DunmoreHold"

    def setUp(self):
        need_act1_build(self)

    def snapshot(self, p):
        s = p.s
        return {"mq": sorted(s.quests[self.MQ].done), "sq": sorted(s.quests["TLM_SQ01"].done),
                "inventory": {getattr(f, "editor_id", str(f)): n for f, n in s.player.inventory.items()},
                "sq outcome": p.g("TLM_G_SQ01_Outcome"), "caravan": p.g("TLM_G_CaravanOutcome"),
                "evidence": p.g("TLM_G_SQ01_EvidenceLevel"), "done": p.g("TLM_G_MQ01_Done")}

    def ask(self, p, guide="GuideMercy"):
        """Presses the guide once; returns its one box, and proves nothing else moved."""
        before_state, before_boxes = self.snapshot(p), len(p.s.message_boxes)
        p.s.answers = {}
        p.s.walk_to(REF + guide)
        p.s.press_activate(REF + guide)
        p.pause()
        self.assertEqual(self.snapshot(p), before_state, "asking for directions changed the game")
        boxes = p.s.message_boxes[before_boxes:]
        self.assertEqual(len(boxes), 1)
        return boxes[0]

    def call_for_help(self, p, break_anchor):
        """The player's explicit [Call for help] with one help anchor disabled: HelpApproach fails the
        approach before he arrives; HelpHome fails the return after he arrived."""
        p.to_the_ambush()
        p.s.placed[REF + break_anchor].disabled = True
        p.s.answers = {self.HOLD: [dunmore_pairing.button_for(p.hold, "help")], MSG + "SheriffWarning": [0]}
        p.s.walk_to(REF + "Dunmore")
        p.s.press_activate(REF + "Dunmore")
        p.pause()

    def assert_unfinished_cue(self, text):
        self.assertIn("call for Pritchard's help is unfinished", text)
        self.assertIn("Speak to Pritchard again when the road is clear", text)
        # It must not claim where he is: the flag is set before his approach.
        for claim in ("out at the wagon", "not at his cabin", "arrived", "beyond the timber posts", "Fight means combat"):
            self.assertNotIn(claim, text)

    def test_failed_approach_before_arrival_makes_no_location_claim(self):
        # Sam's reproduction: HelpApproach disabled, so Pritchard never moves, yet the flag is set.
        p = Person(self, coin=self.NO_COIN)
        pose = lambda: (p.s.placed[REF + "Pritchard"].disabled, getattr(p.s.placed[REF + "Pritchard"], "cell", None))
        before = pose()
        self.call_for_help(p, "HelpApproach")
        self.assertEqual(pose(), before, "his pose did not change: the approach failed")
        self.assertNotIn(31, p.s.quests[self.MQ].done, "a failed approach saves nothing")
        first = self.ask(p, "GuideRoad")
        self.assert_unfinished_cue(first)
        self.assertEqual(self.ask(p, "GuideRoad"), first, "repeatable and the same")
        self.assert_unfinished_cue(self.ask(p, "GuideMercy"))
        self.assertEqual(p.has("TLM_MISC_Dispatch"), 1, "the dispatch is still the player's")

    def test_failed_return_after_arrival_keeps_the_same_conservative_cue_and_repeats(self):
        p = Person(self, coin=self.NO_COIN)
        self.call_for_help(p, "HelpHome")
        self.assertIn(31, p.s.quests[self.MQ].done)
        first = self.ask(p, "GuideRoad")
        self.assert_unfinished_cue(first)
        self.assertEqual(self.ask(p, "GuideRoad"), first)
        self.assert_unfinished_cue(self.ask(p, "GuideMercy"))

    def test_the_cue_returns_to_the_dispatch_once_the_help_visit_is_finished(self):
        p = Person(self, coin=self.NO_COIN)
        self.call_for_help(p, "HelpHome")
        self.assert_unfinished_cue(self.ask(p, "GuideRoad"))
        p.s.placed[REF + "HelpHome"].disabled = False
        p.s.answers = {}
        p.s.walk_to(REF + "Pritchard")
        p.s.press_activate(REF + "Pritchard")      # talking to him only sends him home
        p.pause()
        self.assertNotIn(50, p.s.quests[self.MQ].done, "sending him home is not the hand-over")
        text = self.ask(p, "GuideRoad")
        self.assertNotIn("unfinished", text)
        self.assertIn("take the dispatch to Sheriff Owen Pritchard", text)

    def test_dispatch_already_owned_is_not_asked_for_again(self):
        p = Person(self)
        before = self.ask(p, "GuideWreck")
        self.assertIn("look on the wooden barrel beside Gantt", before)
        p.press("Dispatch", events=["take_dispatch"])
        owned = self.ask(p, "GuideWreck")
        self.assertNotIn("barrel", owned)
        self.assertIn("take the dispatch to Sheriff Owen Pritchard", owned)
        self.assertEqual(p.has("TLM_MISC_Dispatch"), 1, "asking never adds a second dispatch")
        self.assertEqual(self.ask(p, "GuideWreck"), owned)

    def test_optional_evidence_neither_gates_nor_changes_the_cue(self):
        p = Person(self)
        p.press("Ledger", events=["take_ledger"])
        p.press("BrakeShoes", boxes={"TLM_MSG_E1": [0]}, events=["examine_e1"])
        level = p.g("TLM_G_SQ01_EvidenceLevel")
        text = self.ask(p, "GuideWreck")
        self.assertIn("look on the wooden barrel beside Gantt", text)
        self.assertIn("Other papers are optional evidence", text)
        self.assertEqual(p.g("TLM_G_SQ01_EvidenceLevel"), level)
        # The peaceful route still finishes: dispatch, town, hand-over.
        p.press("Dispatch", events=["take_dispatch"])
        p.to_town()
        self.assertIn("hand over the marshal's dispatch", self.ask(p, "GuideMercy"))
        p.hand_over("DebriefMissed", more=True)         # the ledger makes his box the "and more" one
        self.assertIn(50, p.s.quests[self.MQ].done)

    def test_not_now_at_pritchard_then_asking_again_changes_nothing(self):
        p = Person(self)
        p.press("Dispatch", events=["take_dispatch"])
        p.to_town()
        want = self.ask(p, "GuideMercy")
        self.assertIn("hand over the marshal's dispatch", want)
        for _ in range(2):
            p.press("Pritchard", {"PritchardCase": [1]})       # "Not yet."
            self.assertNotIn(50, p.s.quests[self.MQ].done)
            self.assertEqual(self.ask(p, "GuideMercy"), want, "declining leaves the same, still-true cue")
        p.hand_over("DebriefMissed")
        self.assertIn(50, p.s.quests[self.MQ].done)

    def test_report_already_accepted_leaves_the_dispatch_cue_and_is_not_offered_again(self):
        p = Person(self)
        p.press("Dispatch", events=["take_dispatch"])
        p.press("Ledger", events=["take_ledger"])
        p.press("Journal", events=["take_journal"])
        p.press("BrakeShoes", boxes={"TLM_MSG_E1": [0]}, events=["examine_e1"])
        p.to_town()
        p.press("Pritchard", {"PritchardCaseAndMore": [2], "PritchardReported": [0]}, ["sq_report"])
        accepted = (p.g("TLM_G_SQ01_Outcome"), p.g("TLM_G_SQ01_YardAlerted"))
        self.assertEqual(accepted[0], 1)
        text = self.ask(p, "GuideMercy")
        self.assertIn("hand over the marshal's dispatch", text)
        self.assertNotIn("report", text.lower())
        self.assertEqual((p.g("TLM_G_SQ01_Outcome"), p.g("TLM_G_SQ01_YardAlerted")), accepted)

    def test_directions_wait_while_a_conversation_owns_the_moment_and_return_when_it_is_released(self):
        # Act1Walk.talking is the conversation owner Act1Walk.CanReadGuide reads. It is set
        # directly because the stand-in does not deliver a second activation mid-dialogue.
        p = Person(self)
        p.press("Dispatch", events=["take_dispatch"])
        p.to_town()
        walk = p.s.quests["TLM_A1"].scripts[0]
        self.assertFalse(walk.vars["talking"], "nothing owns the moment after the player's own talking ended")
        want = self.ask(p, "GuideMercy")
        walk.vars["talking"] = True
        before = len(p.s.message_boxes)
        p.s.walk_to(REF + "GuideMercy")
        p.s.press_activate(REF + "GuideMercy")
        p.pause()
        self.assertEqual(p.s.message_boxes[before:], [], "the guide spoke over a conversation")
        walk.vars["talking"] = False                      # released
        self.assertEqual(self.ask(p, "GuideMercy"), want)
        # And a real talk releases it: after "Not yet." the owner is free again.
        p.press("Pritchard", {"PritchardCase": [1]})
        self.assertFalse(walk.vars["talking"])
        self.assertEqual(self.ask(p, "GuideMercy"), want)
        self.assertNotIn(50, p.s.quests[self.MQ].done)


class UnfinishedHelpSurvivesLoad(unittest.TestCase):
    """Failed [Call for help] followed by a save load (stand-in only; not a Papyrus compile, not native).

    Load sends OnPlayerLoadGame to the quest alias (MQ01.OnGameLoaded: epoch + 1, no actor moved)
    and to Act1Walk's remote registration (releases a pending opening-voice owner). Both are sent."""

    MQ = NextStepCueFromState.MQ
    NO_COIN = NextStepCueFromState.NO_COIN
    HOLD = NextStepCueFromState.HOLD
    setUp = NextStepCueFromState.setUp
    snapshot = NextStepCueFromState.snapshot
    ask = NextStepCueFromState.ask
    call_for_help = NextStepCueFromState.call_for_help
    assert_unfinished_cue = NextStepCueFromState.assert_unfinished_cue

    def load(self, p):
        p.s.ref_event(p.s.player, "OnPlayerLoadGame", [], 0)
        p.s.remote_event(p.s.player, "OnPlayerLoadGame", [])
        p.pause()

    def mq(self, p):
        return p.s.quests[self.MQ].scripts[0]

    def walk(self, p):
        return p.s.quests["TLM_A1"].scripts[0]

    def talk(self, p, boxes=None):
        p.s.answers = dict(boxes or {})
        p.s.walk_to(REF + "Pritchard")
        p.s.press_activate(REF + "Pritchard")
        p.pause()

    def silent_ask(self, p, guide="GuideRoad"):
        before = len(p.s.message_boxes)
        p.s.walk_to(REF + guide)
        p.s.press_activate(REF + guide)
        p.pause()
        return p.s.message_boxes[before:]

    def suppressed_until_ready_then_unfinished(self, p):
        walk = self.walk(p)
        # Not ready: an opening-voice owner is pending for this player. The directions must stay silent.
        walk.vars["openingvoicepending"] = True
        walk.vars["openingvoiceplayer"] = p.s.player
        # The registration RegisterForRemoteEvent in ShowOpeningRecording would have made.
        p.s.n_scriptobject_registerforremoteevent(walk, walk, p.s.player, "OnPlayerLoadGame")
        self.assertEqual(self.silent_ask(p), [], "the cue spoke while a load-owned request was pending")
        self.load(p)
        self.assertFalse(walk.vars["openingvoicepending"], "load released the pending owner")
        self.assertEqual(self.mq(p).props["sheriffhelpepoch"], 1, "load advanced the help epoch")
        self.assertTrue(walk.vars["helpreturndue"], "the unfinished visit survives the load")
        self.assert_unfinished_cue(self.ask(p, "GuideRoad"))
        self.assert_unfinished_cue(self.ask(p, "GuideMercy"))

    def handoff(self, p):
        p.s.answers = {MSG + "PritchardCase": [0], MSG + "DebriefMissed": [0], MSG + "DebriefSaved": [0], MSG + "DebriefEvaded": [0], BRIEF_HANDOFF: [0]}
        p.s.walk_to(REF + "Pritchard")
        p.s.press_activate(REF + "Pritchard")
        p.pause()

    def test_failed_approach_then_load_then_successful_return_then_separate_handoff(self):
        p = Person(self, coin=self.NO_COIN)
        self.call_for_help(p, "HelpApproach")
        self.assertNotIn(31, p.s.quests[self.MQ].done)
        self.suppressed_until_ready_then_unfinished(p)
        stages = sorted(p.s.quests[self.MQ].done)
        self.talk(p)                                      # his return is its own interaction
        self.assertFalse(self.walk(p).vars["helpreturndue"])
        self.assertFalse(self.mq(p).props["sheriffhelppending"])
        self.assertEqual(sorted(p.s.quests[self.MQ].done), stages, "returning him sets no stage")
        self.assertEqual(p.has("TLM_MISC_Dispatch"), 1)
        text = self.ask(p, "GuideRoad")
        self.assertNotIn("unfinished", text)
        self.assertIn("take the dispatch to Sheriff Owen Pritchard", text)
        self.handoff(p)                                   # only a separate interaction hands it over
        self.assertIn(50, p.s.quests[self.MQ].done)
        self.assertEqual([l for l in p.s.papyrus_log if l.startswith("error")], [])

    def test_failed_return_then_load_then_failed_return_again_then_success_then_separate_handoff(self):
        p = Person(self, coin=self.NO_COIN)
        self.call_for_help(p, "HelpHome")
        self.assertIn(31, p.s.quests[self.MQ].done)
        self.suppressed_until_ready_then_unfinished(p)
        stages = sorted(p.s.quests[self.MQ].done)
        self.talk(p)                                      # failed return after the load
        self.assertTrue(self.walk(p).vars["helpreturndue"])
        self.assertIn("couldn't return to Mercy", p.s.notifications[-1])
        self.assertEqual(sorted(p.s.quests[self.MQ].done), stages)
        self.assert_unfinished_cue(self.ask(p, "GuideRoad"))
        p.s.placed[REF + "HelpHome"].disabled = False     # road repaired
        self.talk(p)
        self.assertFalse(self.walk(p).vars["helpreturndue"])
        self.assertIn("back at his cabin", p.s.notifications[-1])
        self.assertNotIn(50, p.s.quests[self.MQ].done, "the return is not the hand-over")
        self.assertNotIn("unfinished", self.ask(p, "GuideRoad"))
        self.handoff(p)
        self.assertIn(50, p.s.quests[self.MQ].done)
        self.assertEqual([l for l in p.s.papyrus_log if l.startswith("error")], [])


class OptionalEvidenceInteractablesSayWhy(unittest.TestCase):
    """Owner: TLM:MessageStageAlias (NotYetText, set in Spec.cs on the SQ01 NoticeBoard and Stove
    aliases). Before the evidence stage a Notice board / Stove used to do nothing at all. Stand-in
    only: not a compile, not native text fit, not a physical walk."""

    def setUp(self):
        need_act1_build(self)

    def snap(self, p):
        return (sorted(p.s.quests["TLM_MQ01"].done), sorted(p.s.quests["TLM_SQ01"].done),
                dict(p.s.player.inventory), p.g("TLM_G_SQ01_Outcome"), p.g("TLM_G_SQ01_EvidenceLevel"))

    def use(self, p, what):
        before, boxes = self.snap(p), len(p.s.message_boxes)
        p.s.answers = {}
        p.s.walk_to(REF + what)
        p.s.press_activate(REF + what)
        p.pause()
        self.assertEqual(self.snap(p), before, what + " changed the game by only being asked")
        return p.s.message_boxes[boxes:]

    def test_board_and_stove_say_what_they_are_for_and_that_it_is_optional_and_repeat(self):
        p = Person(self)
        board = self.use(p, "NoticeBoard")
        self.assertEqual(len(board), 1)
        self.assertIn("compare the maintenance ledger", board[0])
        self.assertIn("optional", board[0])
        self.assertEqual(self.use(p, "NoticeBoard"), board)
        stove = self.use(p, "Stove")
        self.assertEqual(len(stove), 1)
        self.assertIn("not carrying a maintenance ledger", stove[0])
        self.assertIn("optional", stove[0])
        self.assertNotEqual(stove, board)

    def test_the_peaceful_dispatch_route_is_untouched_by_asking(self):
        p = Person(self)
        self.use(p, "NoticeBoard")
        self.use(p, "Stove")
        p.press("Dispatch", events=["take_dispatch"])
        p.to_town()
        p.hand_over("DebriefMissed")
        self.assertIn(50, p.s.quests["TLM_MQ01"].done)

    def test_once_the_evidence_stage_is_reached_the_real_choice_replaces_the_cue(self):
        p = Person(self)
        p.press("Ledger", events=["take_ledger"])
        stove = p.s.quests["TLM_SQ01"].done
        self.assertIn(10, stove)
        p.s.answers = {MSG.replace("A1_", "") + "BurnLedger": [1]}      # "Keep it"
        before = len(p.s.message_boxes)
        p.s.walk_to(REF + "Stove")
        p.s.press_activate(REF + "Stove")
        p.pause()
        shown = p.s.message_boxes[before:]
        self.assertEqual([b for b in shown if "not carrying" in b], [])
        self.assertNotIn(46, p.s.quests["TLM_SQ01"].done, "Keep it burns nothing")
        board = self.use(p, "NoticeBoard")      # stage 20 still not reached: still only the cue
        self.assertEqual(len(board), 1)
        self.assertIn("compare", board[0])


if __name__ == "__main__":
    unittest.main()
