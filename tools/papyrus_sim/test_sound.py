"""Sound records and Sound.Play / Sound.StopInstance on the stand-in engine.

NOTHING HERE IS A SOUND. The stand-in has no sound files and plays nothing. An "instance" is the
number a script was handed by Play and may hand to StopInstance; these tests say what the stand-in
does with those numbers and with the plugin's sound records, not what a player hears and not what
Fallout 4 does. What was heard in the game is evidence of another kind and is not recorded here.

  the records: the builder's reader lists the plugin's sound descriptors apart from its other
  records ("Sounds"); the stand-in makes a Sound of each, and a property that points at one the
  description does not hold still stops the session;

  Play and StopInstance: declarations from the SDK (tools/papyrus_natives.json); numbers, stopping
  twice, a number nobody was given: [assumed], and said so in sim.py.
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
QUEST = "TLM_SoundProbe"

PROBE = """Scriptname TLM:SoundProbe extends Quest
Sound Property Good Auto Const
Sound Property Other Auto Const
Sound Property Wrong Auto Const
Sound Property Unfilled Auto Const
Sound[] Property Several Auto Const
int last = -7
int epoch = 0
int owned = -1
int finished = 0
int stale = 0

Function Start(ObjectReference from)
 last = Good.Play(from)
EndFunction

Function StartOther(ObjectReference from)
 last = Other.Play(from)
EndFunction

Function StartGuarded(Sound which, ObjectReference from)
 last = -1
 If which
  last = which.Play(from)
 EndIf
EndFunction

Function StartWrongUnguarded(ObjectReference from)
 last = Wrong.Play(from)
EndFunction

Function StartWrongGuarded(ObjectReference from)
 StartGuarded(Wrong,from)
EndFunction

Function StartUnfilledGuarded(ObjectReference from)
 StartGuarded(Unfilled,from)
EndFunction

Function StartFromList(int index, ObjectReference from)
 StartGuarded(Several[index],from)
EndFunction

Function StartByALocalNamedSound(ObjectReference from)
 Sound sound = Good
 last = sound.Play(from)
EndFunction

Function PlayAsIfGlobal(ObjectReference from)
 last = Sound.Play(from)
EndFunction

Function Stop(int handle)
 Sound.StopInstance(handle)
EndFunction

Function Say(ObjectReference from, float seconds)
 {An owned playback, as the project's scripts make one: only its own generation finishes it.}
 epoch += 1
 int generation = epoch
 int instance = Good.Play(from)
 If generation != epoch
  Sound.StopInstance(instance)
  Return
 EndIf
 owned = instance
 Utility.Wait(seconds)
 If generation == epoch && owned == instance
  Sound.StopInstance(instance)
  owned = -1
  finished += 1
 Else
  stale += 1
 EndIf
EndFunction

Function Cancel()
 epoch += 1
 If owned >= 0
  Sound.StopInstance(owned)
  owned = -1
 EndIf
EndFunction
"""

SECOND = """Scriptname TLM:SoundSecond extends ReferenceAlias
Sound Property Mine Auto Const
int last = -7

Function Start(ObjectReference from)
 last = Mine.Play(from)
EndFunction

Function Stop(int handle)
 Sound.StopInstance(handle)
EndFunction
"""


def obj(name, target):
    return {"Name": name, "Kind": "object", "Target": target, "Alias": None, "Value": None}


def sound(editor_id, file_name="a.wav", loop="None"):
    return {"EditorId": editor_id, "FormKey": "000F00:Probe.esp", "Files": ["data\\Sound\\FX\\Probe\\" + file_name],
            "Loop": loop, "Category": "TLM_AUDIO_Probe"}


def plugin(props, sounds, second="TLM_SOUND_Good"):
    made = {"Records": [{"Type": "MiscItem", "EditorId": "TLM_MISC_NotASound", "FormKey": "000F10:Probe.esp", "Name": "A thing"},
                        {"Type": "Global", "EditorId": "TLM_GLOB_NotASound", "FormKey": "000F11:Probe.esp", "Name": None}],
            "Messages": [], "Cells": [], "Npcs": [], "Quests": [{
                "EditorId": QUEST, "Flags": ["StartGameEnabled"], "Stages": [], "Objectives": [],
                "Aliases": [{"Id": 0, "Name": "Player", "Kind": "reference", "Flags": [], "Fill": None,
                             "Scripts": [{"Name": "TLM:SoundSecond", "Props": [obj("Mine", second)]}]}],
                "Scripts": [{"Name": "TLM:SoundProbe", "Props": props}]}]}
    if sounds is not None:
        made["Sounds"] = sounds
    return made


GOOD = [obj("Good", "TLM_SOUND_Good"), obj("Other", "TLM_SOUND_Other")]
SOUNDS = [sound("TLM_SOUND_Good"), sound("TLM_SOUND_Other", "b.wav")]


class Probe:
    def __init__(self, props=GOOD, sounds=SOUNDS, **more):
        folder = Path(tempfile.mkdtemp(prefix="tlm-sound-"))
        (folder / "SoundProbe.psc").write_text(PROBE)
        (folder / "SoundSecond.psc").write_text(SECOND)
        (folder / "plugin.json").write_text(json.dumps(plugin(props, sounds, **more)))
        s = Session(folder, folder / "plugin.json", None, NATIVES)
        s.enter_game()
        self.s = s
        self.quest = s.quests[QUEST]
        self.alias = self.quest.aliases[0]
        self.alias.ref = s.player
        self.on_quest = self.quest.scripts[0]
        self.on_alias = self.alias.scripts[0]
        self.step()

    def step(self, seconds=1.0):
        self.s.run(self.s.now + seconds)

    def v(self, name, inst=None):
        return (inst or self.on_quest).vars[name.lower()]

    def call(self, function, *args, inst=None):
        inst = inst or self.on_quest
        self.s.spawn(self.s.call(inst, inst.script.functions[function.lower()], list(args)), function)
        self.step(0.1)

    def errors(self):
        return [line for line in self.s.papyrus_log if line.startswith("error")]

    def state(self):
        return [(n, i["sound"].editor_id, i["stopped"] is not None, i["stops"]) for n, i in sorted(self.s.sound_instances.items())]


class TheRecords(unittest.TestCase):
    def test_a_sound_of_the_description_is_a_sound_with_what_its_record_names(self):
        p = Probe()
        good = p.s.forms["TLM_SOUND_Good"]
        self.assertIsInstance(good, sim.Sound)
        self.assertEqual((good.kind, good.files, good.loop, good.category),
                         ("Sound", ["data\\Sound\\FX\\Probe\\a.wav"], "None", "TLM_AUDIO_Probe"))
        self.assertIs(p.on_quest.props["good"], good)
        self.assertIs(p.on_alias.props["mine"], good)                 # one record, one form, for both scripts
        self.assertIsNot(p.on_quest.props["other"], good)
        self.assertIsNone(p.on_quest.props["unfilled"])
        self.assertEqual(p.errors(), [])

    def test_the_other_records_are_what_they_were(self):
        p = Probe()
        self.assertEqual(type(p.s.forms["TLM_MISC_NotASound"]), sim.Form)
        self.assertEqual(p.s.forms["TLM_MISC_NotASound"].kind, "MiscItem")
        self.assertEqual(type(p.s.forms["TLM_GLOB_NotASound"]), sim.GlobalVariable)

    def test_a_sound_the_description_does_not_hold_stops_the_session(self):
        for name, sounds in (("another is there", [sound("TLM_SOUND_Other", "b.wav")]), ("an empty list", []),
                             ("a description from before the reader listed sounds", None)):
            with self.subTest(name):
                with self.assertRaises(SimError) as stopped:
                    Probe(sounds=sounds, second="TLM_SOUND_Other" if sounds else "TLM_SOUND_Good")
                self.assertIn("the plugin points at TLM_SOUND_Good, which the stand-in does not have", str(stopped.exception))

    def test_a_sound_property_filled_with_another_kind_of_record_is_none_and_said(self):
        for target in ("TLM_MISC_NotASound", "TLM_GLOB_NotASound", QUEST):
            with self.subTest(target):
                p = Probe(props=GOOD + [obj("Wrong", target)])
                self.assertIsNone(p.on_quest.props["wrong"])
                self.assertEqual(len(p.errors()), 1)
                self.assertIn("Property Wrong on script TLM:SoundProbe cannot be bound", p.errors()[0])
                self.assertIn("is not the right type", p.errors()[0])
                self.assertIsNotNone(p.on_quest.props["good"])        # the others are filled as they were

    def test_a_wrong_record_in_a_list_of_sounds_is_none_in_its_place(self):
        several = {"Name": "Several", "Kind": "object[]", "Target": None, "Alias": None,
                   "Value": [{"Target": "TLM_SOUND_Good", "Alias": None}, {"Target": "TLM_MISC_NotASound", "Alias": None},
                             {"Target": "TLM_SOUND_Other", "Alias": None}]}
        p = Probe(props=GOOD + [several])
        got = p.on_quest.props["several"]
        self.assertEqual([getattr(x, "editor_id", None) for x in got], ["TLM_SOUND_Good", None, "TLM_SOUND_Other"])
        self.assertEqual(len(p.errors()), 1)
        p.call("StartFromList", 1, p.s.player)
        self.assertEqual((p.v("last"), p.state()), (-1, []))
        p.call("StartFromList", 2, p.s.player)
        self.assertEqual((p.v("last"), p.state()), (1, [(1, "TLM_SOUND_Other", False, 0)]))


class PlayAndStop(unittest.TestCase):
    def test_play_answers_a_new_number_and_keeps_who_and_what(self):
        p = Probe()
        p.call("Start", p.s.player)
        first = p.v("last")
        p.call("StartOther", p.s.player)
        self.assertEqual((first, p.v("last")), (1, 2))
        one = p.s.sound_instances[1]
        self.assertEqual((one["sound"].editor_id, one["source"], one["stopped"], one["stops"]), ("TLM_SOUND_Good", p.s.player, None, 0))
        self.assertEqual(p.s.sounds_not_stopped(), [1, 2])
        self.assertEqual((p.errors(), p.s.sound_stray_stops), ([], []))

    def test_nothing_ends_by_itself(self):
        """[assumed] and a limit: the stand-in knows no sound's length."""
        p = Probe()
        p.call("Start", p.s.player)
        p.step(600.0)
        self.assertEqual(p.s.sounds_not_stopped(), [1])

    def test_stopping_stops_that_instance_only(self):
        p = Probe()
        p.call("Start", p.s.player)
        p.call("StartOther", p.s.player)
        p.call("Start", p.s.player)
        p.call("Stop", 2)
        self.assertEqual(p.state(), [(1, "TLM_SOUND_Good", False, 0), (2, "TLM_SOUND_Other", True, 1), (3, "TLM_SOUND_Good", False, 0)])

    def test_stopping_twice_changes_nothing_more(self):
        p = Probe()
        p.call("Start", p.s.player)
        p.call("StartOther", p.s.player)
        p.call("Stop", 1)
        when = p.s.sound_instances[1]["stopped"]
        p.step(3.0)
        p.call("Stop", 1)
        self.assertEqual(p.state(), [(1, "TLM_SOUND_Good", True, 2), (2, "TLM_SOUND_Other", False, 0)])
        self.assertEqual(p.s.sound_instances[1]["stopped"], when)
        self.assertEqual((p.errors(), p.s.sound_stray_stops), ([], []))

    def test_a_number_is_never_given_twice(self):
        p = Probe()
        got = []
        for _ in range(4):
            p.call("Start", p.s.player)
            got.append(p.v("last"))
            p.call("Stop", got[-1])
        self.assertEqual(got, [1, 2, 3, 4])

    def test_a_number_nobody_was_given_stops_nothing_and_is_written_down(self):
        p = Probe()
        p.call("Start", p.s.player)
        for number in (-1, 0, 2, 99):
            p.call("Stop", number)
        self.assertEqual(p.state(), [(1, "TLM_SOUND_Good", False, 0)])
        self.assertEqual(p.s.sound_stray_stops, [-1, 0, 2, 99])
        self.assertEqual(p.errors(), [])

    def test_one_scripts_instance_is_not_anothers(self):
        p = Probe()
        a = p.on_alias
        p.call("Start", p.s.player)
        p.call("Start", p.s.player, inst=a)                          # the same record, from another script
        self.assertEqual((p.v("last"), p.v("last", a)), (1, 2))
        p.call("Stop", p.v("last", a), inst=a)
        self.assertEqual(p.state(), [(1, "TLM_SOUND_Good", False, 0), (2, "TLM_SOUND_Good", True, 1)])
        # StopInstance is global: a script that holds another's number can stop it. Keeping to its
        # own is the script's business, which is why the stand-in never gives a number twice.
        p.call("Stop", 1, inst=a)
        self.assertEqual(p.state(), [(1, "TLM_SOUND_Good", True, 1), (2, "TLM_SOUND_Good", True, 1)])

    def test_a_cancelled_owner_leaves_its_successors_instance_alone(self):
        p = Probe()
        p.call("Say", p.s.player, 5.0)
        self.assertEqual((p.v("owned"), p.s.sounds_not_stopped()), (1, [1]))
        p.step(1.0)
        p.call("Cancel")
        self.assertEqual((p.v("owned"), p.s.sounds_not_stopped()), (-1, []))
        p.call("Say", p.s.player, 5.0)                                # a second, while the first still waits
        self.assertEqual((p.v("owned"), p.s.sounds_not_stopped()), (2, [2]))
        p.step(4.0)                                                   # the first comes back, stale
        self.assertEqual((p.v("stale"), p.v("finished"), p.v("owned"), p.s.sounds_not_stopped()), (1, 0, 2, [2]))
        p.step(2.0)                                                   # the second finishes as its own owner
        self.assertEqual((p.v("stale"), p.v("finished"), p.v("owned"), p.s.sounds_not_stopped()), (1, 1, -1, []))
        self.assertEqual(p.state(), [(1, "TLM_SOUND_Good", True, 1), (2, "TLM_SOUND_Good", True, 1)])
        self.assertEqual(p.s.sound_stray_stops, [])

    def test_cancelling_with_nothing_owned_stops_nothing(self):
        p = Probe()
        p.call("Cancel")
        p.call("Cancel")
        self.assertEqual((p.state(), p.s.sound_stray_stops), ([], []))

    def test_a_guard_keeps_a_script_from_a_sound_it_does_not_have(self):
        p = Probe(props=GOOD + [obj("Wrong", "TLM_MISC_NotASound")])
        before = len(p.errors())
        p.call("StartWrongGuarded", p.s.player)
        self.assertEqual((p.v("last"), p.state(), len(p.errors()) - before), (-1, [], 0))
        p.call("StartUnfilledGuarded", p.s.player)
        self.assertEqual((p.v("last"), p.state(), len(p.errors()) - before), (-1, [], 0))

    def test_without_the_guard_the_call_on_none_is_an_error_and_no_instance(self):
        p = Probe(props=GOOD + [obj("Wrong", "TLM_MISC_NotASound")])
        p.call("StartWrongUnguarded", p.s.player)
        self.assertEqual((p.state(), p.s.calls_on_none), ([], 1))
        self.assertIn("Cannot call Play() on a None object", p.errors()[-1])
        self.assertLess(p.v("last"), 1)                               # never the number of an instance

    def test_a_source_that_is_not_a_reference_is_not_answered(self):
        for name, source in (("None", None), ("an alias", "alias"), ("a record", "form")):
            with self.subTest(name):
                p = Probe()
                given = {"alias": p.alias, "form": p.s.forms["TLM_MISC_NotASound"]}.get(source)
                with self.assertRaises(SimError) as stopped:
                    p.call("Start", given)
                self.assertIn("what the game answers for a source that is not a reference has not been seen", str(stopped.exception))
                self.assertEqual(p.state(), [])

    def test_play_is_not_a_global_function(self):
        p = Probe()
        with self.assertRaises(SimError) as stopped:
            p.call("PlayAsIfGlobal", p.s.player)
        self.assertIn("sound.Play is not modelled by the stand-in", str(stopped.exception))

    def test_a_variable_named_sound_is_the_variable(self):
        p = Probe()
        p.call("StartByALocalNamedSound", p.s.player)
        self.assertEqual((p.v("last"), p.state()), (1, [(1, "TLM_SOUND_Good", False, 0)]))


@unittest.skipUnless(PLUGIN.exists(), "no build of the plugin against the stand-in master (tools/run_checks.sh makes it)")
class TheRealPlugin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.described = json.loads(PLUGIN.read_text())
        cls.filled = [(q["EditorId"], s["Name"], p["Name"], p["Target"]) for q in cls.described["Quests"] for s in q["Scripts"]
                      for p in s["Props"] if p["Kind"] == "object" and str(p["Target"]).startswith("TLM_SOUND_")]

    def test_the_reader_lists_every_sound_a_script_is_given(self):
        listed = {s["EditorId"]: s for s in self.described.get("Sounds") or []}
        self.assertTrue(self.filled)
        self.assertEqual(sorted({t for _, _, _, t in self.filled} - set(listed)), [])
        self.assertEqual(len(listed), len(self.described["Sounds"]))  # no name twice
        for editor_id, s in listed.items():
            with self.subTest(editor_id):
                self.assertTrue(editor_id.startswith("TLM_SOUND_"))
                self.assertEqual(s["Loop"], "None")                   # each plays once: the builder refuses another shape
                self.assertEqual(len(s["Files"]), 1)
                self.assertRegex(s["Files"][0], r"^data\\Sound\\FX\\MeridianRecordings\\[a-z0-9_]+\.wav$")
                self.assertEqual(s["Category"], "TLM_AUDIO_QuestRecordings")
                self.assertRegex(s["FormKey"], r"^[0-9A-F]{6}:TheLastMeridian\.esp$")

    def test_the_other_records_are_listed_as_before(self):
        records = self.described["Records"]
        self.assertEqual({r["Type"] for r in records} - {"Activator", "Global", "Npc", "Book", "Faction", "MiscItem", "Door", "Container", "Light"}, set())
        self.assertEqual([r["EditorId"] for r in records if "SOUND" in r["EditorId"] or "AUDIO" in r["EditorId"]], [])
        self.assertEqual({tuple(sorted(r)) for r in records} - {("EditorId", "FormKey", "Holds", "Model", "Name", "Type")}, set())
        names = [r["EditorId"] for r in records] + [m["EditorId"] for m in self.described["Messages"]] + [q["EditorId"] for q in self.described["Quests"]]
        self.assertEqual(set(names) & {s["EditorId"] for s in self.described["Sounds"]}, set())

    def test_every_sound_property_of_the_real_scripts_holds_its_sound(self):
        s = Session(SCRIPTS, PLUGIN, VANILLA, NATIVES)
        for quest, script, prop, target in self.filled:
            with self.subTest(prop):
                inst = [i for i in s.quests[quest].scripts if i.script.name.lower() == script.lower()][0]
                self.assertEqual(inst.script.properties[prop.lower()].type.lower(), "sound")
                self.assertIsInstance(inst.props[prop.lower()], sim.Sound)
                self.assertEqual(inst.props[prop.lower()].editor_id, target)
        self.assertEqual([line for line in s.papyrus_log if "cannot be bound" in line], [])
        for record in self.described["Records"]:
            form = s.forms[record["EditorId"]]
            wanted = {"Global": sim.GlobalVariable, "Faction": sim.Faction}.get(record["Type"], sim.Form)
            self.assertEqual((type(form), form.kind), (wanted, record["Type"]), record["EditorId"])

    def test_without_its_sounds_the_real_description_still_stops_the_session(self):
        less = dict(self.described)
        del less["Sounds"]
        path = Path(tempfile.mkdtemp(prefix="tlm-nosound-")) / "TheLastMeridian.json"
        path.write_text(json.dumps(less))
        with self.assertRaises(SimError) as stopped:
            Session(SCRIPTS, path, VANILLA, NATIVES)
        self.assertRegex(str(stopped.exception), r"the plugin points at TLM_SOUND_\w+, which the stand-in does not have")


if __name__ == "__main__":
    unittest.main(verbosity=2)
