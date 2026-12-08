"""Finite-description Game.GetFormFromFile model; no installed-plugin or native-game claim."""
import json
import tempfile
import unittest
from pathlib import Path

from sim import Session, SimError

ROOT = Path(__file__).resolve().parents[2]
NATIVES = ROOT / "tools" / "papyrus_natives.json"
SOURCE = """Scriptname TLM:FormFileProbe extends Quest
Form result
Function Lookup(int localId, string filename)
 result = Game.GetFormFromFile(localId, filename)
EndFunction
"""


class LookupContract(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="tlm-formfile-")
        self.addCleanup(self.tmp.cleanup)
        folder = Path(self.tmp.name)
        (folder / "FormFileProbe.psc").write_text(SOURCE, encoding="utf-8")
        plugin = {"File": "Probe.esp", "Masters": ["Fallout4.esm"], "Records": [
            {"Type": "MiscItem", "EditorId": "OwnedItem", "FormKey": "000820:Probe.esp", "Model": None}],
            "Messages": [], "Npcs": [], "Cells": [], "Quests": [
            {"EditorId": "ProbeQuest", "FormKey": "000800:Probe.esp", "Flags": [],
             "Stages": [], "Objectives": [], "Aliases": [],
             "Scripts": [{"Name": "TLM:FormFileProbe", "Props": []}]}]}
        plugin["Cells"] = [{"EditorId": "SyntheticCell", "FormKey": "000840:Probe.esp", "Placed": [
            {"EditorId": "SyntheticPlaced", "FormKey": "000841:Probe.esp", "Base": "OwnedItem",
             "Kind": "PlacedObject", "Position": [0, 0, 0], "Rotation": [0, 0, 0],
             "InitiallyDisabled": False, "Primitive": None}]}]
        (folder / "plugin.json").write_text(json.dumps(plugin), encoding="utf-8")
        (folder / "vanilla.json").write_text(json.dumps([
            {"EditorId": "SyntheticVoice", "FormKey": "000830:Fallout4.esm", "Kind": "VoiceType"}]), encoding="utf-8")
        self.s = Session(folder, folder / "plugin.json", folder / "vanilla.json", NATIVES)
        self.inst = self.s.quests["ProbeQuest"].scripts[0]

    def native(self, name, args):
        call = self.s.native("game", None, None, name, args, {"inst": self.inst}, 1)
        try:
            next(call)
        except StopIteration as finished:
            return finished.value
        self.fail("lookup must not schedule a wait")

    def test_actual_script_receives_none_for_absent_private_addon(self):
        self.s.spawn(self.s.call(self.inst, self.inst.script.functions["lookup"],
                                [0x894, "TLMCommonwealthOpening141.esp"]), "lookup")
        self.s.run(1.0)
        self.assertIsNone(self.inst.vars["result"])
        self.assertEqual(len(self.s.forms), 2)  # own item and quest, no invented VoiceType

    def test_known_own_record_and_quest_keep_their_existing_identity(self):
        for local_id, eid in ((0x820, "OwnedItem"), (0x800, "ProbeQuest")):
            with self.subTest(eid=eid):
                self.assertIs(self.native("GetFormFromFile", [local_id, "pRoBe.EsP"]), self.s.forms[eid])

    def test_known_master_form_uses_explicit_formkey_not_editorid(self):
        expected = self.s.by_formkey["000830:Fallout4.esm"]
        self.assertIs(self.native("GetFormFromFile", [0x830, "FALLOUT4.ESM"]), expected)

    def test_placed_reference_and_cell_keep_exact_existing_identity(self):
        self.assertIs(self.native("GetFormFromFile", [0x841, "Probe.esp"]), self.s.placed["SyntheticPlaced"])
        self.assertIs(self.native("GetFormFromFile", [0x840, "Probe.esp"]), self.s.cells["syntheticcell"])

    def test_same_local_id_in_absent_file_is_not_an_alias_to_loaded_form(self):
        self.assertIsNone(self.native("GetFormFromFile", [0x820, "Absent.esp"]))

    def test_loaded_but_unexported_form_refuses_instead_of_inventing_absence(self):
        with self.assertRaisesRegex(SimError, "not exported"):
            self.native("GetFormFromFile", [0x894, "Probe.esp"])
        with self.assertRaisesRegex(SimError, "not exported"):
            self.native("GetFormFromFile", [0x894, "Fallout4.esm"])

    def test_missing_explicit_inventory_refuses(self):
        del self.s.plugin["Masters"]
        with self.assertRaisesRegex(SimError, "file inventory"):
            self.native("GetFormFromFile", [0x894, "Absent.esp"])

    def test_unsupported_id_and_filename_inputs_are_not_guessed(self):
        for form_id in (-1, 0x09000894, 1.0, True, "OwnedItem"):
            with self.subTest(form_id=form_id), self.assertRaises(SimError):
                self.native("GetFormFromFile", [form_id, "Probe.esp"])
        for filename in ("", "OwnedItem", "../Probe.esp", "C:/Probe.esp", "a\\Probe.esp", None):
            with self.subTest(filename=filename), self.assertRaises(SimError):
                self.native("GetFormFromFile", [0x820, filename])

    def test_wrong_arity_and_unknown_native_still_refuse(self):
        for args in ([], [0x820], [0x820, "Probe.esp", 0]):
            with self.subTest(args=args), self.assertRaisesRegex(SimError, "argument"):
                self.native("GetFormFromFile", args)
        with self.assertRaisesRegex(SimError, "not in tools/papyrus_natives"):
            self.native("GetFormFromFil", [0x820, "Probe.esp"])


if __name__ == "__main__":
    unittest.main()
