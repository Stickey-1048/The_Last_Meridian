"""Game.FadeOutGame on the stand-in engine.

NOTHING IS DRAWN. The stand-in has no screen, no camera and no clock of the game's: it writes down
each call of FadeOutGame, in order, with who made it, when, and what was asked. These tests are
about those calls. None of them says the screen went black, came back, or how long either took in
Fallout 4. The declaration is in tools/papyrus_natives.json from the SDK (Game.psc:25):

    Function FadeOutGame(bool abFadingOut, bool abBlackFade, float afSecsBeforeFade,
                         float afFadeDuration, bool abStayFaded = false) native global
"""
import json
import tempfile
import unittest
from pathlib import Path

from sim import Session, SimError

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NATIVES = ROOT / "tools" / "papyrus_natives.json"
QUEST, OTHER = "TLM_FadeProbe", "TLM_FadeOther"

PROBE = """Scriptname TLM:FadeProbe extends Quest
int epoch = 0
bool fadeOwned = false
int finished = 0
int stale = 0

Function Plain(bool outwards, bool black, float before, float seconds)
 Game.FadeOutGame(outwards,black,before,seconds)
EndFunction

Function Held(bool outwards, bool black, float before, float seconds, bool stay)
 Game.FadeOutGame(outwards,black,before,seconds,stay)
EndFunction

Function WholeNumbers()
 Game.FadeOutGame(true,true,0,1)
EndFunction

Function ThingsForBools(Quest something, ObjectReference nothing)
 Game.FadeOutGame(something,nothing,0.0,0.5,1)
EndFunction

Function OutAndBack()
 {As Act1Walk.HelpFade is used: out, a wait of the script's own, back.}
 Game.FadeOutGame(true,true,0.0,0.25)
 Utility.Wait(0.3)
 Game.FadeOutGame(false,true,0.0,0.25)
 Utility.Wait(0.3)
EndFunction

Function Scene(float seconds)
 {As OpeningPrologue holds a fade: publish the owner, ask, wait, and only the owner ends it.}
 epoch += 1
 int generation = epoch
 fadeOwned = true
 Game.FadeOutGame(true,true,0.0,0.5,true)
 Utility.Wait(seconds)
 If generation != epoch
  stale += 1
  Return
 EndIf
 RestoreFade()
 finished += 1
EndFunction

Function Cancel()
 epoch += 1
 RestoreFade()
EndFunction

Function RestoreFade()
 If fadeOwned
  fadeOwned = false
  Game.FadeOutGame(false,true,0.0,0.5)
 EndIf
EndFunction

Function ForgetToRestore()
 fadeOwned = true
 Game.FadeOutGame(true,true,0.0,0.5,true)
EndFunction

Function TooFew()
 Game.FadeOutGame(true,true,0.0)
EndFunction

Function TooMany()
 Game.FadeOutGame(true,true,0.0,0.5,true,1)
EndFunction

Function ATextForATime()
 Game.FadeOutGame(true,true,"soon",0.5)
EndFunction

Function NothingForATime(ObjectReference nothing)
 Game.FadeOutGame(true,true,0.0,nothing)
EndFunction

Function ATruthForATime()
 Game.FadeOutGame(true,true,true,0.5)
EndFunction
"""


def quest(editor_id):
    return {"EditorId": editor_id, "Flags": ["StartGameEnabled"], "Stages": [], "Objectives": [], "Aliases": [],
            "Scripts": [{"Name": "TLM:FadeProbe", "Props": []}]}


class Probe:
    def __init__(self):
        folder = Path(tempfile.mkdtemp(prefix="tlm-fade-"))
        (folder / "FadeProbe.psc").write_text(PROBE)
        (folder / "plugin.json").write_text(json.dumps({"Records": [], "Messages": [], "Cells": [], "Npcs": [],
                                                        "Quests": [quest(QUEST), quest(OTHER)]}))
        s = Session(folder, folder / "plugin.json", None, NATIVES)
        s.enter_game()
        self.s = s
        self.inst = s.quests[QUEST].scripts[0]
        self.other = s.quests[OTHER].scripts[0]
        self.step()

    def step(self, seconds=1.0):
        self.s.run(self.s.now + seconds)

    def v(self, name, inst=None):
        return (inst or self.inst).vars[name.lower()]

    def call(self, function, *args, inst=None):
        inst = inst or self.inst
        self.s.spawn(self.s.call(inst, inst.script.functions[function.lower()], list(args)), function)
        self.step(0.1)

    def asked(self):
        """(out, black, wait, duration, stay) of every call, in order."""
        return [(c["out"], c["black"], c["wait"], c["duration"], c["stay"]) for c in self.s.fade_calls]


class WhatIsAsked(unittest.TestCase):
    def test_nothing_is_asked_until_a_script_asks(self):
        p = Probe()
        self.assertEqual((p.s.fade_calls, p.s.fade_last_asked(), p.s.fade_left_held()), ([], None, False))

    def test_a_call_is_written_down_as_it_was_made(self):
        p = Probe()
        for args in ((True, True, 0.0, 0.25), (False, True, 0.0, 0.25), (True, False, 1.5, 2.0), (False, False, 0.0, 0.0)):
            with self.subTest(args):
                p.call("Plain", *args)
                self.assertEqual(p.asked()[-1], args + (False,))      # abStayFaded = false when it is left out
                self.assertEqual(p.s.fade_last_asked()["by"], "TLM:FadeProbe")

    def test_the_fifth_argument_is_kept_when_it_is_given(self):
        p = Probe()
        p.call("Held", True, True, 0.0, 0.5, True)
        p.call("Held", True, True, 0.0, 0.5, False)
        p.call("Held", False, True, 0.0, 0.5, True)                   # asked as written, whatever it would mean
        self.assertEqual([a[4] for a in p.asked()], [True, False, True])
        self.assertEqual([a[0] for a in p.asked()], [True, True, False])

    def test_values_go_into_the_slots_as_papyrus_puts_them(self):
        p = Probe()
        p.call("WholeNumbers")                                        # ints where floats are declared
        self.assertEqual(p.asked()[-1], (True, True, 0.0, 1.0, False))
        self.assertEqual([type(x) for x in p.asked()[-1]], [bool, bool, float, float, bool])
        p.call("ThingsForBools", p.s.quests[QUEST], None)             # an object, None and a one where bools are declared
        self.assertEqual(p.asked()[-1], (True, False, 0.0, 0.5, True))
        self.assertEqual([type(x) for x in p.asked()[-1]], [bool, bool, float, float, bool])

    def test_calls_are_kept_in_the_order_and_at_the_time_they_were_made(self):
        p = Probe()
        start = p.s.now
        p.call("OutAndBack")
        p.step(1.0)
        self.assertEqual(p.asked(), [(True, True, 0.0, 0.25, False), (False, True, 0.0, 0.25, False)])
        first, second = p.s.fade_calls
        self.assertAlmostEqual(first["at"], start, places=6)
        self.assertAlmostEqual(second["at"] - first["at"], 0.3, places=6)   # the script's own wait, not the fade's length

    def test_the_call_comes_back_at_once_whatever_times_it_names(self):
        """[assumed] in sim.py. The stand-in waits for nothing: no fade has a length here."""
        p = Probe()
        start = p.s.now
        p.call("Plain", True, True, 30.0, 60.0)
        p.call("Plain", False, True, 0.0, 0.0)
        self.assertEqual(len(p.s.fade_calls), 2)
        self.assertLess(p.s.fade_calls[1]["at"] - start, 1.0)

    def test_who_asked_is_kept(self):
        p = Probe()
        p.call("Plain", True, True, 0.0, 0.25)
        p.call("Plain", False, True, 0.0, 0.25, inst=p.other)
        self.assertEqual([c["by"] for c in p.s.fade_calls], ["TLM:FadeProbe", "TLM:FadeProbe"])
        self.assertEqual(len(p.s.fade_calls), 2)                      # one list for the session: there is one screen


class AHeldFade(unittest.TestCase):
    def test_held_means_the_last_call_asked_to_fade_out_and_stay(self):
        p = Probe()
        for args, held in (((True, True, 0.0, 0.5, True), True), ((True, True, 0.0, 0.5, False), False),
                           ((True, True, 0.0, 0.5, True), True), ((False, True, 0.0, 0.5, False), False),
                           ((False, True, 0.0, 0.5, True), False)):
            with self.subTest(args):
                p.call("Held", *args)
                self.assertIs(p.s.fade_left_held(), held)

    def test_a_scene_that_finishes_asks_for_the_fade_to_end_once(self):
        p = Probe()
        p.call("Scene", 2.0)
        self.assertEqual((p.s.fade_left_held(), p.v("fadeOwned")), (True, True))
        p.step(3.0)
        self.assertEqual(p.asked(), [(True, True, 0.0, 0.5, True), (False, True, 0.0, 0.5, False)])
        self.assertEqual((p.s.fade_left_held(), p.v("fadeOwned"), p.v("finished"), p.v("stale")), (False, False, 1, 0))

    def test_a_cancelled_scene_cleans_up_and_its_stale_owner_asks_nothing_more(self):
        p = Probe()
        p.call("Scene", 5.0)
        p.step(1.0)
        p.call("Cancel")
        self.assertEqual(p.asked(), [(True, True, 0.0, 0.5, True), (False, True, 0.0, 0.5, False)])
        self.assertIs(p.s.fade_left_held(), False)
        p.step(6.0)                                                   # the first comes back and finds it is not the owner
        self.assertEqual((len(p.s.fade_calls), p.v("stale"), p.v("finished")), (2, 1, 0))
        p.call("Cancel")                                              # nothing owned: nothing asked
        self.assertEqual(len(p.s.fade_calls), 2)

    def test_a_stale_owner_does_not_end_its_successors_fade(self):
        p = Probe()
        p.call("Scene", 5.0)
        p.step(1.0)
        p.call("Cancel")
        p.call("Scene", 5.0)                                          # a second, while the first still waits
        self.assertIs(p.s.fade_left_held(), True)
        p.step(4.0)                                                   # the first comes back, stale
        self.assertEqual((p.v("stale"), p.s.fade_left_held(), len(p.s.fade_calls)), (1, True, 3))
        p.step(2.0)                                                   # the second ends its own
        self.assertEqual((p.v("finished"), p.s.fade_left_held()), (1, False))
        self.assertEqual([a[0] for a in p.asked()], [True, False, True, False])

    def test_a_script_that_never_asks_for_the_fade_to_end_is_seen(self):
        """What a test of a real script asserts on: the calls say a held fade was left."""
        p = Probe()
        p.call("ForgetToRestore")
        p.step(600.0)
        self.assertIs(p.s.fade_left_held(), True)                     # no time passing ends it here
        self.assertEqual(len(p.s.fade_calls), 1)

    def test_one_scripts_owner_flag_is_not_anothers(self):
        p = Probe()
        p.call("ForgetToRestore")
        p.call("Cancel", inst=p.other)                                # the other owns nothing and asks nothing
        self.assertEqual((len(p.s.fade_calls), p.s.fade_left_held(), p.v("fadeOwned"), p.v("fadeOwned", p.other)), (1, True, True, False))
        p.call("Cancel")
        self.assertEqual((len(p.s.fade_calls), p.s.fade_left_held()), (2, False))


class WhatIsNotAnswered(unittest.TestCase):
    def refused(self, function, *args):
        p = Probe()
        with self.assertRaises(SimError) as stopped:
            p.call(function, *args)
        self.assertEqual(p.s.fade_calls, [])                          # nothing is written down for a call that was not answered
        return str(stopped.exception)

    def test_too_few_and_too_many_arguments(self):
        self.assertIn("FadeOutGame() called with 3 argument(s)", self.refused("TooFew"))
        self.assertIn("FadeOutGame() called with 6 argument(s)", self.refused("TooMany"))

    def test_a_time_that_is_no_number(self):
        self.assertIn("afSecsBeforeFade is 'soon', which is no number", self.refused("ATextForATime"))
        self.assertIn("afFadeDuration is None, which is no number", self.refused("NothingForATime", None))
        self.assertIn("afSecsBeforeFade is True, which is no number", self.refused("ATruthForATime"))

    def test_a_time_the_game_has_not_been_seen_with(self):
        for before, seconds, named in ((-0.1, 0.5, "afSecsBeforeFade"), (0.0, -1.0, "afFadeDuration"),
                                       (float("inf"), 0.5, "afSecsBeforeFade"), (0.0, float("nan"), "afFadeDuration")):
            with self.subTest(before=before, seconds=seconds):
                said = self.refused("Plain", True, True, before, seconds)
                self.assertIn("Game.FadeOutGame: %s is" % named, said)
                self.assertIn("what the game does with it has not been seen", said)


if __name__ == "__main__":
    unittest.main(verbosity=2)
