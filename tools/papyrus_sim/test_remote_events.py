"""Remote events on the stand-in engine: "Event Actor.OnPlayerLoadGame(Actor akSender)".

Two things are tested, with small scripts written here and no plugin build:

  the parser (psc.py): a handler qualified with the type whose event it handles is read, kept
  apart from an ordinary event of the same name, and refused when it is malformed;

  the stand-in (sim.py): RegisterForRemoteEvent, UnregisterForRemoteEvent, and the sending of a
  reference's event to the scripts registered for it, the sender first.

The syntax and the sender-first rule are [documented] (Creation Kit wiki, "Remote Events"; the two
natives' declarations are in tools/papyrus_natives.json from the SDK). Everything about when a
registration stands and who hears what is [assumed], and is said so in sim.py. NOTHING HERE HAS
BEEN SEEN IN THE GAME: these tests say what the stand-in does, not what Fallout 4 does.
"""
import json
import tempfile
import unittest
from pathlib import Path

import psc
import sim
from sim import Session

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCRIPTS = ROOT / "scripts" / "Source" / "User"
NATIVES = ROOT / "tools" / "papyrus_natives.json"
QUEST = "TLM_RemoteProbe"

PROBE = """Scriptname TLM:RemoteProbe extends Quest
int heard = 0
int activated = 0
int epoch = 0
int result = 0
int stale = 0
bool busy = false
bool lastAnswer = false
Actor lastSender
ObjectReference lastActivator

bool Function Listen(Actor who)
 lastAnswer = RegisterForRemoteEvent(who,"OnPlayerLoadGame")
 Return lastAnswer
EndFunction

Function Deaf(Actor who)
 UnregisterForRemoteEvent(who,"OnPlayerLoadGame")
EndFunction

Function ListenForActivation(ObjectReference what)
 RegisterForRemoteEvent(what,"OnActivate")
EndFunction

Function ListenForLoadOn(ObjectReference what)
 RegisterForRemoteEvent(what,"OnPlayerLoadGame")
EndFunction

Function ListenForItems(Actor who)
 RegisterForRemoteEvent(who,"OnItemAdded")
EndFunction

Function ListenToQuest(Quest which)
 RegisterForRemoteEvent(which,"OnStageSet")
EndFunction

Function Halt()
 Stop()
EndFunction

Function Again()
 Start()
EndFunction

Function Ask(Actor who)
 {An owned request, as the project's scripts make one: it is finished only by its own generation.}
 epoch += 1
 int mine = epoch
 busy = true
 If !RegisterForRemoteEvent(who,"OnPlayerLoadGame")
  busy = false
  Return
 EndIf
 Utility.Wait(5.0)
 If busy && mine == epoch
  result = mine
  busy = false
  UnregisterForRemoteEvent(who,"OnPlayerLoadGame")
 Else
  stale += 1
 EndIf
EndFunction

Event Actor.OnPlayerLoadGame(Actor akSender)
 heard += 1
 lastSender = akSender
 If busy
  epoch += 1
  busy = false
  UnregisterForRemoteEvent(akSender,"OnPlayerLoadGame")
 EndIf
EndEvent

Event ObjectReference.OnActivate(ObjectReference akSender, ObjectReference akActionRef)
 activated += 1
 lastActivator = akActionRef
EndEvent
"""

ON_ALIAS = """Scriptname TLM:RemoteAlias extends ReferenceAlias
int own = 0
int remote = 0

Function Listen(Actor who)
 RegisterForRemoteEvent(who,"OnPlayerLoadGame")
EndFunction

Event OnPlayerLoadGame()
 own += 1
EndEvent

Event Actor.OnPlayerLoadGame(Actor akSender)
 remote += 1
EndEvent
"""

PLUGIN = {"Records": [], "Messages": [], "Cells": [], "Npcs": [], "Quests": [{
    "EditorId": QUEST, "Flags": ["StartGameEnabled"], "Stages": [], "Objectives": [],
    "Aliases": [{"Id": 0, "Name": "Player", "Kind": "reference", "Flags": [], "Fill": None,
                 "Scripts": [{"Name": "TLM:RemoteAlias", "Props": []}]}],
    "Scripts": [{"Name": "TLM:RemoteProbe", "Props": []}]}, {
    "EditorId": "TLM_RemoteOther", "Flags": ["StartGameEnabled"], "Stages": [], "Objectives": [], "Aliases": [],
    "Scripts": [{"Name": "TLM:RemoteProbe", "Props": []}]}]}


def parse(text):
    return psc.Parser(psc.lex(text, "probe.psc"), "probe.psc").parse_script("probe.psc")


def script(*lines):
    return parse("Scriptname Probe extends Quest\n" + "\n".join(lines) + "\n")


def loaded(*lines, natives=NATIVES):
    """A session on one quest script of these lines. Raises what the stand-in raises on loading it."""
    folder = Path(tempfile.mkdtemp(prefix="tlm-remote-one-"))
    (folder / "RemoteProbe.psc").write_text("Scriptname TLM:RemoteProbe extends Quest\n" + "\n".join(lines) + "\n")
    made = {"Records": [], "Messages": [], "Cells": [], "Npcs": [], "Quests": [dict(PLUGIN["Quests"][1], EditorId=QUEST)]}
    (folder / "plugin.json").write_text(json.dumps(made))
    s = Session(folder, folder / "plugin.json", None, natives)
    s.enter_game()
    s.run(s.now + 1.0)
    return s


class Probe:
    def __init__(self):
        folder = Path(tempfile.mkdtemp(prefix="tlm-remote-"))
        (folder / "RemoteProbe.psc").write_text(PROBE)
        (folder / "RemoteAlias.psc").write_text(ON_ALIAS)
        (folder / "plugin.json").write_text(json.dumps(PLUGIN))
        s = Session(folder, folder / "plugin.json", None, NATIVES)
        s.enter_game()
        self.s = s
        self.quest = s.quests[QUEST]
        self.alias = self.quest.aliases[0]
        self.alias.ref = s.player
        self.on_quest = self.quest.scripts[0]
        self.on_alias = self.alias.scripts[0]
        self.other_quest = s.quests["TLM_RemoteOther"]
        self.on_other = self.other_quest.scripts[0]
        self.step()

    def step(self, seconds=1.0):
        self.s.run(self.s.now + seconds)

    def v(self, name, inst=None):
        return (inst or self.on_quest).vars[name.lower()]

    def call(self, function, *args, inst=None):
        inst = inst or self.on_quest
        self.s.spawn(self.s.call(inst, inst.script.functions[function.lower()], list(args)), function)
        self.step(0.1)

    def load(self, who=None):
        """As the game sends it on a load, and as the other tests of this folder send it."""
        self.s.actor_event(who or self.s.player, "OnPlayerLoadGame", [], 0)
        self.step(0.1)

    def errors(self):
        return [line for line in self.s.papyrus_log if line.startswith("error")]


class TheParser(unittest.TestCase):
    def test_a_qualified_event_is_read_with_its_type_and_its_own_name(self):
        fn = script("Event Actor.OnPlayerLoadGame(Actor akSender)", " int a = 1", "EndEvent").functions["actor.onplayerloadgame"]
        self.assertEqual((fn.name, fn.source_type, fn.event_name, fn.is_event), ("Actor.OnPlayerLoadGame", "Actor", "OnPlayerLoadGame", True))
        self.assertEqual([(p.type, p.name) for p in fn.params], [("Actor", "akSender")])
        self.assertEqual(len(fn.body), 1)

    def test_the_events_own_parameters_follow_the_sender(self):
        fn = script("Event ObjectReference.OnActivate(ObjectReference akSender, ObjectReference akActionRef)", "EndEvent").functions["objectreference.onactivate"]
        self.assertEqual([p.type for p in fn.params], ["ObjectReference", "ObjectReference"])

    def test_it_is_not_the_ordinary_event_of_that_name(self):
        s = script("int own = 0", "Event OnPlayerLoadGame()", " own += 1", "EndEvent",
                   "Event Actor.OnPlayerLoadGame(Actor akSender)", "EndEvent")
        self.assertEqual(sorted(s.functions), ["actor.onplayerloadgame", "onplayerloadgame"])
        self.assertIsNone(s.functions["onplayerloadgame"].source_type)
        self.assertEqual(s.functions["onplayerloadgame"].event_name, "OnPlayerLoadGame")

    def test_ordinary_events_and_functions_are_as_they_were(self):
        s = script("Event OnTimer(int aiTimerID)", "EndEvent", "int Function Twice(int a)", " Return a * 2", "EndFunction",
                   "Function Nothing()", "EndFunction")
        self.assertEqual([(f.name, f.is_event, f.source_type, f.event_name, f.return_type) for f in s.functions.values()],
                         [("OnTimer", True, None, "OnTimer", None), ("Twice", False, None, "Twice", "int"), ("Nothing", False, None, "Nothing", None)])

    def test_letter_case_does_not_matter(self):
        s = script("Event ACTOR.onplayerloadgame(actor s)", "EndEvent")
        self.assertEqual(list(s.functions), ["actor.onplayerloadgame"])

    def test_a_type_in_a_namespace_qualifies_an_event(self):
        fn = script("Event TLM:Other.OnThing(TLM:Other akSender, int aiCount)", "EndEvent").functions["tlm:other.onthing"]
        self.assertEqual((fn.source_type, fn.event_name), ("TLM:Other", "OnThing"))

    def test_what_is_malformed_is_refused(self):
        for name, lines, said in (
                ("no event name", ("Event Actor.(Actor a)", "EndEvent"), "expected the event's name after Actor."),
                ("no type", ("Event .OnLoad(Actor a)", "EndEvent"), "expected a name"),
                ("two qualifiers", ("Event Actor.OnLoad.Again(Actor a)", "EndEvent"), "qualified by one type only"),
                ("a space for the dot", ("Event Actor OnLoad(Actor a)", "EndEvent"), "expected '('"),
                ("no sender", ("Event Actor.OnLoad()", "EndEvent"), "must take the sender first, as Actor"),
                ("a sender of another type", ("Event Actor.OnLoad(ObjectReference a)", "EndEvent"), "must take the sender first, as Actor"),
                ("a qualified function", ("Function Actor.OnLoad(Actor a)", "EndFunction"), "only an Event can be qualified"),
                ("a qualified function with a type", ("int Function Actor.OnLoad(Actor a)", "EndFunction"), "only an Event can be qualified"),
                ("never closed", ("Event Actor.OnLoad(Actor a", "EndEvent"), "expected , or )"),
                ("closed as a function", ("Event Actor.OnLoad(Actor a)", "EndFunction"), "unexpected EndFunction"),
                ("defined twice", ("Event Actor.OnLoad(Actor a)", "EndEvent", "Event actor.onload(Actor b)", "EndEvent"), "is defined twice")):
            with self.subTest(name):
                with self.assertRaises(psc.PapyrusSyntaxError) as refused:
                    script(*lines)
                self.assertIn(said, str(refused.exception))

    def test_the_projects_scripts_are_all_read(self):
        """The scripts the parser stopped at are read; these are all the qualified handlers there are."""
        found = {}
        for folder, count in (("TLM", 43), ("TLMQA", 1)):
            scripts = psc.parse_folder(SCRIPTS / folder)
            self.assertEqual(len(scripts), count)
            for name, parsed in scripts.items():
                for fn in parsed.functions.values():
                    if fn.source_type is not None:
                        found.setdefault(name, []).append(fn.name)
        self.assertEqual(found, {"tlm:act1walk": ["Actor.OnPlayerLoadGame"], "tlm:openingprologue": ["Actor.OnPlayerLoadGame"],
                                 "tlm:nightmailwalk": ["Actor.OnPlayerLoadGame"],
                                 "tlmqa:openingaudit": ["Actor.OnPlayerLoadGame", "ObjectReference.OnItemAdded", "ObjectReference.OnItemRemoved"]})


class TheStandIn(unittest.TestCase):
    def test_a_registered_script_hears_the_event_with_its_sender(self):
        p = Probe()
        p.load()
        self.assertEqual(p.v("heard"), 0)                     # nobody has registered
        p.call("Listen", p.s.player)
        self.assertTrue(p.v("lastAnswer"))
        p.load()
        self.assertEqual((p.v("heard"), p.v("lastSender")), (1, p.s.player))
        p.load()
        self.assertEqual(p.v("heard"), 2)                     # the registration stands after it was heard
        self.assertEqual(p.errors(), [])

    def test_registering_twice_is_registering_once(self):
        p = Probe()
        p.call("Listen", p.s.player)
        p.call("Listen", p.s.player)
        self.assertEqual(len(p.s.remote_events), 1)
        p.load()
        self.assertEqual(p.v("heard"), 1)

    def test_an_unregistered_script_hears_no_more(self):
        p = Probe()
        p.call("Listen", p.s.player)
        p.load()
        p.call("Deaf", p.s.player)
        p.load()
        self.assertEqual((p.v("heard"), p.s.remote_events), (1, []))
        p.call("Deaf", p.s.player)                            # one that does not stand is left alone
        self.assertEqual(p.errors(), [])

    def test_an_event_already_sent_still_arrives(self):
        """[assumed] Unregistering does not call back an event that was sent before it."""
        p = Probe()
        p.call("Listen", p.s.player)
        p.s.actor_event(p.s.player, "OnPlayerLoadGame", [], 1.0)
        p.call("Deaf", p.s.player)
        p.step(2.0)
        self.assertEqual(p.v("heard"), 1)

    def test_only_the_registered_objects_event_is_heard(self):
        p = Probe()
        other = sim.Actor(sim.Form("Somebody", "Npc", has_model=True))
        p.call("Listen", other)
        p.load()                                              # the player's load: not what was asked for
        self.assertEqual(p.v("heard"), 0)
        p.load(other)
        self.assertEqual((p.v("heard"), p.v("lastSender")), (1, other))

    def test_only_the_registered_event_is_heard(self):
        p = Probe()
        p.call("Listen", p.s.player)
        p.s.ref_event(p.s.player, "OnActivate", [p.s.player], 0)
        p.step(0.1)
        self.assertEqual((p.v("heard"), p.v("activated")), (0, 0))

    def test_an_actors_activation_reaches_the_handler_of_the_type_that_declares_it(self):
        """OnActivate is declared on ObjectReference (tools/papyrus_natives.json). An actor is the
        sender; the handler is ObjectReference's, and it is called once."""
        p = Probe()
        somebody = sim.Actor(sim.Form("Somebody", "Npc", has_model=True))
        p.call("ListenForActivation", somebody)
        p.s.ref_event(somebody, "OnActivate", [p.s.player], 0)
        p.step(0.1)
        self.assertEqual((p.v("activated"), p.v("lastActivator"), p.v("heard")), (1, p.s.player, 0))

    def test_a_handler_qualified_with_a_type_that_inherits_the_event_is_refused(self):
        """The one refusal: the table records OnActivate on ObjectReference, and Actor extends it."""
        activate = "(%s akSender, ObjectReference akActionRef)"
        for name, lines in (
                ("alone", ("Event Actor.OnActivate" + activate % "Actor", "EndEvent")),
                ("beside the right one", ("Event ObjectReference.OnActivate" + activate % "ObjectReference", "EndEvent",
                                          "Event Actor.OnActivate" + activate % "Actor", "EndEvent"))):
            with self.subTest(name):
                with self.assertRaises(sim.SimError) as refused:
                    loaded(*lines)
                self.assertIn("Actor.OnActivate: Actor inherits the event OnActivate from objectreference, which declares it",
                              str(refused.exception))

    def test_a_valid_alias_qualifier_the_table_does_not_record_is_not_refused(self):
        """Reported in review from the SDK (not read here): ReferenceAlias.psc declares OnDeath and
        OnActivate of its own, and ScriptObject.psc's own example is "Event ReferenceAlias.OnDeath(
        ReferenceAlias akSender, Actor akKiller)". The table records OnDeath on Actor and OnActivate on
        ObjectReference only. That is no proof against these handlers, and they are loaded."""
        s = loaded("Event ReferenceAlias.OnDeath(ReferenceAlias akSender, Actor akKiller)", "EndEvent",
                   "Event ReferenceAlias.OnActivate(ReferenceAlias akSender, ObjectReference akActionRef)", "EndEvent",
                   "Event Actor.OnDeath(Actor akSender, Actor akKiller)", "EndEvent",
                   "Event ObjectReference.OnActivate(ObjectReference akSender, ObjectReference akActionRef)", "EndEvent")
        self.assertEqual(sorted(s.quests[QUEST].scripts[0].script.functions),
                         ["actor.ondeath", "objectreference.onactivate", "referencealias.onactivate", "referencealias.ondeath"])

    def test_a_qualifier_the_table_cannot_judge_is_loaded_and_not_judged(self):
        """Not recorded, and not below a recorded declarer: the table says nothing either way."""
        for lines in (("Event Quest.OnActivate(Quest akSender, ObjectReference akActionRef)", "EndEvent"),
                      ("Event ObjectReference.OnPlayerLoadGame(ObjectReference akSender)", "EndEvent"),
                      ("Event ScriptObject.OnPlayerLoadGame(ScriptObject akSender)", "EndEvent"),
                      ("Event Actor.OnTimer(Actor akSender, int aiTimerID)", "EndEvent"),
                      ("Event ObjectReference.OnItemAdded(ObjectReference akSender, Form a, int b, ObjectReference c, ObjectReference d)", "EndEvent")):
            with self.subTest(lines[0]):
                self.assertEqual(loaded(*lines).remote_events, [])

    def test_an_aliass_remote_event_is_not_modelled_and_is_not_called_invalid(self):
        s = loaded("Function Listen(ReferenceAlias who)", ' RegisterForRemoteEvent(who,"OnDeath")', "EndFunction",
                   "Event ReferenceAlias.OnDeath(ReferenceAlias akSender, Actor akKiller)", "EndEvent")
        inst = s.quests[QUEST].scripts[0]
        alias = sim.Alias(s.quests[QUEST], {"Id": 7, "Name": "Somebody", "Flags": [], "Fill": None})
        s.spawn(s.call(inst, inst.script.functions["listen"], [alias]), "Listen")
        with self.assertRaises(sim.SimError) as stopped:
            s.run(s.now + 0.1)
        self.assertIn("the stand-in sends remote events of references only", str(stopped.exception))
        for word in ("refuse", "invalid", "declares it"):
            self.assertNotIn(word, str(stopped.exception))
        self.assertEqual(s.remote_events, [])

    def test_a_registration_only_an_unjudged_handler_could_hear_is_not_modelled(self):
        """Never kept and silently left unanswered."""
        s = loaded("Function Listen(Actor who)", ' RegisterForRemoteEvent(who,"OnDeath")', "EndFunction",
                   "Event ReferenceAlias.OnDeath(ReferenceAlias akSender, Actor akKiller)", "EndEvent")
        inst = s.quests[QUEST].scripts[0]
        s.spawn(s.call(inst, inst.script.functions["listen"], [s.player]), "Listen")
        with self.assertRaises(sim.SimError) as stopped:
            s.run(s.now + 0.1)
        self.assertIn("is qualified with ReferenceAlias; the stand-in calls only one qualified with actor", str(stopped.exception))
        self.assertIn("this does not say the game refuses that handler", str(stopped.exception))
        self.assertEqual(s.remote_events, [])

    def test_the_handlers_the_declarations_allow_are_loaded(self):
        s = loaded("Event Actor.OnPlayerLoadGame(Actor akSender)", "EndEvent",
                   "Event ObjectReference.OnActivate(ObjectReference akSender, ObjectReference akActionRef)", "EndEvent",
                   "Event Actor.OnDeath(Actor akSender, Actor akKiller)", "EndEvent")
        self.assertEqual(s.remote_events, [])

    def test_an_event_the_table_does_not_declare_cannot_be_registered_for(self):
        """Its handler cannot be judged when the script is loaded; the registration is where it stops."""
        p = Probe()
        with self.assertRaises(sim.SimError) as refused:
            p.call("ListenForItems", p.s.player)
        self.assertIn("records no declaration of that event", str(refused.exception))
        self.assertEqual(p.s.remote_events, [])

    def test_without_the_table_of_declarations_nothing_is_registered(self):
        s = loaded("Function Listen(Actor who)", ' RegisterForRemoteEvent(who,"OnPlayerLoadGame")', "EndFunction",
                   "Event Actor.OnPlayerLoadGame(Actor akSender)", "EndEvent", natives=None)
        inst = s.quests[QUEST].scripts[0]
        s.spawn(s.call(inst, inst.script.functions["listen"], [s.player]), "Listen")
        with self.assertRaises(sim.SimError) as refused:
            s.run(s.now + 0.1)
        self.assertIn("records no declaration of that event", str(refused.exception))
        self.assertEqual(s.remote_events, [])

    def test_an_object_that_does_not_have_the_event_cannot_be_registered_on(self):
        p = Probe()
        thing = sim.ObjectReference(sim.Form("Something", "MiscItem", has_model=True))
        with self.assertRaises(sim.SimError) as refused:
            p.call("ListenForLoadOn", thing)                      # OnPlayerLoadGame is Actor's; this is no actor
        self.assertIn("the table records the event on actor only, and this object is none of those", str(refused.exception))
        self.assertIn("this does not say the game refuses it", str(refused.exception))
        self.assertEqual(p.s.remote_events, [])
        p.call("ListenForActivation", thing)                      # OnActivate is ObjectReference's
        self.assertEqual(len(p.s.remote_events), 1)

    def test_a_quests_events_are_not_registered_for(self):
        """The stand-in sends remote events of references only, and says so instead of keeping a
        registration it would never answer."""
        p = Probe()
        with self.assertRaises(sim.SimError) as refused:
            p.call("ListenToQuest", p.other_quest)
        self.assertIn("the stand-in sends remote events of references only", str(refused.exception))
        self.assertEqual(p.s.remote_events, [])

    def test_nothing_can_be_registered_for_on_none(self):
        p = Probe()
        p.call("Listen", None)
        self.assertFalse(p.v("lastAnswer"))
        self.assertEqual(p.s.remote_events, [])
        self.assertEqual(len(p.errors()), 1)
        self.assertIn("Cannot register for the remote event OnPlayerLoadGame of a None object", p.errors()[0])

    def test_the_ordinary_event_and_the_remote_one_are_two_events(self):
        p = Probe()
        a = p.on_alias
        p.load()
        # The alias holds the player: its script hears the player's event as its own. Nothing is registered.
        self.assertEqual((p.v("own", a), p.v("remote", a)), (1, 0))
        p.call("Listen", p.s.player, inst=a)
        p.load()
        self.assertEqual((p.v("own", a), p.v("remote", a)), (2, 1))
        p.alias.ref = None
        p.load()
        # No longer the alias's reference: the ordinary event stops, the registration stands.
        self.assertEqual((p.v("own", a), p.v("remote", a)), (2, 2))

    def test_each_script_has_its_own_registration(self):
        p = Probe()
        p.call("Listen", p.s.player)
        p.call("Listen", p.s.player, inst=p.on_alias)
        self.assertEqual(len(p.s.remote_events), 2)
        p.call("Deaf", p.s.player)
        p.load()
        self.assertEqual((p.v("heard"), p.v("remote", p.on_alias)), (0, 1))

    def test_stopping_the_quest_removes_the_registrations_of_its_scripts_and_its_aliases(self):
        p = Probe()
        p.call("Listen", p.s.player)
        p.call("Listen", p.s.player, inst=p.on_alias)
        p.call("Listen", p.s.player, inst=p.on_other)
        self.assertEqual(len(p.s.remote_events), 3)
        p.call("Halt")                                            # the script calls Stop() on its own quest
        self.assertFalse(p.quest.running)
        self.assertTrue(p.other_quest.running)
        self.assertEqual([k[0] for k in p.s.remote_events], [p.on_other])
        p.load()
        self.assertEqual((p.v("heard"), p.v("remote", p.on_alias), p.v("heard", p.on_other)), (0, 0, 1))

    def test_starting_the_quest_again_does_not_bring_them_back(self):
        p = Probe()
        p.call("Listen", p.s.player)
        p.call("Listen", p.s.player, inst=p.on_alias)
        p.call("Halt")
        p.call("Again")
        self.assertTrue(p.quest.running)
        self.assertEqual(p.s.remote_events, [])
        p.load()
        self.assertEqual((p.v("heard"), p.v("remote", p.on_alias)), (0, 0))
        p.call("Listen", p.s.player)                              # asked for again, it is heard again
        p.load()
        self.assertEqual((p.v("heard"), p.v("remote", p.on_alias)), (1, 0))

    def test_an_event_on_its_way_when_the_quest_stops_still_arrives(self):
        """[assumed, and a choice, in sim.py] who hears an event is settled when it is sent. The
        game may drop it instead; neither has been seen. What is certain here is the rest: the
        registration is gone, and an event sent after the stop is not heard."""
        p = Probe()
        p.call("Listen", p.s.player)
        p.s.actor_event(p.s.player, "OnPlayerLoadGame", [], 1.0)      # on its way: due in one second
        p.call("Halt")                                                # the stop comes first, a tenth of a second in
        self.assertEqual((p.v("heard"), p.s.remote_events, p.quest.running), (0, [], False))
        p.step(2.0)
        self.assertEqual(p.v("heard"), 1)                             # the one sent before the stop
        p.load()
        self.assertEqual((p.v("heard"), p.s.remote_events), (1, []))  # one sent after it: nobody is registered

    def test_a_script_of_a_stopped_quest_cannot_register(self):
        p = Probe()
        p.call("Halt")
        for inst in (p.on_quest, p.on_alias):
            with self.subTest(inst.script.name):
                with self.assertRaises(sim.SimError) as refused:
                    p.call("Listen", p.s.player, inst=inst)
                self.assertIn("which is not running: what the game does has not been seen", str(refused.exception))
        self.assertEqual(p.s.remote_events, [])

    def test_stopping_twice_and_stopping_with_nothing_registered_change_nothing(self):
        p = Probe()
        p.call("Listen", p.s.player, inst=p.on_other)
        p.call("Halt")
        p.call("Halt")
        self.assertEqual(([k[0] for k in p.s.remote_events], p.errors()), ([p.on_other], []))

    def test_a_stop_while_an_owned_request_waits_leaves_nothing_registered(self):
        p = Probe()
        p.call("Ask", p.s.player)
        self.assertEqual((p.v("busy"), len(p.s.remote_events)), (True, 1))
        p.call("Halt")
        self.assertEqual(p.s.remote_events, [])
        p.load()                                                  # nobody of this quest hears it
        self.assertEqual(p.v("heard"), 0)

    def test_a_load_ends_the_owned_request_and_its_registration(self):
        p = Probe()
        p.call("Ask", p.s.player)
        self.assertEqual((p.v("busy"), p.v("epoch"), len(p.s.remote_events)), (True, 1, 1))
        p.load()                                              # while the request waits
        self.assertEqual((p.v("busy"), p.v("epoch"), p.v("heard"), p.s.remote_events), (False, 2, 1, []))
        p.step(6.0)
        # The request that was waiting comes back, finds it is no longer the owner, and changes nothing.
        self.assertEqual((p.v("result"), p.v("stale"), p.v("epoch"), p.s.remote_events), (0, 1, 2, []))
        p.load()
        self.assertEqual(p.v("heard"), 1)                     # nothing is registered any more

    def test_a_stale_request_leaves_its_successor_alone(self):
        p = Probe()
        p.call("Ask", p.s.player)
        p.load()                                              # ends the first
        p.step(2.0)
        p.call("Ask", p.s.player)                             # a second, while the first still waits
        self.assertEqual((p.v("busy"), p.v("epoch"), len(p.s.remote_events)), (True, 3, 1))
        p.step(3.5)                                           # the first comes back, stale
        self.assertEqual((p.v("stale"), p.v("result"), p.v("busy"), len(p.s.remote_events)), (1, 0, True, 1))
        p.step(3.0)                                           # the second finishes as its own owner
        self.assertEqual((p.v("stale"), p.v("result"), p.v("busy"), p.s.remote_events), (1, 3, False, []))

    def test_a_request_nobody_interrupts_finishes(self):
        p = Probe()
        p.call("Ask", p.s.player)
        p.step(6.0)
        self.assertEqual((p.v("result"), p.v("stale"), p.v("heard"), p.s.remote_events), (1, 0, 0, []))


if __name__ == "__main__":
    unittest.main(verbosity=2)
