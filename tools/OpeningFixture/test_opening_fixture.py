"""The opening fixture adapter (opening_fixture.py) on the two reviewed packets,
and on copies of the runtime packet changed one thing at a time.

Every expected value here is the packets' own or the engine's actual answer.
NOT A GAME TEST: no line is spoken, no actor moves, no native is answered that
the engine does not already model, and nothing is set to make a route go on.
"""
import copy
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import opening_fixture as of                                    # noqa: E402
from opening_fixture import FixtureError, bg, sim               # noqa: E402

LEGACY = ("000847:TheLastMeridian.esp", "TLM:Act1Walk")
CURRENT = ("0008FD:TLMWorldSlice.esp", "TLM:Act1Walk")
PROLOGUE = ("000B58:TLMWorldSlice.esp", "TLM:OpeningPrologue")
HOLD = ["[Call for help] Sheriff! Over here!", "[Leave the caravan] I'm walking away.", "What kind of share?",
        "[Risk combat] Pritchard hangs road-takers. Leave.", "[Fight] Let them go."]
REAL = of.load()


def changed(change) -> of.Fixture:
    runtime = copy.deepcopy(REAL.runtime)
    change(runtime)
    return of.Fixture(REAL.graph, runtime)


def script_on(session, quest, name="TLM:Act1Walk"):
    found = [i for i in session.quests[quest].scripts if i.script.name.lower() == name.lower()]
    assert len(found) == 1, found
    return found[0]


class ThePackets(unittest.TestCase):
    def test_the_reviewed_counts_and_every_named_alias_defined(self):
        self.assertEqual((len(REAL.aliases), len(REAL.quests), len(REAL.messages), len(REAL.globals), len(REAL.placed_actors), len(REAL.npc_bases)),
                         (110, 5, 69, 11, 11, 7))
        named = {(e["target"]["formKey"], e["alias"]) for a in REAL.graph.attachments.values() for _, e in REAL._links(a) if e["alias"] != -1}
        self.assertEqual((len(named), named - set(REAL.aliases)), (103, set()))
        self.assertEqual(sum(len(a.properties) for a in REAL.graph.attachments.values()), 267)

    def test_the_packet_files_are_the_pinned_bytes_or_nothing(self):
        def copy_of():
            folder = Path(tempfile.mkdtemp(prefix="tlm-opening-fixture-test-")) / "packet"
            shutil.copytree(of.RUNTIME, folder)
            return folder
        folder = copy_of()                                      # the raw export's CRLF form is the other pinned form
        for name in ("runtime.json", "native-evidence.json"):
            (folder / name).write_bytes((folder / name).read_bytes().replace(b"\n", b"\r\n"))
        self.assertEqual(of.load_runtime(folder), REAL.runtime)
        def schema_two(f):
            p = json.loads((f / "provenance.json").read_text())
            p["schema"] = 2
            (f / "provenance.json").write_text(json.dumps(p))

        def one_letter(f):
            raw = (f / "runtime.json").read_bytes()
            self.assertIn(b"TLM_", raw)
            (f / "runtime.json").write_bytes(raw.replace(b"TLM_", b"TLN_", 1))
        for what, do in (("one letter", one_letter),
                         ("a trailing space", lambda f: (f / "native-state061.json").write_bytes((f / "native-state061.json").read_bytes() + b" ")),
                         ("one CRLF", lambda f: (f / "runtime.json").write_bytes((f / "runtime.json").read_bytes().replace(b"\n", b"\r\n", 1))),
                         ("a file gone", lambda f: (f / "native-evidence.json").unlink()),
                         ("no provenance", lambda f: (f / "provenance.json").unlink()),
                         ("another schema", schema_two)):
            with self.subTest(what=what):
                folder = copy_of()
                do(folder)
                with self.assertRaises(FixtureError):
                    of.load_runtime(folder)


class TwoQuestsOneScriptName(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = REAL.session(unresolved="explicit")
        cls.old, cls.new = script_on(cls.s, "TLM_A1"), script_on(cls.s, "TLM_WS_A1")

    def test_each_quest_has_its_own_instance_with_its_own_bindings(self):
        self.assertIsNot(self.old, self.new)
        self.assertIs(self.old.script, self.new.script)                       # one source, two attachments
        self.assertEqual((self.old.obj.editor_id, self.new.obj.editor_id), ("TLM_A1", "TLM_WS_A1"))
        new, old = self.new.props, self.old.props
        self.assertEqual((type(new["pritchardoriginalvoice"]), new["pritchardoriginalvoice"].editor_id),
                         (sim.VoiceType, "TLM_PRIVATE_VT_PritchardNoDefaultDialogue"))
        self.assertIsInstance(old["pritchardoriginalvoice"], of.Unresolved)   # the game's own voice type: an identifier and a header kind
        self.assertEqual(old["pritchardoriginalvoice"]._told[:2], ("023323:Fallout4.esm", "stock VTYP"))
        self.assertIs(new["alias_pritchard"], self.s.quests["TLM_WS_A1"].aliases[18])
        self.assertIs(old["alias_pritchard"].quest, self.s.quests["TLM_A1"])
        self.assertEqual((new["recordedadainquiryseconds"], old["recordedadainquiryseconds"]), (13.84, 0.0))
        self.assertEqual((new["nativepritcharddispatchtopic195"].editor_id, new["nativepritcharddispatchtopic195"].kind, old["nativepritcharddispatchtopic195"]),
                         ("TLM_DIAL_PritchardCase195", "Topic", None))
        self.assertEqual((new["dunmorerecordedvoice"].editor_id, old["dunmorerecordedvoice"]), ("TLM_PRIVATE_VT_DunmoreNoDefaultDialogue", None))
        self.assertEqual((type(new["recordeddunmorehold"]), new["recordeddunmorehold"].files, old["recordeddunmorehold"]),
                         (sim.Sound, ["data\\Sound\\FX\\MeridianRecordings\\dunmore_hold.wav"], None))

    def test_the_older_attachment_is_kept_and_stays_incomplete(self):
        description, _, _, deferred = REAL.describe()
        bound = {q["EditorId"]: sum(len(b["Props"]) for b in q["Scripts"]) + sum(1 for d in deferred if d[0] == q["EditorId"]) for q in description["Quests"]}
        self.assertEqual(bound, {"TLM_A1": 106, "TLM_WS_A1": 128, "TLM_OpeningPrologue": 33, "TLM_MQ01": 0, "TLM_SQ01": 0})
        unbound = bg.completeness(REAL.graph, REAL.graph.attachment(*LEGACY))["unbound"]
        self.assertEqual(len(unbound), 22)
        def default(value):                                      # the engine's default for a property nobody filled
            return value is None or (isinstance(value, (int, float, list)) and not value)
        for name in unbound:
            self.assertTrue(default(self.old.props[name.lower()]), name)        # left as it is, not filled in
            self.assertFalse(default(self.new.props[name.lower()]), name)

    def test_an_attachment_is_asked_for_by_quest_and_whole_script(self):
        only = REAL.describe([CURRENT])[0]
        self.assertEqual({q["EditorId"]: [b["Name"] for b in q["Scripts"]] for q in only["Quests"]},
                         {"TLM_WS_A1": ["TLM:Act1Walk"], "TLM_A1": [], "TLM_OpeningPrologue": [], "TLM_MQ01": [], "TLM_SQ01": []})
        for asked in (["TLM:Act1Walk"], [("TLM:Act1Walk",)], [CURRENT[0]], [(CURRENT[0], None)], [list(CURRENT)]):
            with self.subTest(asked=asked), self.assertRaisesRegex(FixtureError, "never by a script's name alone"):
                REAL.describe(asked)
        for asked in ((CURRENT[0], "Other:Act1Walk"), (PROLOGUE[0], "TLM:Act1Walk"), ("TLM_WS_A1", "TLM:Act1Walk")):
            with self.subTest(asked=asked), self.assertRaises(bg.GraphError):
                REAL.describe([asked])


class MessagesGlobalsQuests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = REAL.session(unresolved="explicit")

    def test_the_hold_up_menu_is_the_winning_records_five_buttons_in_order(self):
        self.assertEqual(REAL.buttons("TLM_MSG_A1_DunmoreHold"), HOLD)
        m = self.s.forms["TLM_MSG_A1_DunmoreHold"]
        self.assertEqual(([b["Text"] for b in m.buttons], m.box), (HOLD, True))
        self.assertEqual((HOLD.index("[Leave the caravan] I'm walking away."), HOLD.index("[Risk combat] Pritchard hangs road-takers. Leave.")), (1, 3))
        self.assertEqual(self.s.placed["TLM_WS_ST_Dunmore"].base.editor_id, "TLM_NPC_CUTTER_LEAD")

    def test_every_message_has_its_stored_buttons_in_order_and_nobody_answers_for_a_player(self):
        boxes = 0
        for row in REAL.messages.values():
            m = self.s.forms[row["record"]["editorId"]]
            self.assertEqual([b["Text"] for b in m.buttons], [b["Text"] for b in row["record"].get("MenuButtons") or []], m)
            boxes += m.box
        self.assertEqual((len(REAL.messages), boxes), (69, 66))
        fresh = REAL.session(unresolved="explicit")
        hold = fresh.forms["TLM_MSG_A1_DunmoreHold"]
        with self.assertRaisesRegex(sim.SimError, "nobody is there to answer it"):
            fresh.n_message_show(hold, None)
        fresh.answers[hold.editor_id] = [5]
        with self.assertRaisesRegex(sim.SimError, "pressed button 5 of TLM_MSG_A1_DunmoreHold, which has 5"):
            fresh.n_message_show(hold, None)
        self.assertEqual(fresh.boxes_answered, [])

    def test_the_globals_start_at_their_stored_values(self):
        stored = {row["record"]["editorId"]: float(row["record"]["Data"]) for row in REAL.globals.values()}
        self.assertEqual({name: self.s.forms[name].value for name in stored}, stored)
        self.assertEqual((len(stored), set(stored.values())), (11, {0.0}))

    def test_the_quests_have_their_stored_stages_objectives_and_flags(self):
        self.assertEqual({q.editor_id: (len(q.stages), len(q.objectives)) for q in self.s.quests.values()},
                         {"TLM_WS_A1": (0, 0), "TLM_A1": (0, 0), "TLM_OpeningPrologue": (0, 3), "TLM_MQ01": (20, 2), "TLM_SQ01": (17, 2)})
        for row in REAL.quests.values():
            q = self.s.quests[row["record"]["editorId"]]
            self.assertEqual(sorted(q.stages), [s["Index"] for s in row["record"]["Stages"]])
            self.assertEqual(q.objectives, {o["Index"] for o in row["record"]["Objectives"]})
            self.assertEqual(q.flags, {"RunOnce", "WarnOnAliasFillFailure"})
        self.assertEqual(sum(s["CompleteQuest"] for q in self.s.quests.values() for s in q.stages.values()), 2)
        texts = [o["Text"] for q in REAL.describe()[0]["Quests"] if q["EditorId"] == "TLM_OpeningPrologue" for o in q["Objectives"]]
        self.assertEqual(texts[:2], ["Secure the tool case behind the brace", "Speak to Rail Marshal Gantt"])

    def test_no_stored_flag_starts_a_quest(self):
        fresh = REAL.session(unresolved="explicit")
        fresh.enter_game()
        self.assertEqual([q.editor_id for q in fresh.quests.values() if q.running or q.done or q.displayed], [])


class StoredSelectorsAreNotFills(unittest.TestCase):
    def setUp(self):
        self.s = REAL.session(unresolved="explicit")
        self.ws = self.s.quests["TLM_WS_A1"]

    def kinds(self, quest):
        aliases = self.s.quests[quest].aliases.values()
        return (sum(1 for a in aliases if a.fill), sum(1 for a in aliases if not a.fill and type(a) is sim.Alias), sum(1 for a in aliases if type(a) is of.UnresolvedAlias))

    def test_how_each_quests_aliases_are_made(self):
        # (the engine's forced rule can follow it, stored empty, unresolved)
        self.assertEqual({q: self.kinds(q) for q in self.s.quests},
                         {"TLM_WS_A1": (7, 0, 28), "TLM_A1": (4, 0, 38), "TLM_OpeningPrologue": (0, 0, 0), "TLM_MQ01": (0, 19, 2), "TLM_SQ01": (0, 10, 2)})

    def test_before_the_quest_starts_nothing_is_filled(self):
        self.assertFalse(self.ws.running)
        for a in self.ws.aliases.values():
            if a.fill:
                self.assertIsNone(a.ref, a)
        dunmore = self.ws.aliases[12]
        self.assertEqual((dunmore.name, dunmore.fill, dunmore.flags), ("Dunmore", "forced 00090A:TLMWorldSlice.esp", {"Optional", "AllowDisabled"}))

    def test_the_engines_own_start_rule_follows_only_a_selector_whose_reference_is_in_the_packet(self):
        # sim.Session.start_quest: the engine's generic rule for a quest that starts, with what it marks
        # [assumed] about AllowDisabled. It is that rule's answer and no observation of the game's.
        self.s.start_quest(self.ws)
        placed = self.s.placed["TLM_WS_ST_Dunmore"]
        self.assertIs(self.ws.aliases[12].ref, placed)
        self.assertEqual((placed.disabled, placed.dead, placed.cell.editor_id), (True, False, "018AA2:Fallout4.esm"))
        self.assertEqual(sorted(a.name for a in self.ws.aliases.values() if a.fill and a.ref is not None),
                         sorted(a.name for a in self.ws.aliases.values() if a.fill))
        self.assertFalse(hasattr(placed, "race"))                # the one observed race is not made a property of anybody

    def test_an_alias_whose_reference_is_not_in_the_packet_is_not_answered(self):
        dispatch = self.ws.aliases[1]
        for when in ("before the quest starts", "after"):
            with self.subTest(when=when), self.assertRaisesRegex(
                    sim.SimError, r"alias Dispatch on TLM_WS_A1.*0008FF:TLMWorldSlice.esp \(TLM_WS_ST_Dispatch\), whose record is not in the metadata"):
                dispatch.ref
            self.s.start_quest(self.ws)
        created = self.s.quests["TLM_MQ01"].aliases[2]
        with self.assertRaisesRegex(sim.SimError, "create-reference-to-object, which the engine has no rule for"):
            created.ref
        empty = [a for a in self.s.quests["TLM_MQ01"].aliases.values() if type(a) is sim.Alias]
        self.assertEqual((len(empty), {a.ref for a in empty}), (19, {None}))               # stored with no selector: empty, and that is said
        dispatch.ref = self.s.player                             # a script that fills it has filled it
        self.assertIs(dispatch.ref, self.s.player)


class WhatIsNotInTheMetadataIsRefused(unittest.TestCase):
    def test_a_session_is_refused_by_default_and_says_what_is_missing(self):
        with self.assertRaisesRegex(FixtureError, "70 alias-fill, 7 alias-script, 2 quest-script, 32 record, 11 stock, 7 template. Nothing is made up"):
            REAL.session()
        with self.assertRaises(FixtureError):
            REAL.session([PROLOGUE])
        with self.assertRaises(FixtureError):
            REAL.session(unresolved="guess")

    def test_what_stands_in_for_it_stops_the_session_at_first_use(self):
        s = REAL.session(unresolved="explicit")
        thing = script_on(s, "TLM_OpeningPrologue", "TLM:OpeningPrologue").props["wreckentry"]
        self.assertEqual((type(thing).__name__, sim.truthy(thing)), ("Unresolved<owned Quest TLM_WS_Entry 00091C:TLMWorldSlice.esp>", True))
        with self.assertRaisesRegex(sim.SimError, "asked for pos of"):
            thing.pos
        with self.assertRaisesRegex(sim.SimError, "compared"):
            thing == s.quests["TLM_WS_A1"]
        with self.assertRaisesRegex(sim.SimError, "cast of .* to Quest"):
            s.cast(thing, "Quest", {"inst": script_on(s, "TLM_WS_A1")}, 1)
        with self.assertRaisesRegex(sim.SimError, "comes from a template of the game's"):
            s._has_business(s.placed["TLM_WS_ST_Dunmore"])

    def test_packets_that_do_not_agree_are_refused(self):
        def message(r, editor_id="TLM_MSG_A1_DunmoreHold"):
            return [m for m in r["messagesAndGlobals"] if m["record"]["editorId"] == editor_id][0]

        def table(r, quest=CURRENT[0]):
            return [t for t in r["aliasTables"] if t["quest"]["formKey"] == quest][0]

        def gone(r):
            r["messagesAndGlobals"].remove(message(r))

        def other_voice(r):
            for row in r["stockLinkRecordKinds"]:
                if row["formKey"] == "023323:Fallout4.esm":
                    row["formKey"] = "023325:Fallout4.esm"

        at_once = {
            "the reviewed packet holds": gone,
            "in the bindings' index": lambda r: message(r)["provenance"].update(rawRecordSHA256="A" * 64),
            "is there twice": lambda r: r["npcBases"].__setitem__(1, copy.deepcopy(r["npcBases"][0])),
            "names alias 18 of 0008FD:TLMWorldSlice.esp, which the alias tables do not define":
                lambda r: [a for a in table(r)["aliases"] if a["id"] == 18][0].update(id=99),
            "a quest whose content is not in the packet": lambda r: table(r)["quest"].update(formKey="0008FC:TLMWorldSlice.esp"),
            "alias 12 is defined twice": lambda r: [a for a in table(r)["aliases"] if a["id"] == 13][0].update(id=12),
            "placed from a base that is not in the packet": lambda r: r["placedActors"][5]["record"]["Base"].update(formKey="000844:TheLastMeridian.esp"),
            "not of the same three plugins": lambda r: r["loadOrder"].reverse(),
            "runtime.json.questContent is NoneType": lambda r: r.update(questContent=None),
            "aliases[12].flags is missing": lambda r: [a for a in table(r)["aliases"] if a["id"] == 12][0].pop("flags"),
        }
        for said, change in at_once.items():
            with self.subTest(said=said), self.assertRaisesRegex(bg.GraphError, said.replace("[", r"\[").replace("]", r"\]")):
                changed(change)
        when_described = {
            "a button with conditions in the stored form is not read here": lambda r: message(r)["record"]["MenuButtons"][1].update(Conditions=[{"type": "x"}]),
            "the stage-item flags": lambda r: [q for q in r["questContent"] if q["record"]["Stages"]][0]["record"]["Stages"][0]["LogEntries"][0].update(Flags="FailQuest"),
            "a record of the game's with no header kind in the packet": other_voice,
            "the record's parent groups do not say which cell": lambda r: r["placedActors"][5]["provenance"].update(parentGroups=[]),
            "which is not read here": lambda r: r["questContent"][0]["vmadFragmentAndAliasMetadata"]["Aliases"][0]["Scripts"][0]["Properties"][0].update(type="ScriptStructProperty"),
        }
        for said, change in when_described.items():
            with self.subTest(said=said), self.assertRaisesRegex(FixtureError, said):
                changed(change).describe()


def state(quest):
    """Everything of a quest that starting, staging or an objective would change."""
    return (quest.running, list(quest.done), dict(quest.displayed), dict(quest.completed_objectives), quest.completed)


UNTOUCHED = (False, [], {}, {}, False)
REFUSED = "on %s is refused, and nothing of the quest is changed"


class AQuestWithMissingPartsIsNotRun(unittest.TestCase):
    """Explicit mode makes MQ01 and SQ01 without their own scripts, and the prologue without its
    alias scripts. None of them may be started, staged or sent an event as if nothing were missing."""

    def setUp(self):
        self.s = REAL.session(unresolved="explicit")
        self.frame = {"inst": script_on(self.s, "TLM_WS_A1")}

    def test_which_quests_are_blocked_and_what_is_named(self):
        blocked = self.s.fixture_blocked
        self.assertEqual(sorted(blocked), ["TLM_MQ01", "TLM_OpeningPrologue", "TLM_SQ01"])
        self.assertEqual(len(blocked["TLM_MQ01"]), 1)
        self.assertIn("its own quest-level script is missing: the record carries script data (VMAD 3934BC89F0B737AC) whose script name and bindings "
                      "are not among the attachments asked for", blocked["TLM_MQ01"][0])
        self.assertEqual([b.split(" is not there")[0] for b in blocked["TLM_OpeningPrologue"]],
                         ["TLM:OpeningPrologueInteract on alias %d" % n for n in (0, 1, 2)])
        self.assertEqual([b.split(" is not there")[0] for b in blocked["TLM_SQ01"][:4]], ["TLM:MessageStageAlias on alias %d" % n for n in (4, 5, 10, 11)])
        self.assertIn("its own quest-level script is missing", blocked["TLM_SQ01"][4])
        # The name of a quest's own script is not in the packets, and none is supplied for it.
        self.assertEqual([q.scripts for q in (self.s.quests["TLM_MQ01"], self.s.quests["TLM_SQ01"])], [[], []])

    def test_every_way_of_moving_such_a_quest_on_is_refused_before_anything_changes(self):
        for name in ("TLM_MQ01", "TLM_SQ01", "TLM_OpeningPrologue"):
            q = self.s.quests[name]
            stage = sorted(q.stages)[1] if q.stages else 10
            objective = sorted(q.objectives)[0]
            heard = [i for a in q.aliases.values() for i in a.scripts] + list(q.scripts)
            ways = {
                "the engine's start": lambda: self.s.start_quest(q),
                "the engine's stop": lambda: self.s.stop_quest(q),
                "Start": lambda: self.s.n_quest_start(q, None),
                "Stop": lambda: self.s.n_quest_stop(q, None),
                "SetStage": lambda: self.s.n_quest_setstage(q, None, stage),
                "SetObjectiveDisplayed": lambda: self.s.n_quest_setobjectivedisplayed(q, None, objective),
                "SetObjectiveCompleted": lambda: self.s.n_quest_setobjectivecompleted(q, None, objective),
                "a script's own SetStage": lambda: list(self.s.native(None, q, None, "SetStage", [stage], self.frame, 1)),
                "a script's own Start": lambda: list(self.s.native(None, q, None, "Start", [], self.frame, 1)),
            }
            if heard:
                ways["an event for one of its scripts"] = lambda: self.s.send_event(heard[0], "OnTimer", [1])
            self.assertEqual(state(q), UNTOUCHED)
            for what, do in ways.items():
                with self.subTest(quest=name, what=what):
                    with self.assertRaisesRegex(sim.SimError, REFUSED % name):
                        do()
                    self.assertEqual(state(q), UNTOUCHED)
                    self.assertEqual((self.s.threads, self.s.messages_shown, self.s.papyrus_log), ([], [], []))
            self.assertIn(stage if q.stages else sorted(q.objectives)[0], q.stages if q.stages else q.objectives)     # a real stage or objective was asked for

    def test_what_is_stored_can_still_be_read(self):
        q = self.s.quests["TLM_MQ01"]
        self.assertEqual((self.s.n_quest_isrunning(q, None), self.s.n_quest_iscompleted(q, None), self.s.n_quest_getstagedone(q, None, 15),
                          self.s.n_quest_isobjectivedisplayed(q, None, 10), self.s.n_quest_isobjectivecompleted(q, None, 10)),
                         (False, False, False, False, False))
        self.assertIs(self.s.n_quest_getalias(q, None, 2), q.aliases[2])
        self.assertEqual((len(q.stages), sorted(q.objectives)), (20, [10, 20]))
        self.assertEqual(state(q), UNTOUCHED)

    def test_every_quest_native_that_is_not_a_read_is_behind_the_refusal(self):
        for name in dir(sim.Session):
            if name.startswith("n_quest_"):
                with self.subTest(name=name):
                    if name in of.QUEST_READS:
                        self.assertIs(getattr(self.s, name).__func__, getattr(sim.Session, name))     # the engine's own, untouched
                    else:
                        self.assertEqual(getattr(self.s, name).__name__, "guarded")
        self.assertEqual({n for n in of.QUEST_READS if not hasattr(sim.Session, n)}, set())
        self.assertEqual((self.s.start_quest.__name__, self.s.stop_quest.__name__, self.s.send_event.__name__), ("guarded", "guarded", "guarded_send"))

    def test_a_quest_with_all_its_parts_is_not_blocked(self):
        ws = self.s.quests["TLM_WS_A1"]
        self.assertNotIn("TLM_WS_A1", self.s.fixture_blocked)
        self.assertNotIn("TLM_A1", self.s.fixture_blocked)
        self.s.start_quest(ws)
        self.assertTrue(ws.running)

    def test_a_quest_whose_attachment_was_not_asked_for_is_blocked_too(self):
        s = REAL.session([CURRENT], unresolved="explicit")
        self.assertEqual(sorted(s.fixture_blocked), ["TLM_A1", "TLM_MQ01", "TLM_OpeningPrologue", "TLM_SQ01"])
        old = s.quests["TLM_A1"]
        with self.assertRaisesRegex(sim.SimError, (REFUSED % "TLM_A1") + ": its own quest-level script is missing"):
            s.start_quest(old)
        self.assertEqual(state(old), UNTOUCHED)
        s.start_quest(s.quests["TLM_WS_A1"])
        self.assertTrue(s.quests["TLM_WS_A1"].running)


class StoredFragmentsAndConditionsAreNotDropped(unittest.TestCase):
    """The reviewed packet stores none of these. A packet that did would have the game run or
    withhold something the engine has no part for; such a quest is named and blocked, not made bare."""

    @staticmethod
    def content(r, editor_id):
        return [q for q in r["questContent"] if q["record"]["editorId"] == editor_id][0]

    def test_the_reviewed_packet_has_none(self):
        kinds = {u.kind for u in REAL.describe()[2]}
        self.assertEqual(kinds, {"alias-fill", "alias-script", "quest-script", "record", "stock", "template"})
        for row in REAL.quests.values():
            self.assertEqual(row["vmadFragmentAndAliasMetadata"]["Fragments"], [])

    def test_each_is_named_refused_by_default_and_blocks_its_quest(self):
        c = self.content
        fragment = {"type": "QuestScriptFragment", "Stage": 10, "StageIndex": 0, "ScriptName": "Fragments:Quests:QF_Example", "FragmentName": "Fragment_Stage_0010_Item_00"}
        cases = (
            ("stage-fragment", "TLM_WS_A1", lambda r: c(r, "TLM_WS_A1")["vmadFragmentAndAliasMetadata"]["Fragments"].append(dict(fragment))),
            ("stage-fragment", "TLM_MQ01", lambda r: c(r, "TLM_MQ01")["vmadFragmentAndAliasMetadata"]["Fragments"].append(dict(fragment))),
            ("stage-fragment", "TLM_A1", lambda r: c(r, "TLM_A1")["vmadFragmentAndAliasMetadata"]["Script"].update(Name="Fragments:Quests:QF_Example")),
            ("stage-condition", "TLM_MQ01", lambda r: c(r, "TLM_MQ01")["record"]["Stages"][1]["LogEntries"][0].update(Conditions=[{"type": "ConditionFloat"}])),
            ("stage-flag", "TLM_SQ01", lambda r: c(r, "TLM_SQ01")["record"]["Stages"][0].update(Flags="StartUpStage")),
            ("objective-condition", "TLM_OpeningPrologue", lambda r: c(r, "TLM_OpeningPrologue")["record"]["Objectives"][0]["Targets"][0].update(Conditions=[{"type": "ConditionFloat"}])),
            ("objective-flag", "TLM_MQ01", lambda r: c(r, "TLM_MQ01")["record"]["Objectives"][0].update(Flags="ORedWithPrevious")),
            ("quest-condition", "TLM_WS_A1", lambda r: c(r, "TLM_WS_A1")["record"].update(UnusedConditions=[{"type": "ConditionFloat"}])),
        )
        for kind, quest, change in cases:
            with self.subTest(kind=kind, quest=quest):
                f = changed(change)
                self.assertEqual([(u.kind, u.where) for u in f.describe()[2] if u.kind == kind], [(kind, quest)])
                with self.assertRaisesRegex(FixtureError, "1 %s" % kind):
                    f.session()
                s = f.session(unresolved="explicit")
                self.assertIn(quest, s.fixture_blocked)
                q = s.quests[quest]
                for do in (lambda: s.start_quest(q), lambda: s.n_quest_setstage(q, None, sorted(q.stages)[0] if q.stages else 10),
                           lambda: s.n_quest_setobjectivedisplayed(q, None, 10)):
                    with self.assertRaisesRegex(sim.SimError, REFUSED % quest):
                        do()
                    self.assertEqual(state(q), UNTOUCHED)
                # The stored stages and objectives are still there to read; nothing was dropped to make the quest run.
                row = c(f.runtime, quest)["record"]
                self.assertEqual((sorted(q.stages), q.objectives), ([x["Index"] for x in row["Stages"]], {o["Index"] for o in row["Objectives"]}))

    def test_the_playable_quest_started_before_and_does_not_with_a_fragment(self):
        plain = REAL.session(unresolved="explicit")
        plain.start_quest(plain.quests["TLM_WS_A1"])
        self.assertTrue(plain.quests["TLM_WS_A1"].running)
        s = changed(lambda r: self.content(r, "TLM_WS_A1")["vmadFragmentAndAliasMetadata"]["Fragments"].append({"Stage": 10})).session(unresolved="explicit")
        with self.assertRaisesRegex(sim.SimError, "its stages have script fragments, which run when a stage is set and which the engine does not run"):
            s.start_quest(s.quests["TLM_WS_A1"])
        self.assertFalse(s.quests["TLM_WS_A1"].running)
        self.assertEqual([a.ref for a in s.quests["TLM_WS_A1"].aliases.values() if a.fill], [None] * 7)      # and no alias was filled on the way


class ModeledQuestStateReads(unittest.TestCase):
    def test_running_and_highest_completed_stage_follow_existing_model_state(self):
        session = REAL.session(unresolved="explicit")
        quest = sim.Quest({"EditorId": "SyntheticStateRead102", "Flags": [],
                           "Stages": [{"Index": n, "CompleteQuest": False, "Items": 0} for n in (10, 20)],
                           "Objectives": []})
        self.assertFalse(session.n_quest_isrunning(quest, None))
        self.assertEqual(session.n_quest_getcurrentstageid(quest, None), 0)
        self.assertEqual(quest.done, [])
        # The existing stage operation starts the quest. Complete a lower stage
        # afterwards: the SDK specifies the highest completed ID, not last set.
        list(session.n_quest_setstage(quest, None, 20))
        list(session.n_quest_setstage(quest, None, 10))
        self.assertTrue(session.n_quest_isrunning(quest, None))
        self.assertEqual(quest.done, [20, 10])
        self.assertEqual(session.n_quest_getcurrentstageid(quest, None), 20)
        session.stop_quest(quest)
        self.assertFalse(session.n_quest_isrunning(quest, None))
        self.assertEqual(session.n_quest_getcurrentstageid(quest, None), 20)
        self.assertEqual(quest.done, [20, 10])
        other = sim.Quest({"EditorId": "OtherStateRead102", "Flags": [], "Stages": [], "Objectives": []})
        self.assertEqual(session.n_quest_getcurrentstageid(other, None), 0)
        self.assertFalse(session.n_quest_isrunning(other, None))

    def test_read_on_script_blocked_quest_does_not_allow_start_or_fill(self):
        session = REAL.session(unresolved="explicit")
        quest = session.quests["TLM_MQ01"]
        before = state(quest)
        self.assertFalse(session.n_quest_isrunning(quest, None))
        self.assertEqual(session.n_quest_getcurrentstageid(quest, None), 0)
        self.assertEqual(state(quest), before)
        with self.assertRaises(sim.SimError):
            session.start_quest(quest)
        self.assertFalse(quest.running)


class OneAttemptAtThePrologue(unittest.TestCase):
    def test_it_goes_as_far_as_the_engine_goes_and_stops_there(self):
        out = of.attempt_prologue(REAL)
        self.assertEqual(out["started by stored flags"], [])
        self.assertEqual(out["stopped at"], "TLM:OpeningPrologue line 104: Unresolved<owned Quest TLM_WS_Entry 00091C:TLMWorldSlice.esp>"
                                            ".IsRunning is not modelled by the stand-in")
        self.assertNotIn("returned", out)
        self.assertEqual((out["running after"], out["boxes answered"], out["messages shown"]), ([], [], []))

    def test_the_fixture_adds_no_native_to_the_engine(self):
        s = REAL.session(unresolved="explicit")
        natives = {n for n in dir(s) if n.startswith(("n_", "g_"))}
        self.assertEqual(natives, {n for n in dir(sim.Session) if n.startswith(("n_", "g_"))})
        self.assertIn("n_quest_getcurrentstageid", natives)  #102 core read only; not an adapter-native override
        for name in ("n_actor_getrace", "n_objectreference_say"):
            self.assertNotIn(name, natives)
        self.assertEqual(s.calls_on_none, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
