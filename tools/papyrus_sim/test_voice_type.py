"""Actor.SetOverrideVoiceType and ObjectReference.GetVoiceType on the stand-in engine.

NOBODY SPEAKS HERE. The stand-in has no voice files and no lines; a voice type is a record an
actor is said to have. These tests say what the stand-in does with that, not what Fallout 4 does,
and nothing here is evidence of what anybody sounds like in the game or of a voice having been
kept there. Both declarations are in tools/papyrus_natives.json from the SDK (Actor.psc:723,
ObjectReference.psc:516); what they answer is marked [assumed] in sim.py.

In particular: that GetVoiceType answers an override once one is set is exactly what the project's
own script checks in the game ("Pritchard voice override did not read back"). The stand-in
assumes it does. A pass here is not that read-back.
"""
import json
import os
import tempfile
import unittest
from pathlib import Path

import sim
from sim import Session, SimError

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCRIPTS = ROOT / "scripts" / "Source" / "User" / "TLM"
NATIVES = ROOT / "tools" / "papyrus_natives.json"
BUILD = Path(os.environ.get("TLM_SIM_BUILD", ROOT / "build" / "sim"))
PLUGIN = BUILD / "TheLastMeridian.json"
VANILLA = BUILD / "TheLastMeridian.vanilla.json"
QUEST = "TLM_VoiceProbe"
A, B, C = "000A01:Fallout4.esm", "000A02:Fallout4.esm", "000A03:Fallout4.esm"

PROBE = """Scriptname TLM:VoiceProbe extends Quest
VoiceType Property First Auto Const
VoiceType Property Second Auto Const
VoiceType Property Wrong Auto Const
VoiceType Property Unfilled Auto Const
VoiceType got
bool readBack = false
int kept = 0
int missed = 0

Function Read(ObjectReference who)
 got = who.GetVoiceType()
EndFunction

Function Give(Actor who, VoiceType which)
 who.SetOverrideVoiceType(which)
EndFunction

Function GiveFirst(Actor who)
 who.SetOverrideVoiceType(First)
EndFunction

Function GiveSecond(Actor who)
 who.SetOverrideVoiceType(Second)
EndFunction

Function TakeAway(Actor who)
 who.SetOverrideVoiceType(None)
EndFunction

Function Keep(Actor who, VoiceType which)
 {As Act1Walk.PreservePritchardVoice: guard, set, read back.}
 If who && which
  who.SetOverrideVoiceType(which)
  If who.GetVoiceType() != which
   missed += 1
  Else
   kept += 1
  EndIf
 EndIf
EndFunction

Function KeepWrong(Actor who)
 Keep(who,Wrong)
EndFunction

Function KeepUnfilled(Actor who)
 Keep(who,Unfilled)
EndFunction

Function GiveARecord(Actor who, Form what)
 who.SetOverrideVoiceType(what as VoiceType)
EndFunction
"""

VOICES = [{"EditorId": "VoiceOne", "FormKey": A, "Kind": "VoiceType"},
          {"EditorId": "VoiceTwo", "FormKey": B, "Kind": "VoiceType"},
          {"EditorId": "VoiceBase", "FormKey": C, "Kind": "VoiceType"},
          {"EditorId": "NotAVoice", "FormKey": "000A09:Fallout4.esm", "Kind": "Static"}]


def obj(name, target):
    return {"Name": name, "Kind": "object", "Target": target, "Alias": None, "Value": None}


def npc(editor_id, **voice):
    return dict({"EditorId": editor_id, "FormKey": "000F00:Probe.esp", "Name": editor_id}, **voice)


def plugin(props, npcs):
    return {"Records": [{"Type": "Npc", "EditorId": n["EditorId"], "FormKey": n["FormKey"], "Name": n["Name"]} for n in npcs]
            + [{"Type": "MiscItem", "EditorId": "TLM_MISC_Thing", "FormKey": "000F10:Probe.esp", "Name": "A thing"}],
            "Messages": [], "Cells": [], "Npcs": npcs, "Quests": [{
                "EditorId": QUEST, "Flags": ["StartGameEnabled"], "Stages": [], "Objectives": [], "Aliases": [],
                "Scripts": [{"Name": "TLM:VoiceProbe", "Props": props}]}]}


GOOD = [obj("First", A), obj("Second", B)]
NPCS = [npc("TLM_NPC_WithBase", Voice=C), npc("TLM_NPC_NoVoice", Voice=None), npc("TLM_NPC_NotSaid"),
        npc("TLM_NPC_BadVoice", Voice="000A09:Fallout4.esm")]


class Probe:
    def __init__(self, props=GOOD, npcs=NPCS):
        folder = Path(tempfile.mkdtemp(prefix="tlm-voice-"))
        (folder / "VoiceProbe.psc").write_text(PROBE)
        (folder / "plugin.json").write_text(json.dumps(plugin(props, npcs)))
        (folder / "vanilla.json").write_text(json.dumps(VOICES))
        s = Session(folder, folder / "plugin.json", folder / "vanilla.json", NATIVES)
        s.enter_game()
        self.s = s
        self.inst = s.quests[QUEST].scripts[0]
        self.one, self.two, self.base = s.by_formkey[A], s.by_formkey[B], s.by_formkey[C]
        self.step()

    def step(self, seconds=1.0):
        self.s.run(self.s.now + seconds)

    def v(self, name):
        return self.inst.vars[name.lower()]

    def call(self, function, *args):
        self.s.spawn(self.s.call(self.inst, self.inst.script.functions[function.lower()], list(args)), function)
        self.step(0.1)

    def read(self, who):
        self.inst.vars["got"] = "not asked"
        self.call("Read", who)
        return self.v("got")

    def actor(self, base="TLM_NPC_WithBase"):
        return sim.Actor(self.s.forms[base])

    def errors(self):
        return [line for line in self.s.papyrus_log if line.startswith("error")]


class TheRecords(unittest.TestCase):
    def test_a_voice_type_of_the_games_is_a_voice_type(self):
        p = Probe()
        self.assertEqual([(type(v), v.kind, v.editor_id) for v in (p.one, p.two)],
                         [(sim.VoiceType, "VoiceType", "VoiceOne"), (sim.VoiceType, "VoiceType", "VoiceTwo")])
        self.assertIs(p.inst.props["first"], p.one)
        self.assertIs(p.inst.props["second"], p.two)
        self.assertIsNone(p.inst.props["unfilled"])
        self.assertEqual(type(p.s.by_formkey["000A09:Fallout4.esm"]), sim.Form)   # the other records as before
        self.assertEqual(p.errors(), [])

    def test_a_voice_property_filled_with_another_kind_of_record_is_none_and_said(self):
        for target in ("000A09:Fallout4.esm", "TLM_MISC_Thing", "TLM_NPC_WithBase", QUEST):
            with self.subTest(target):
                p = Probe(props=GOOD + [obj("Wrong", target)])
                self.assertIsNone(p.inst.props["wrong"])
                self.assertEqual(len(p.errors()), 1)
                self.assertIn("Property Wrong on script TLM:VoiceProbe cannot be bound", p.errors()[0])
                self.assertIs(p.inst.props["first"], p.one)           # the others are filled as they were
                who = p.actor()
                p.call("KeepWrong", who)                              # the script's guard keeps it from overriding with None
                self.assertEqual((who.voice_override, p.v("kept"), p.v("missed")), (None, 0, 0))

    def test_a_voice_type_the_description_does_not_hold_stops_the_session(self):
        with self.assertRaises(SimError) as stopped:
            Probe(props=GOOD + [obj("Wrong", "000AFF:Fallout4.esm")])
        self.assertIn("the plugin points at 000AFF:Fallout4.esm, which the stand-in does not have", str(stopped.exception))


class TheBaseVoice(unittest.TestCase):
    def test_without_an_override_it_is_the_voice_of_the_actors_record(self):
        p = Probe()
        self.assertIs(p.read(p.actor("TLM_NPC_WithBase")), p.base)
        self.assertIsNone(p.read(p.actor("TLM_NPC_NoVoice")))         # a record said to have none
        self.assertEqual(p.errors(), [])

    def test_a_record_whose_voice_is_not_said_is_not_answered(self):
        """The unknown stays unknown: not None, not a default, and no error a script could carry on from."""
        p = Probe()
        for name, who in (("an actor of the plugin's whose record's voice the description leaves out", p.actor("TLM_NPC_NotSaid")),
                          ("the player", p.s.player),
                          ("an actor of no record the description names", sim.Actor(sim.Form("Stranger", "Npc", has_model=True))),
                          ("an actor with no record at all", sim.Actor(None))):
            with self.subTest(name):
                with self.assertRaises(SimError) as stopped:
                    p.call("Read", who)
                self.assertIn("the description does not say which voice type its actor record has. Not answered", str(stopped.exception))

    def test_a_base_voice_that_is_not_a_voice_type_stops_the_session(self):
        p = Probe()
        with self.assertRaises(SimError) as stopped:
            p.call("Read", p.actor("TLM_NPC_BadVoice"))
        self.assertIn("which is not a voice type", str(stopped.exception))

    def test_only_an_actors_voice_is_modelled(self):
        p = Probe()
        thing = sim.ObjectReference(p.s.forms["TLM_MISC_Thing"])
        with self.assertRaises(SimError) as stopped:
            p.call("Read", thing)
        self.assertIn("only an actor's voice type is modelled", str(stopped.exception))

    def test_on_none_it_is_an_error_and_none(self):
        p = Probe()
        self.assertIsNone(p.read(None))
        self.assertEqual(p.s.calls_on_none, 1)
        self.assertIn("Cannot call GetVoiceType() on a None object", p.errors()[-1])


class TheOverride(unittest.TestCase):
    def test_an_override_is_read_back(self):
        p = Probe()
        who = p.actor()
        p.call("GiveFirst", who)
        self.assertIs(who.voice_override, p.one)
        self.assertIs(p.read(who), p.one)
        self.assertEqual(p.errors(), [])

    def test_it_is_the_actors_and_not_the_records(self):
        p = Probe()
        a, b = p.actor(), p.actor()                                   # two actors of one record
        p.call("GiveFirst", a)
        self.assertEqual((p.read(a), p.read(b)), (p.one, p.base))
        self.assertIsNone(b.voice_override)
        p.call("GiveSecond", b)
        self.assertEqual((p.read(a), p.read(b)), (p.one, p.two))
        p.call("TakeAway", a)
        self.assertEqual((p.read(a), p.read(b)), (p.base, p.two))
        self.assertIs(p.read(p.actor()), p.base)                      # a third, made later, has the record's

    def test_an_override_can_be_replaced_and_set_again(self):
        p = Probe()
        who = p.actor()
        for give, wanted in (("GiveFirst", p.one), ("GiveSecond", p.two), ("GiveSecond", p.two), ("GiveFirst", p.one), ("GiveFirst", p.one)):
            p.call(give, who)
            self.assertIs(p.read(who), wanted)

    def test_none_takes_the_override_away_and_the_records_voice_is_read_again(self):
        """[assumed] in sim.py."""
        p = Probe()
        who = p.actor()
        p.call("GiveFirst", who)
        p.call("TakeAway", who)
        self.assertEqual((who.voice_override, p.read(who)), (None, p.base))
        p.call("TakeAway", who)                                       # with none to take, nothing
        self.assertEqual((who.voice_override, p.read(who), p.errors()), (None, p.base, []))
        p.call("GiveSecond", who)                                     # and it can be given again
        self.assertIs(p.read(who), p.two)

    def test_an_override_equal_to_the_records_voice_is_still_an_override(self):
        p = Probe()
        who = p.actor()
        p.call("Give", who, p.base)
        self.assertEqual((who.voice_override, p.read(who)), (p.base, p.base))

    def test_an_override_answers_for_an_actor_whose_records_voice_is_not_known(self):
        """And taking it away makes the question unanswerable again, not answered with the last one."""
        p = Probe()
        for who in (p.actor("TLM_NPC_NotSaid"), p.s.player):
            with self.subTest(repr(who)):
                p.call("GiveFirst", who)
                self.assertIs(p.read(who), p.one)
                p.call("TakeAway", who)
                with self.assertRaises(SimError) as stopped:
                    p.call("Read", who)
                self.assertIn("Not answered", str(stopped.exception))

    def test_an_actor_with_no_voice_of_its_own_can_be_given_one_and_lose_it(self):
        p = Probe()
        who = p.actor("TLM_NPC_NoVoice")
        p.call("GiveSecond", who)
        self.assertIs(p.read(who), p.two)
        p.call("TakeAway", who)
        self.assertIsNone(p.read(who))

    def test_the_guarded_set_and_read_back_of_the_projects_script(self):
        p = Probe()
        who = p.actor()
        p.call("Keep", who, p.one)
        self.assertEqual((p.v("kept"), p.v("missed"), p.read(who)), (1, 0, p.one))
        p.call("Keep", who, p.one)                                    # again: the same, once more
        self.assertEqual((p.v("kept"), p.v("missed"), p.read(who)), (2, 0, p.one))
        p.call("Keep", None, p.one)                                   # nobody: the guard keeps off
        p.call("KeepUnfilled", who)                                   # no voice: the guard keeps off, and the override stays
        self.assertEqual((p.v("kept"), p.v("missed"), p.read(who), p.errors(), p.s.calls_on_none), (2, 0, p.one, [], 0))

    def test_what_is_not_a_voice_type_is_not_taken(self):
        p = Probe()
        who = p.actor()
        p.call("GiveFirst", who)
        p.call("GiveARecord", who, p.s.forms["TLM_MISC_Thing"])       # the cast fails: None, which takes the override away
        self.assertIsNone(who.voice_override)
        p.call("GiveFirst", who)
        with self.assertRaises(SimError) as stopped:                  # past the compiler, by hand: refused, not stored
            p.s.n_actor_setoverridevoicetype(who, None, p.s.forms["TLM_MISC_Thing"])
        self.assertIn("not a voice type", str(stopped.exception))
        self.assertIs(who.voice_override, p.one)

    def test_on_none_it_is_an_error(self):
        p = Probe()
        p.call("GiveFirst", None)
        self.assertEqual(p.s.calls_on_none, 1)
        self.assertIn("Cannot call SetOverrideVoiceType() on a None object", p.errors()[-1])


@unittest.skipUnless(PLUGIN.exists() and VANILLA.exists(), "no build of the plugin against the stand-in master (tools/run_checks.sh makes it)")
class TheRealPlugin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.described = json.loads(PLUGIN.read_text())
        cls.s = Session(SCRIPTS, PLUGIN, VANILLA, NATIVES)

    def test_the_voice_the_opening_keeps_is_a_voice_type_of_the_games(self):
        inst = [i for i in self.s.quests["TLM_A1"].scripts if i.script.name.lower() == "tlm:act1walk"][0]
        self.assertEqual(inst.script.properties["pritchardoriginalvoice"].type.lower(), "voicetype")
        voice = inst.props["pritchardoriginalvoice"]
        self.assertIsInstance(voice, sim.VoiceType)
        listed = [v for v in json.loads(VANILLA.read_text()) if v["Kind"] == "VoiceType"]
        self.assertIn(voice.editor_id, [v["EditorId"] for v in listed])
        self.assertEqual([line for line in self.s.papyrus_log if "cannot be bound" in line], [])

    def test_the_reader_says_no_actors_voice_so_none_is_answered_without_an_override(self):
        """If the reader comes to write it, this test is the one to change, with the reader."""
        self.assertEqual([n["EditorId"] for n in self.described["Npcs"] if "Voice" in n], [])
        people = [ref for ref in self.s.placed.values() if isinstance(ref, sim.Actor)]
        self.assertTrue(people)
        for who in people[:5] + [self.s.player]:
            with self.assertRaises(SimError):
                self.s.n_objectreference_getvoicetype(who, None)

    def test_nobody_the_plugin_places_starts_with_an_override(self):
        self.assertEqual([name for name, ref in self.s.placed.items() if getattr(ref, "voice_override", None) is not None], [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
