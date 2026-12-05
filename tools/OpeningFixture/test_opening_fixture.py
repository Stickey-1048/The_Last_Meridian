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
        for name in ("n_actor_getrace", "n_objectreference_say", "n_quest_getcurrentstageid"):
            self.assertNotIn(name, natives)
        self.assertEqual(s.calls_on_none, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
