"""The Dunmore hold-up menu and the script that reads it, as a pair
(dunmore_pairing.py).

Three things are tested: that the rule is the builder's own
(tools/WorldSliceBuilder/DunmoreSafeChoices.cs) and is refused when it cannot
be read or its demands are not met; that a menu and a script that do not agree
are refused before anybody plays; and that on the paired menu each of the five
buttons does what its label says, the peaceful leave and the risk of combat
above all.

NONE OF THIS HAS BEEN SEEN IN THE GAME, and the copy played on here is not the
world-slice builder's output. A pass means the builder's source, the base
description and the current script agree with each other.
"""
import copy
import hashlib
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import dunmore_pairing as pairing
from dunmore_pairing import PairingError
from sim import SimError
from test_act1 import MSG, REF, Person, need_act1_build
from test_sim import PLUGIN, ROOT, SCRIPTS

HOLD = MSG + "DunmoreHold"
# The five labels in the order the current script reads them: written out
# here, as tools/DunmoreSafeChoices/check_world050.py writes them out for the
# built file, so that a change to the builder's source shows as a failure.
LABELS = ["[Call for help] Sheriff! Over here!", "[Leave the caravan] I'm walking away.", "What kind of share?",
          "[Risk combat] Pritchard hangs road-takers. Leave.", "[Fight] Let them go."]
OLD = ["[Risk combat] Pritchard hangs road-takers. Leave.", "[Fight] Let them go.", "What kind of share?",
       "[Leave] I'm walking away.", "[Call for help] Sheriff! Over here!"]
CAPTION = 'Reese Dunmore: "Fenwick\'s wagon stays. You can keep walking. Reach for a gun and this gets ugly."'
ROADS = {"help": 0, "leave": 1, "share": 2, "risk": 3, "fight": 4}
NO_COIN = 99


def base():
    return json.loads(PLUGIN.read_text())


def paired():
    data = base()
    pairing.apply(data)
    return data


def scripts_with(*changes):
    """The scripts folder with pieces of Act1Walk.psc changed, each found once."""
    folder = Path(tempfile.mkdtemp(prefix="tlm-dunmore-scripts-"))
    for f in SCRIPTS.glob("*.psc"):
        shutil.copy(f, folder / f.name)
    text = (folder / "Act1Walk.psc").read_text()
    for old, new in changes:
        if text.count(old) != 1:
            raise AssertionError("%r is in Act1Walk.psc %d times" % (old, text.count(old)))
        text = text.replace(old, new)
    (folder / "Act1Walk.psc").write_text(text)
    return folder


def source_with(old, new):
    folder = Path(tempfile.mkdtemp(prefix="tlm-dunmore-source-"))
    text = pairing.REORDER_SOURCE.read_text()
    if text.count(old) != 1:
        raise AssertionError("%r is in the builder's source %d times" % (old, text.count(old)))
    (folder / pairing.REORDER_SOURCE.name).write_text(text.replace(old, new))
    return folder / pairing.REORDER_SOURCE.name


class TheBuildersRule(unittest.TestCase):
    def test_it_is_read_out_of_the_builders_source(self):
        rule = pairing.canonical()
        self.assertEqual(rule["old"], OLD)
        self.assertEqual(rule["order"], [4, 3, 2, 0, 1])
        self.assertEqual(rule["renamed"], (3, "[Leave the caravan] I'm walking away."))
        self.assertEqual(rule["labels"], LABELS)
        self.assertEqual(rule["caption"], CAPTION)

    def test_the_source_refresh_check_demands_the_same_order(self):
        # tools/SourceRefresh/verify_refresh.py is the stack's own statement of the coupling.
        text = (ROOT / "tools" / "SourceRefresh" / "verify_refresh.py").read_text()
        self.assertIn("'int[] order={4,3,2,0,1}'", text)
        self.assertIn("0help/1leave/2share/3risk/4fight", text)

    def test_the_voiced_caption_is_the_one_the_reorder_demands(self):
        self.assertEqual(pairing.voiced_caption(), CAPTION)

    def test_a_source_it_cannot_read_exactly_is_refused(self):
        for old, new in (("int[] order={4,3,2,0,1};", "int[] order=NewOrder();"),
                         ("int[] order={4,3,2,0,1};", "int[] order={4,3,2,0,0};"),
                         ("int[] order={4,3,2,0,1};", "int[] order={4,3,2,0,1};int[] order={0,1,2,3,4};"),
                         ("0x849)", "0x874)"),
                         ('buttons[3].Text="[Leave the caravan] I\'m walking away.";', ""),
                         ('"What kind of share?",', "")):
            with self.subTest(old=old, new=new), self.assertRaises(PairingError):
                pairing.canonical(source_with(old, new))

    def test_another_order_in_the_source_gives_another_menu(self):
        # The rule is the source's, not a list kept here: a source that says otherwise is followed, and
        # then the script is found not to agree with it.
        rule = pairing.canonical(source_with("int[] order={4,3,2,0,1};", "int[] order={3,4,2,0,1};"))
        data = base()
        pairing.apply(data, rule)
        self.assertEqual(pairing.labels(data)[:2], [LABELS[1], LABELS[0]])
        with self.assertRaises(PairingError) as refused:
            pairing.contract(data, SCRIPTS)
        self.assertIn("button 0 reads \"[Leave the caravan] I'm walking away.\" and TalkDunmore takes answer 0 as 'help'",
                      str(refused.exception))


class TheCopy(unittest.TestCase):
    def setUp(self):
        need_act1_build(self)

    def test_the_base_description_has_the_old_order(self):
        # What the stand-in is given: the base plugin's menu (tools/PluginBuilder/SpecAct1.cs).
        self.assertEqual(pairing.labels(base()), OLD)

    def test_five_labels_in_the_new_order_and_nothing_else_changed(self):
        before, data = base(), base()
        message = pairing.apply(data)
        self.assertEqual([b["Text"] for b in message["Buttons"]], LABELS)
        self.assertTrue(all(b["Conditions"] == [] for b in message["Buttons"]))
        self.assertEqual(message["Text"], CAPTION)
        # Put the one message back and the description is the base again.
        was = pairing.hold_message(before)
        self.assertEqual({k: v for k, v in message.items() if k not in ("Text", "Buttons")},
                         {k: v for k, v in was.items() if k not in ("Text", "Buttons")})
        message["Text"], message["Buttons"] = was["Text"], was["Buttons"]
        self.assertEqual(data, before)

    def test_each_button_keeps_its_own_words_but_for_the_one_renamed(self):
        data = paired()
        new = pairing.labels(data)
        for place, old_place in enumerate([4, 3, 2, 0, 1]):
            if old_place == 3:
                self.assertEqual((OLD[old_place], new[place]),
                                 ("[Leave] I'm walking away.", "[Leave the caravan] I'm walking away."))
            else:
                self.assertEqual(new[place], OLD[old_place])

    def test_the_base_file_is_not_written(self):
        digest = hashlib.sha256(PLUGIN.read_bytes()).hexdigest()
        plugin, vanilla, roads = pairing.paired_plugin(PLUGIN, SCRIPTS)
        self.assertEqual(hashlib.sha256(PLUGIN.read_bytes()).hexdigest(), digest)
        self.assertNotEqual(plugin.resolve(), PLUGIN.resolve())
        self.assertEqual(pairing.labels(json.loads(plugin.read_text())), LABELS)
        self.assertEqual(pairing.labels(base()), OLD)
        self.assertEqual(roads, ROADS)

    def test_a_description_that_does_not_meet_the_builders_demands_is_refused_unchanged(self):
        def twice(d):
            pairing.apply(d)

        def other_words(d):
            pairing.hold_message(d)["Buttons"][3]["Text"] = "[Leave] I am walking away."

        def four(d):
            del pairing.hold_message(d)["Buttons"][4]

        def conditional(d):
            pairing.hold_message(d)["Buttons"][3]["Conditions"] = [{"Function": "GetStageDone"}]

        def other_order(d):
            b = pairing.hold_message(d)["Buttons"]
            b[0], b[1] = b[1], b[0]

        def gone(d):
            d["Messages"] = [m for m in d["Messages"] if m["EditorId"] != HOLD]

        def elsewhere(d):
            pairing.hold_message(d)["FormKey"] = "000874:TheLastMeridian.esp"

        def no_box(d):
            pairing.hold_message(d)["Box"] = False

        for change in (twice, other_words, four, conditional, other_order, gone, elsewhere, no_box):
            with self.subTest(change=change.__name__):
                data = base()
                change(data)
                held = copy.deepcopy(data)
                with self.assertRaises(PairingError):
                    pairing.apply(data)
                self.assertEqual(data, held)

    def test_a_caption_the_reorder_does_not_demand_is_refused(self):
        data = base()
        held = copy.deepcopy(data)
        with self.assertRaises(PairingError):
            pairing.apply(data, caption='Reese Dunmore: "Keep walking. Or stay and pick up a share."')
        self.assertEqual(data, held)


class ThePairing(unittest.TestCase):
    def setUp(self):
        need_act1_build(self)

    def test_the_script_reads_five_answers_as_five_roads(self):
        self.assertEqual(pairing.script_actions(SCRIPTS), {0: "help", 1: "leave", 2: "share", 3: "risk", 4: "fight"})

    def test_the_paired_menu_and_the_current_script_agree_button_by_button(self):
        self.assertEqual(pairing.contract(paired(), SCRIPTS), ROADS)
        for road, place in ROADS.items():
            self.assertEqual(pairing.LABEL_ACTION[LABELS[place]], road)

    def test_the_base_menu_and_the_current_script_are_refused(self):
        with self.assertRaises(PairingError) as refused:
            pairing.contract(base(), SCRIPTS)
        self.assertIn("are not a pair", str(refused.exception))
        # The one that would mislead a player most: the old menu's peaceful leave is, to this script, the risk of combat.
        does = pairing.script_actions(SCRIPTS)
        self.assertEqual((OLD[3], does[3]), ("[Leave] I'm walking away.", "risk"))
        self.assertEqual((OLD[0], does[0]), ("[Risk combat] Pritchard hangs road-takers. Leave.", "help"))
        self.assertEqual((OLD[1], does[1]), ("[Fight] Let them go.", "leave"))

    def old_order_scripts(self):
        return scripts_with(("\tIf answer == 3\n", "\tIf answer == 0\n"), ("\tElseIf answer == 4\n", "\tElseIf answer == 1\n"),
                            ("\tElseIf answer == 0\n\t\tCallSheriffHelp()", "\tElseIf answer == 4\n\t\tCallSheriffHelp()"),
                            (" ElseIf answer == 1 && HelpRoad()", " ElseIf answer == 3 && HelpRoad()"))

    def test_the_paired_menu_and_a_script_in_the_old_order_are_refused(self):
        old = self.old_order_scripts()
        self.assertEqual(pairing.script_actions(old), {0: "risk", 1: "fight", 2: "share", 3: "leave", 4: "help"})
        with self.assertRaises(PairingError):
            pairing.contract(paired(), old)
        # And that script with the base menu is a pair: the refusal is of the mismatch, not of the old order.
        self.assertEqual(pairing.contract(base(), old), {"risk": 0, "fight": 1, "share": 2, "leave": 3, "help": 4})

    def test_a_branch_that_is_not_plainly_one_road_is_refused(self):
        for changes in (
                # the leave that starts a fight
                ((" ElseIf answer == 1 && HelpRoad().SheriffHelpPending\n  HelpRoad().EndSheriffHelp()\n",
                  " ElseIf answer == 1 && HelpRoad().SheriffHelpPending\n  HelpRoad().EndSheriffHelp()\n  TLM_MQ01.SetStage(37)\n"),),
                # the call for help that also sets a stage
                (("\tElseIf answer == 0\n\t\tCallSheriffHelp()\n", "\tElseIf answer == 0\n\t\tCallSheriffHelp()\n\t\tTLM_MQ01.SetStage(31)\n"),),
                # the fight that flips a coin
                (("\tElseIf answer == 4\n\t\t; \"[Fight] Let them go.\"\n", "\tElseIf answer == 4\n\t\tCoin()\n"),),
                # an answer nobody reads
                (("\tElseIf answer == 4\n", "\tElseIf answer == 5\n"),),
                # one answer read twice
                (("\tElseIf answer == 4\n", "\tElseIf answer == 2\n"),)):
            with self.subTest(changes=changes), self.assertRaises(PairingError):
                pairing.script_actions(scripts_with(*changes))

    def test_a_label_that_is_none_of_the_five_is_refused(self):
        data = paired()
        pairing.hold_message(data)["Buttons"][1]["Text"] = "[Leave] Shoot first."
        with self.assertRaises(PairingError) as refused:
            pairing.contract(data, SCRIPTS)
        self.assertIn("is not a label of the hold-up menu", str(refused.exception))

    def test_the_person_is_refused_before_playing_on_a_pair_that_is_not_one(self):
        with self.assertRaises(PairingError):
            Person(self, scripts=self.old_order_scripts())
        # A description already in the new order is not the base the rule demands.
        plugin, vanilla, _ = pairing.paired_plugin(PLUGIN, SCRIPTS)
        with patch("test_act1.PLUGIN", plugin), self.assertRaises(PairingError):
            Person(self)

    def test_no_module_here_answers_the_hold_up_by_number(self):
        # Every caller of the shared person (test_departure, test_guide, test_death_ack, test_mercy_briefing,
        # test_greenwater, test_red_hollow, greenwater_player, night_mail_player) answers by road or not at all.
        found = []
        for source in sorted(Path(__file__).parent.glob("*.py")):
            for number, line in enumerate(source.read_text().splitlines(), 1):
                if re.search(r"DunmoreHold['\"]\s*:\s*\[\s*\d", line):
                    found.append("%s:%d" % (source.name, number))
        self.assertEqual(found, [])

    def test_the_person_plays_on_the_paired_menu_and_answers_by_road_only(self):
        p = Person(self)
        self.assertEqual([b["Text"] for b in p.s.forms[HOLD].buttons], LABELS)
        self.assertEqual(p.hold, ROADS)
        p.to_the_ambush()
        for not_a_road in (3, "Leave", "walk away"):
            before = len(p.s.messages_shown)
            with self.subTest(answer=not_a_road), self.assertRaises(PairingError):
                p.press("Dunmore", {"DunmoreHold": [not_a_road]})
            self.assertEqual(len(p.s.messages_shown), before)
        self.assertEqual([m for m, _ in p.s.boxes_answered if m == HOLD], [])


class TheFiveRoads(unittest.TestCase):
    """Each label pressed on the paired menu, and what then is so. Where no
    coin may be flipped the test sets one that is no coin (NO_COIN): the
    stand-in stops a script that asks Utility.RandomInt for a number outside
    what it asked for."""

    def setUp(self):
        need_act1_build(self)

    def at_the_wagon(self, coin=NO_COIN):
        p = Person(self, coin=coin)
        p.to_the_ambush()
        return p

    def pressed(self, p, road):
        """The label of the button the person's last hold-up answer pressed."""
        answered = [b for m, b in p.s.boxes_answered if m == HOLD]
        self.assertEqual(answered[-1], ROADS[road])
        return p.s.forms[HOLD].buttons[answered[-1]]["Text"]

    def test_leave_is_peaceful(self):
        p = self.at_the_wagon()
        said = p.press("Dunmore", {"DunmoreHold": ["leave"]}, ["dunmore_talk", "walk_away_from_dunmore"])
        self.assertEqual(self.pressed(p, "leave"), "[Leave the caravan] I'm walking away.")
        self.assertEqual(said, ["DunmoreHold"])
        self.assertFalse(p.s.player_in_combat())
        done = p.s.quests["TLM_MQ01"].done
        self.assertIn(30, done)
        for stage in (31, 33, 37):
            self.assertNotIn(stage, done)
        self.assertEqual(p.g("TLM_G_CaravanOutcome"), 0)
        self.assertEqual(p.has(p.caps), 0)
        self.assertNotIn("DunmoreTurns", p.shown())
        self.assertNotIn("SheriffWarning", p.shown())
        self.assertEqual(p.s.fade_calls, [])
        self.assertFalse(p.s.placed[REF + "Dunmore"].dead)

    def test_risk_combat_and_he_breaks(self):
        p = self.at_the_wagon(coin=1)
        said = p.press("Dunmore", {"DunmoreHold": ["risk"], "DunmoreBreaks": [0]}, ["dunmore_speech_success"])
        self.assertEqual(self.pressed(p, "risk"), "[Risk combat] Pritchard hangs road-takers. Leave.")
        self.assertEqual(said, ["DunmoreHold", "DunmoreBreaks"])
        self.assertIn(31, p.s.quests["TLM_MQ01"].done)
        self.assertNotIn(37, p.s.quests["TLM_MQ01"].done)
        self.assertFalse(p.s.player_in_combat())
        self.assertEqual(p.g("TLM_G_CaravanOutcome"), 1)

    def test_risk_combat_and_he_turns(self):
        p = self.at_the_wagon(coin=0)
        said = p.press("Dunmore", {"DunmoreHold": ["risk"], "DunmoreTurns": [0]}, ["dunmore_speech_fail"])
        self.assertEqual(self.pressed(p, "risk"), "[Risk combat] Pritchard hangs road-takers. Leave.")
        self.assertEqual(said, ["DunmoreHold", "DunmoreTurns"])
        self.assertIn(37, p.s.quests["TLM_MQ01"].done)
        self.assertNotIn(31, p.s.quests["TLM_MQ01"].done)
        self.assertTrue(p.s.player_in_combat())

    def test_risk_combat_flips_the_coin_and_leave_does_not(self):
        # The same person at the same wagon with a coin that is no coin: the leave goes through, the risk is stopped at the flip.
        self.test_leave_is_peaceful()
        p = self.at_the_wagon()
        p.s.answers = {HOLD: [p.hold["risk"]]}
        p.s.walk_to(REF + "Dunmore")
        with self.assertRaises(SimError) as stopped:
            p.s.press_activate(REF + "Dunmore")
            p.pause()
        self.assertIn("RandomInt", str(stopped.exception))

    def test_fight_is_a_fight_and_no_coin(self):
        p = self.at_the_wagon()
        said = p.press("Dunmore", {"DunmoreHold": ["fight"], "DunmoreTurns": [0]}, ["attack_cutter"])
        self.assertEqual(self.pressed(p, "fight"), "[Fight] Let them go.")
        self.assertEqual(said, ["DunmoreHold", "DunmoreTurns"])
        self.assertIn(37, p.s.quests["TLM_MQ01"].done)
        self.assertTrue(p.s.player_in_combat())

    def test_share_taken(self):
        p = self.at_the_wagon()
        said = p.press("Dunmore", {"DunmoreHold": ["share"], "DunmoreShare": [0], "DunmoreDeal": [0]}, ["dunmore_deal"])
        self.assertEqual(self.pressed(p, "share"), "What kind of share?")
        self.assertEqual(said, ["DunmoreHold", "DunmoreShare", "DunmoreDeal"])
        self.assertIn(33, p.s.quests["TLM_MQ01"].done)
        self.assertFalse(p.s.player_in_combat())

    def test_share_asked_about_and_turned_down(self):
        p = self.at_the_wagon()
        said = p.press("Dunmore", {"DunmoreHold": ["share"], "DunmoreShare": [1]}, ["dunmore_refuse"])
        self.assertEqual(said, ["DunmoreHold", "DunmoreShare"])
        for stage in (31, 33, 37):
            self.assertNotIn(stage, p.s.quests["TLM_MQ01"].done)
        self.assertFalse(p.s.player_in_combat())
        self.assertEqual(p.has(p.caps), 0)

    def test_call_for_help_brings_the_sheriffs_warning(self):
        # The logic model has no event for this road, so the person's step is taken by hand and the
        # model is not asked. The warning is a page of one button, read here before it is answered.
        p = self.at_the_wagon()
        warning = p.s.forms[MSG + "SheriffWarning"]
        self.assertEqual([b["Text"] for b in warning.buttons], ["Continue"])
        p.s.answers = {HOLD: [p.hold["help"]], MSG + "SheriffWarning": [0]}
        before = len(p.s.boxes_answered)
        p.s.walk_to(REF + "Dunmore")
        p.s.press_activate(REF + "Dunmore")
        p.pause()
        self.assertEqual(self.pressed(p, "help"), "[Call for help] Sheriff! Over here!")
        self.assertEqual(p.s.boxes_answered[before:], [(HOLD, 0), (MSG + "SheriffWarning", 0)])
        self.assertEqual(p.s.answers, {HOLD: [], MSG + "SheriffWarning": []})
        self.assertFalse(p.s.player_in_combat())
        self.assertNotIn(37, p.s.quests["TLM_MQ01"].done)
        self.assertNotIn("DunmoreTurns", p.shown())
        # Every fade asked for was asked back (the calls only; nothing is drawn).
        asked = [c["out"] for c in p.s.fade_calls]
        self.assertTrue(asked and asked == [True, False] * (len(asked) // 2))
        self.assertFalse(p.s.fade_left_held())

    def test_no_road_shares_a_button(self):
        self.assertEqual(sorted(ROADS.values()), [0, 1, 2, 3, 4])
        self.assertEqual(Person(self).hold, ROADS)


if __name__ == "__main__":
    unittest.main(verbosity=2)
