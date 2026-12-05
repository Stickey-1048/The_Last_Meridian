"""Bounded pinned070 entry admission; no simulated native/game success."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import opening_fixture as of
import entry_supplement105 as entry


class EntrySupplement105(unittest.TestCase):
    def test_only_sixth_quest_and_111th_alias_added_without_source_normalization(self):
        original = entry.load()
        base = of.load()
        fixture = of.Fixture(base.graph, base.runtime, original)
        self.assertEqual((len(base.quests), len(base.aliases)), (5, 110))
        self.assertEqual((len(fixture.quests), len(fixture.aliases)), (6, 111))
        self.assertIsNone(original["aliasTable"]["aliases"][0]["flags"])
        self.assertEqual(original["aliasTable"]["aliases"][0]["flagsRaw"], 0)
        self.assertEqual(fixture.aliases[(entry.KEY, 0)]["flags"], "0")
        self.assertIsNone(fixture.aliases[(entry.KEY, 0)]["storedFields"]["Flags"])
        description = fixture.describe()[0]
        quest = next(q for q in description["Quests"] if q["EditorId"] == "TLM_WS_Entry")
        self.assertEqual(quest["Flags"], ["RunOnce", "WarnOnAliasFillFailure"])
        self.assertEqual((quest["Stages"], quest["Objectives"], quest["Aliases"][0]["Flags"]), ([], [], []))
        self.assertEqual(base.runtime, of.load_runtime())

    def test_tampered_file_and_decoded_schema_identity_counts_flags_are_refused(self):
        source = entry.load()
        base = of.load()
        changes = [lambda x: x.update(schemaVersion=2), lambda x: x.update(extra=True),
                   lambda x: x["questContent"]["record"].update(formKey="00091D:TLMWorldSlice.esp"),
                   lambda x: x["aliasTable"].update(aliasCount=2),
                   lambda x: x["aliasTable"]["aliases"][0].update(flags="0"),
                   lambda x: x["aliasTable"]["aliases"][0].update(flagsRaw=False),
                   lambda x: x["aliasTable"]["aliases"][0]["storedFields"].update(Flags="None"),
                   lambda x: x["historicalPlugins"][2].update(sha256="0"*64)]
        for change in changes:
            with self.subTest(change=change):
                bad = copy.deepcopy(source)
                change(bad)
                with self.assertRaises(of.FixtureError):
                    of.Fixture(base.graph, base.runtime, bad)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"entry.json"
            path.write_bytes(Path(entry.__file__).with_name("entry91c105.json").read_bytes()+b" ")
            with self.assertRaises(ValueError):
                entry.load(path)

    def test_reads_do_not_authorize_quest_mutations_or_alias_events(self):
        session = of.load(entry_supplement=True).session(unresolved="explicit")
        quest = session.quests["TLM_WS_Entry"]
        self.assertFalse(session.n_quest_isrunning(quest, None))
        self.assertEqual(session.n_quest_getcurrentstageid(quest, None), 0)
        alias = quest.aliases[0]
        self.assertIsInstance(alias, of.UnresolvedAlias)
        for effect in [lambda: session.start_quest(quest), lambda: session.stop_quest(quest),
                       lambda: session.n_quest_setstage(quest,None,10),
                       lambda: session.n_quest_setobjectivedisplayed(quest,None,10),
                       lambda: session.n_quest_setobjectivecompleted(quest,None,10)]:
            with self.assertRaisesRegex(of.sim.SimError,"TLM_WS_Entry.*refused"):
                effect()
        self.assertTrue(alias.scripts)  # stored WorldEntryPlayer attachment retained
        with self.assertRaises(of.sim.SimError):
            session.send_event(alias.scripts[0],"OnPlayerLoadGame",[])
        for read in [lambda: session.n_alias_getreference(alias,None),
                     lambda: session.n_alias_getactorreference(alias,None),
                     lambda: session.cast(alias,"Actor",{"inst":alias.scripts[0]},1),
                     lambda: session.cast(alias.scripts[0],"Actor",{"inst":alias.scripts[0]},1)]:
            with self.assertRaises(of.sim.SimError):
                read()
        self.assertEqual((quest.running,quest.done,quest.displayed,session.messages_shown),(False,[],{},[]))

    def test_honest_attempt_next_blocker_and_old_no_supplement_refusal(self):
        old = of.attempt_prologue(of.load())
        new = of.attempt_prologue(of.load(entry_supplement=True))
        self.assertIn("Unresolved<owned Quest TLM_WS_Entry",old["stopped at"])
        self.assertIn("n_quest_start on TLM_OpeningPrologue is refused",new["stopped at"])
        for alias in (0,1,2):
            self.assertIn("TLM:OpeningPrologueInteract on alias %d" % alias,new["stopped at"])
        self.assertEqual((new["running after"],new["boxes answered"],new["messages shown"]),([],[],[]))


if __name__ == "__main__":
    unittest.main()
