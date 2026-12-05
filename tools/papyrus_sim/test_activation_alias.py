"""ObjectReference.IsActivationBlocked and Quest.GetAlias on the stand-in engine.

Both declarations are in tools/papyrus_natives.json from the SDK (ObjectReference.psc:574 and
Quest.psc:101). What they answer here is the stand-in's reading, marked [assumed] in sim.py where
the game has not been seen; these tests say what the stand-in does, not what Fallout 4 does, and
nothing here is a statement about walking up to anybody or activating them in the game.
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
QUEST, OTHER = "TLM_AliasProbe", "TLM_AliasOther"

PROBE = """Scriptname TLM:AliasProbe extends Quest
ReferenceAlias Property Held Auto Const
Quest Property Elsewhere Auto Const
Quest Property Nowhere Auto Const
Alias got
ReferenceAlias gotRef
ObjectReference inside
bool same = false
bool again = false
bool guarded = false
bool blocked = false
int asked = 0

Function Fetch(int id)
 got = GetAlias(id)
 gotRef = got as ReferenceAlias
 same = gotRef && gotRef == Held
 again = got == GetAlias(id)
EndFunction

Function FetchFrom(Quest where, int id)
 got = where.GetAlias(id)
 gotRef = got as ReferenceAlias
EndFunction

Function FetchElsewhere(int id)
 FetchFrom(Elsewhere,id)
EndFunction

Function FetchNowhere(int id)
 FetchFrom(Nowhere,id)
EndFunction

Function Inside(int id)
 {As the project's scripts use it: fetch, cast, guard, then ask the alias.}
 inside = None
 guarded = false
 ReferenceAlias a = GetAlias(id) as ReferenceAlias
 If a
  guarded = true
  inside = a.GetReference()
 EndIf
EndFunction

Function PutInto(int id, ObjectReference what)
 ReferenceAlias a = GetAlias(id) as ReferenceAlias
 If a
  a.ForceRefTo(what)
 EndIf
EndFunction

Function Ask(ObjectReference what)
 asked += 1
 blocked = what.IsActivationBlocked()
EndFunction

Function Block(ObjectReference what, bool on, bool hide)
 what.BlockActivation(on,hide)
EndFunction

Function BlockPlain(ObjectReference what)
 what.BlockActivation()
EndFunction

Function BlockOnce(ObjectReference what)
 {As OpeningPrologue does: block only what is not blocked yet.}
 If !what.IsActivationBlocked()
  asked += 1
  what.BlockActivation(true,false)
 EndIf
EndFunction

Function AskAnAlias(ReferenceAlias who)
 blocked = who.IsActivationBlocked()
EndFunction
"""


def alias(alias_id, name, kind="reference"):
    return {"Id": alias_id, "Name": name, "Kind": kind, "Flags": [], "Fill": None, "Scripts": []}


PLUGIN_PROBE = {"Records": [], "Messages": [], "Cells": [], "Npcs": [], "Quests": [
    {"EditorId": QUEST, "Flags": ["StartGameEnabled"], "Stages": [], "Objectives": [],
     # The ids are not the places in the list: 5 comes third, and 1 is not the second.
     "Aliases": [alias(0, "First"), alias(5, "Far"), alias(1, "Held"), alias(7, "Place", "location")],
     "Scripts": [{"Name": "TLM:AliasProbe", "Props": [
         {"Name": "Held", "Kind": "object", "Target": QUEST, "Alias": 1, "Value": None},
         {"Name": "Elsewhere", "Kind": "object", "Target": OTHER, "Alias": None, "Value": None}]}]},
    {"EditorId": OTHER, "Flags": [], "Stages": [], "Objectives": [],
     "Aliases": [alias(0, "Theirs"), alias(1, "TheirSecond"), alias(9, "OnlyTheirs")], "Scripts": []}]}


class Probe:
    def __init__(self):
        folder = Path(tempfile.mkdtemp(prefix="tlm-alias-"))
        (folder / "AliasProbe.psc").write_text(PROBE)
        (folder / "plugin.json").write_text(json.dumps(PLUGIN_PROBE))
        s = Session(folder, folder / "plugin.json", None, NATIVES)
        s.enter_game()
        self.s = s
        self.quest, self.other = s.quests[QUEST], s.quests[OTHER]
        self.inst = self.quest.scripts[0]
        self.step()

    def step(self, seconds=1.0):
        self.s.run(self.s.now + seconds)

    def v(self, name):
        return self.inst.vars[name.lower()]

    def call(self, function, *args):
        self.s.spawn(self.s.call(self.inst, self.inst.script.functions[function.lower()], list(args)), function)
        self.step(0.1)

    def errors(self):
        return [line for line in self.s.papyrus_log if line.startswith("error")]

    @staticmethod
    def somebody(name="Somebody"):
        return sim.Actor(sim.Form(name, "Npc", has_model=True))


class IsActivationBlocked(unittest.TestCase):
    def test_a_reference_nothing_has_blocked_is_not_blocked(self):
        p = Probe()
        for what in (p.s.player, p.somebody(), sim.ObjectReference(sim.Form("Thing", "MiscItem", has_model=True))):
            with self.subTest(repr(what)):
                p.call("Block", p.somebody("Another"), True, False)   # somebody else's block is not this one's
                p.inst.vars["blocked"] = True
                p.call("Ask", what)
                self.assertIs(p.v("blocked"), False)
        self.assertEqual(p.errors(), [])

    def test_it_answers_what_block_activation_last_asked_for(self):
        p = Probe()
        who = p.somebody()
        for on, hide in ((True, False), (False, False), (True, True), (False, True), (True, False), (True, False)):
            with self.subTest(on=on, hide=hide):
                p.call("Block", who, on, hide)
                p.call("Ask", who)
                self.assertIs(p.v("blocked"), on)
        p.call("Block", who, False, False)
        p.call("BlockPlain", who)                                    # BlockActivation(): blocked, by its default
        p.call("Ask", who)
        self.assertIs(p.v("blocked"), True)

    def test_one_references_block_is_not_anothers(self):
        p = Probe()
        a, b = p.somebody("A"), p.somebody("B")
        p.call("Block", a, True, False)
        p.call("Ask", b)
        self.assertIs(p.v("blocked"), False)
        p.call("Ask", a)
        self.assertIs(p.v("blocked"), True)
        p.call("Block", b, True, False)
        p.call("Block", a, False, False)
        p.call("Ask", b)
        self.assertIs(p.v("blocked"), True)
        p.call("Ask", a)
        self.assertIs(p.v("blocked"), False)

    def test_asking_changes_nothing(self):
        p = Probe()
        who = p.somebody()
        for wanted in (False, True):
            p.call("Block", who, wanted, False)
            for _ in range(3):
                p.call("Ask", who)
                self.assertIs(p.v("blocked"), wanted)
            self.assertIs(who.activation_blocked, wanted)

    def test_a_guard_on_it_blocks_once(self):
        p = Probe()
        who = p.somebody()
        p.call("BlockOnce", who)
        p.call("BlockOnce", who)
        self.assertEqual((p.v("asked"), who.activation_blocked), (1, True))
        p.call("Block", who, False, False)
        p.call("BlockOnce", who)
        self.assertEqual((p.v("asked"), who.activation_blocked), (2, True))

    def test_it_is_the_flag_the_stand_ins_activation_reads(self):
        """Not a second flag beside it: what the stand-in's own pick-up rule reads is what it answers."""
        p = Probe()
        who = p.somebody()
        who.activation_blocked = True
        p.call("Ask", who)
        self.assertIs(p.v("blocked"), True)

    def test_on_none_it_is_an_error_and_false(self):
        p = Probe()
        p.inst.vars["blocked"] = True
        p.call("Ask", None)
        self.assertIs(p.v("blocked"), False)
        self.assertEqual(p.s.calls_on_none, 1)
        self.assertIn("Cannot call IsActivationBlocked() on a None object", p.errors()[-1])

    def test_an_alias_is_not_a_reference(self):
        """ObjectReference declares it. Asked of an alias, the stand-in stops instead of answering."""
        p = Probe()
        with self.assertRaises(SimError) as stopped:
            p.call("AskAnAlias", p.quest.aliases[1])
        self.assertIn("Alias.IsActivationBlocked is not modelled by the stand-in", str(stopped.exception))


class GetAlias(unittest.TestCase):
    def test_it_answers_the_very_alias_with_that_id(self):
        p = Probe()
        for alias_id, name in ((0, "First"), (5, "Far"), (1, "Held")):
            with self.subTest(alias_id):
                p.call("Fetch", alias_id)
                self.assertIs(p.v("got"), p.quest.aliases[alias_id])
                self.assertEqual(p.v("got").name, name)
                self.assertIs(p.v("gotRef"), p.quest.aliases[alias_id])
                self.assertIs(p.v("again"), True)                     # asked twice, the same alias
        self.assertEqual(p.errors(), [])

    def test_it_is_the_alias_a_property_filled_with_it_holds(self):
        p = Probe()
        p.call("Fetch", 1)
        self.assertIs(p.v("gotRef"), p.inst.props["held"])
        self.assertIs(p.v("same"), True)
        p.call("Fetch", 0)
        self.assertIs(p.v("same"), False)

    def test_the_id_is_not_the_place_in_the_list(self):
        p = Probe()
        self.assertEqual([a.id for a in p.quest.aliases.values()], [0, 5, 1, 7])
        p.call("Fetch", 1)
        self.assertEqual(p.v("got").name, "Held")                     # third in the list
        p.call("Fetch", 2)
        self.assertIsNone(p.v("got"))                                 # there is a third alias, and no alias 2

    def test_an_id_the_quest_has_no_alias_with_is_none(self):
        p = Probe()
        for alias_id in (2, 3, 4, 6, 8, 9, 99, -1):
            with self.subTest(alias_id):
                p.call("Fetch", 0)
                p.call("Fetch", alias_id)
                self.assertEqual((p.v("got"), p.v("gotRef"), p.v("same"), p.v("again")), (None, None, False, True))
        self.assertEqual(p.errors(), [])
        p.call("Inside", 9)                                           # the script's guard keeps it off the None
        self.assertEqual((p.v("guarded"), p.v("inside"), p.errors(), p.s.calls_on_none), (False, None, [], 0))

    def test_an_alias_of_another_kind_is_an_alias_and_not_a_reference_alias(self):
        p = Probe()
        p.call("Fetch", 7)
        self.assertIs(p.v("got"), p.quest.aliases[7])
        self.assertEqual(p.v("got").kind, "location")
        self.assertIsNone(p.v("gotRef"))                              # the cast fails
        self.assertIs(p.v("same"), False)
        p.call("Inside", 7)
        self.assertEqual((p.v("guarded"), p.errors()), (False, []))

    def test_each_quest_answers_with_its_own(self):
        p = Probe()
        p.call("Fetch", 0)
        mine = p.v("got")
        p.call("FetchElsewhere", 0)
        self.assertIs(p.v("got"), p.other.aliases[0])
        self.assertIsNot(p.v("got"), mine)
        p.call("FetchElsewhere", 9)                                   # theirs only
        self.assertEqual(p.v("got").name, "OnlyTheirs")
        p.call("Fetch", 9)
        self.assertIsNone(p.v("got"))
        p.call("FetchElsewhere", 5)                                   # mine only
        self.assertIsNone(p.v("got"))

    def test_a_quest_that_is_not_running_still_answers(self):
        """[assumed] in sim.py."""
        p = Probe()
        self.assertFalse(p.other.running)
        p.call("FetchElsewhere", 1)
        self.assertIs(p.v("got"), p.other.aliases[1])

    def test_what_is_done_through_it_is_done_to_the_alias(self):
        p = Probe()
        who = p.somebody()
        p.call("Inside", 1)
        self.assertEqual((p.v("guarded"), p.v("inside")), (True, None))
        p.call("PutInto", 1, who)
        self.assertIs(p.inst.props["held"].ref, who)                  # the property's alias, not a copy of it
        p.call("Inside", 1)
        self.assertIs(p.v("inside"), who)
        p.call("Inside", 0)
        self.assertEqual((p.v("guarded"), p.v("inside")), (True, None))   # and no other alias

    def test_on_a_quest_that_is_none_it_is_an_error_and_none(self):
        p = Probe()
        p.call("Fetch", 0)
        p.call("FetchNowhere", 0)
        self.assertEqual((p.v("got"), p.v("gotRef"), p.s.calls_on_none), (None, None, 1))
        self.assertIn("Cannot call GetAlias() on a None object", p.errors()[-1])

    def test_an_id_that_is_not_an_int_is_not_answered(self):
        p = Probe()
        for bad in (1.0, True, "1", None):
            with self.subTest(repr(bad)):
                with self.assertRaises(SimError) as stopped:
                    p.s.n_quest_getalias(p.quest, None, bad)
                self.assertIn("the id is not an int", str(stopped.exception))


@unittest.skipUnless(PLUGIN.exists(), "no build of the plugin against the stand-in master (tools/run_checks.sh makes it)")
class TheRealPlugin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.described = json.loads(PLUGIN.read_text())
        cls.s = Session(SCRIPTS, PLUGIN, VANILLA, NATIVES)

    def test_every_alias_of_every_quest_is_found_by_its_id_and_no_other(self):
        seen = 0
        for q in self.described["Quests"]:
            quest = self.s.quests[q["EditorId"]]
            ids = [a["Id"] for a in q["Aliases"]]
            self.assertEqual(len(ids), len(set(ids)), q["EditorId"])
            for a in q["Aliases"]:
                got = self.s.n_quest_getalias(quest, None, a["Id"])
                self.assertIs(got, quest.aliases[a["Id"]])
                self.assertEqual((got.name, got.kind, got.quest), (a["Name"], a["Kind"], quest))
                seen += 1
            for missing in (set(range(-1, max(ids, default=0) + 3)) - set(ids)):
                self.assertIsNone(self.s.n_quest_getalias(quest, None, missing), (q["EditorId"], missing))
        self.assertGreater(seen, 100)

    def test_only_reference_aliases_cast_to_reference_alias(self):
        kinds = set()
        frame = {"inst": None}
        for q in self.described["Quests"]:
            for a in q["Aliases"]:
                got = self.s.quests[q["EditorId"]].aliases[a["Id"]]
                cast = self.s.cast(got, "ReferenceAlias", frame, 0)
                self.assertIs(cast, got if a["Kind"] == "reference" else None, (q["EditorId"], a["Name"]))
                self.assertIs(self.s.cast(got, "Alias", frame, 0), got)
                kinds.add(a["Kind"])
        self.assertEqual(kinds, {"reference", "location"})            # the real plugin has both to tell apart

    def test_a_property_filled_with_an_alias_holds_the_one_get_alias_answers(self):
        checked = 0
        for q in self.described["Quests"]:
            quest = self.s.quests[q["EditorId"]]
            for bound, inst in zip([s for s in q["Scripts"] if s["Name"].lower() in self.s.scripts], quest.scripts):
                for p in bound["Props"]:
                    if p["Kind"] == "object" and p["Alias"] is not None:
                        owner = self.s.quests[p["Target"]]
                        self.assertIs(inst.props[p["Name"].lower()], self.s.n_quest_getalias(owner, None, p["Alias"]), p["Name"])
                        checked += 1
        self.assertGreater(checked, 50)

    def test_nothing_the_plugin_places_starts_blocked(self):
        self.assertTrue(self.s.placed)
        self.assertEqual([name for name, ref in self.s.placed.items() if self.s.n_objectreference_isactivationblocked(ref, None)], [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
