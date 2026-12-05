"""The binding-graph reader and validator (binding_graph.py) against the
export as published, and against copies of it damaged one thing at a time.

The expected values written out here are the export's own, as the handoff
(docs/development/PRIVATE_OPENING_BINDING_HANDOFF_050.md) states them or as the
export holds them; none is made up. NOT A GAME TEST: nothing here plays a
recording, makes an actor or says a line is heard.
"""
import copy
import hashlib
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import binding_graph as bg                                      # noqa: E402
from binding_graph import Graph, GraphError                     # noqa: E402

LEGACY = ("000847:TheLastMeridian.esp", "TLM:Act1Walk")
CURRENT = ("0008FD:TLMWorldSlice.esp", "TLM:Act1Walk")
PROLOGUE = ("000B58:TLMWorldSlice.esp", "TLM:OpeningPrologue")
# The nine bindings the current source added, as the export holds them.
NINE = {
    CURRENT: {"NativePritchardDispatchTopic195": "000B9A:TLMWorldSlice.esp",
              "DunmoreRecordedVoice": "000884:TLMCommonwealthOpening141.esp",
              "RecordedInquiryOffer": "000B86:TLMWorldSlice.esp",
              "RecordedInquiryOfferDead": "000B87:TLMWorldSlice.esp",
              "RecordedAdaInquiryHistory": "000886:TLMCommonwealthOpening141.esp",
              "RecordedAdaInquirySeconds": 13.84,
              "RecordedDunmoreYield": "000B9D:TLMWorldSlice.esp"},
    PROLOGUE: {"RecordedGanttCaseInstruction": "000B84:TLMWorldSlice.esp",
               "RecordedGanttWhoPritchard": "000B98:TLMWorldSlice.esp"},
}
REAL = bg.load()


def damaged(change):
    """A graph from a copy of the export's data with one thing changed."""
    parts = [copy.deepcopy(x) for x in (REAL.bindings, REAL.provenance, REAL.recordings, REAL.sdk)]
    change(*parts)
    return Graph(parts[0], parts[1], parts[2], parts[3], REAL.handoff, REAL.file_forms)


def att(bindings, key):
    return [a for a in bindings["attachments"] if (a["quest"]["formKey"], a["script"]) == key][0]


def prop(bindings, key, name):
    return [p for p in att(bindings, key)["properties"] if p["name"] == name][0]


def link(key):
    """A link to an owned record, as the export writes one."""
    return {"formKey": key, "ownedEditorId": REAL.index[key]["editorId"], "stockIdentifierOnly": False}


def error_codes(graph):
    return sorted({f.code for f in bg.errors(bg.validate(graph))})


class TheExportAsPublished(unittest.TestCase):
    def setUp(self):
        self.finds = bg.validate(REAL)

    def test_it_reads_whole_and_agrees_with_itself_and_the_source(self):
        self.assertEqual(bg.errors(self.finds), [])
        self.assertEqual(REAL.load_order, ["TheLastMeridian.esp", "TLMWorldSlice.esp", "TLMCommonwealthOpening141.esp"])
        self.assertEqual((len(REAL.index), len(REAL.descriptors), len(REAL.recordings["recordings"]), len(REAL.sdk["declarations"])),
                         (146, 34, 22, 4))

    def test_three_attachments_each_by_its_quest_and_script(self):
        self.assertEqual(sorted(REAL.attachments), sorted([LEGACY, CURRENT, PROLOGUE]))
        self.assertEqual([len(REAL.attachment(*k).properties) for k in (LEGACY, CURRENT, PROLOGUE)], [106, 128, 33])
        self.assertEqual(sum(len(a.properties) for a in REAL.attachments.values()), 267)
        self.assertEqual([REAL.attachment(*k).quest_editor_id for k in (LEGACY, CURRENT, PROLOGUE)],
                         ["TLM_A1", "TLM_WS_A1", "TLM_OpeningPrologue"])
        self.assertEqual([REAL.attachment(*k).winning_plugin for k in (LEGACY, CURRENT, PROLOGUE)],
                         ["TheLastMeridian.esp", "TLMCommonwealthOpening141.esp", "TLMCommonwealthOpening141.esp"])

    def test_a_script_name_alone_finds_no_one_attachment(self):
        self.assertEqual(REAL.quests_carrying("TLM:Act1Walk"), [LEGACY[0], CURRENT[0]])
        self.assertEqual(REAL.quests_carrying("TLM:OpeningPrologue"), [PROLOGUE[0]])
        for quest, script in ((LEGACY[0], "TLM:OpeningPrologue"), (PROLOGUE[0], "TLM:Act1Walk"), ("TLM_A1", "TLM:Act1Walk"),
                              ("TLM:Act1Walk", "TLM:Act1Walk")):
            with self.subTest(quest=quest, script=script), self.assertRaises(GraphError):
                REAL.attachment(quest, script)
        with self.assertRaises(TypeError):
            REAL.attachment("TLM:Act1Walk")                   # there is no lookup by script alone

    def test_the_two_act1walk_quests_are_not_one(self):
        old, new = REAL.attachment(*LEGACY).by_name(), REAL.attachment(*CURRENT).by_name()
        self.assertEqual(old["PritchardOriginalVoice"]["target"], {"formKey": "023323:Fallout4.esm", "ownedEditorId": None, "stockIdentifierOnly": True})
        self.assertEqual(new["PritchardOriginalVoice"]["target"], link("000B88:TLMWorldSlice.esp"))
        self.assertEqual(REAL.index["000B88:TLMWorldSlice.esp"]["editorId"], "TLM_PRIVATE_VT_PritchardNoDefaultDialogue")
        # Each quest's own aliases: the older attachment points into the older quest, the playable one into its own.
        self.assertEqual((old["Alias_Pritchard"]["target"]["formKey"], new["Alias_Pritchard"]["target"]["formKey"]), (LEGACY[0], CURRENT[0]))
        self.assertEqual(sorted(set(new) - set(old)).__len__(), 22)
        self.assertEqual(set(old) - set(new), set())

    def test_the_older_quest_is_incomplete_for_the_source_and_kept(self):
        old = bg.completeness(REAL, REAL.attachment(*LEGACY))
        self.assertEqual((old["declared"], old["bound"], old["complete"], len(old["unbound"])), (128, 106, False, 22))
        for name in NINE[CURRENT]:
            self.assertIn(name, old["unbound"])
        self.assertEqual(old["unbound"]["RecordedAdaInquirySeconds"], "0.0")           # a number left unbound is 0, not None
        self.assertEqual(old["unbound"]["NativePritchardDispatchTopic195"], "None")
        # Incomplete is not wrong: what it does bind is sound, and it stays in the graph.
        self.assertEqual(bg.errors(bg.check_attachment(REAL, REAL.attachment(*LEGACY))), [])
        self.assertIn(LEGACY, REAL.attachments)

    def test_the_playable_quest_and_the_prologue_are_complete(self):
        for key, count in ((CURRENT, 128), (PROLOGUE, 33)):
            c = bg.completeness(REAL, REAL.attachment(*key))
            self.assertEqual((c["declared"], c["bound"], c["complete"], c["unbound"]), (count, count, True, {}))

    def test_the_nine_new_bindings_are_what_the_export_holds(self):
        kinds = {"NativePritchardDispatchTopic195": "DialogTopicBinaryOverlay", "DunmoreRecordedVoice": "VoiceTypeBinaryOverlay"}
        for key, wanted in NINE.items():
            bound = REAL.attachment(*key).by_name()
            for name, value in wanted.items():
                with self.subTest(name=name):
                    if name == "RecordedAdaInquirySeconds":
                        self.assertEqual((bound[name]["type"], bound[name]["value"]), ("float", 13.84))
                        continue
                    self.assertEqual((bound[name]["type"], bound[name]["target"]["formKey"], bound[name]["alias"]), ("object", value, -1))
                    self.assertEqual(REAL.index[value]["type"], kinds.get(name, "SoundDescriptorBinaryOverlay"))
        self.assertEqual(sum(len(v) for v in NINE.values()), 9)

    def test_adas_account_is_as_long_as_its_clip(self):
        record, row = REAL.recording_for(NINE[CURRENT]["RecordedAdaInquiryHistory"])
        self.assertEqual(record["editorId"], "TLM_SOUND_AdaInquiryHistory013")
        self.assertEqual((row["path"], row["durationSeconds"], row["frames"] / row["sampleRate"]),
                         ("Sound/FX/MeridianRecordings/ada_inquiry_history.wav", 13.84, 13.84))
        self.assertEqual(REAL.attachment(*CURRENT).by_name()["RecordedAdaInquirySeconds"]["value"], row["durationSeconds"])

    def test_the_native_line_is_a_topic_of_the_playable_quest_with_its_one_response(self):
        topic = REAL.descriptors["000B9A:TLMWorldSlice.esp"]["record"]
        self.assertEqual(topic["Quest"]["formKey"], CURRENT[0])
        self.assertEqual([r["formKey"] for r in topic["Responses"]], ["000B9B:TLMWorldSlice.esp"])
        self.assertEqual(REAL.index["000B9B:TLMWorldSlice.esp"]["type"], "DialogResponsesBinaryOverlay")

    def test_every_recording_is_the_products_and_each_clip_fits_its_budget(self):
        self.assertEqual([f for f in self.finds if f.code in ("recording", "recording-budget", "sound-file", "recording-length") and f.kind == "error"], [])
        notes = {f.where.split(".")[-1]: f.text for f in self.finds if f.kind == "note" and f.code == "recording-budget"}
        self.assertIn("the clip is 6.0 seconds; the script allows it 6.25", notes["RecordedDunmoreHold"])
        _, hold = REAL.recording_for(REAL.attachment(*CURRENT).by_name()["RecordedDunmoreHold"]["target"]["formKey"])
        self.assertEqual((hold["path"], hold["durationSeconds"]), ("Sound/FX/MeridianRecordings/dunmore_hold.wav", 6.0))
        self.assertEqual(bg.recording_budgets("TLM:Act1Walk")["RecordedDunmoreHold"], [6.25])

    def test_what_the_export_does_not_say_is_reported_and_not_filled_in(self):
        unknown = {}
        for f in self.finds:
            if f.kind == "unknown":
                unknown[f.code] = unknown.get(f.code, 0) + 1
        self.assertEqual({k: unknown[k] for k in ("stock-type", "template-inheritance", "actor-state", "native-behaviour")},
                         {"stock-type": 11, "template-inheritance": 2, "actor-state": 2, "native-behaviour": 4})
        self.assertGreater(unknown["alias-fill"], 0)
        self.assertEqual(sorted(unknown), ["actor-state", "alias-fill", "native-behaviour", "stock-type", "template-inheritance"])
        # The sheriff's record names a voice of the game's; that is the record's field and is reported as such.
        sheriff = REAL.descriptors["00083A:TheLastMeridian.esp"]["record"]
        self.assertEqual(sheriff["Voice"], {"formKey": "023324:Fallout4.esm", "ownedEditorId": None, "stockIdentifierOnly": True})
        self.assertTrue(any(f.code == "template-inheritance" and f.where == "00083A:TheLastMeridian.esp" for f in self.finds))
        # Nothing in the graph is an actor, a voice in use, an alias's contents or a playback.
        for word in ("actor", "actors", "playing", "talking", "alias_contents", "world"):
            self.assertFalse(hasattr(REAL, word), word)

    def test_the_four_interfaces_are_declarations_and_no_more(self):
        self.assertEqual(sorted("%s.%s" % (d["declaringType"], d["method"]) for d in REAL.sdk["declarations"]),
                         ["Actor.GetRace", "ObjectReference.Say", "Quest.IsActive", "Quest.SetActive"])
        self.assertEqual(len([f for f in self.finds if f.code == "native-behaviour" and f.kind == "unknown"]), 4)

    def test_the_report_says_which_quest_is_complete(self):
        text = bg.report(REAL)
        self.assertIn("TLM:Act1Walk on 000847:TheLastMeridian.esp (TLM_A1), winning plugin TheLastMeridian.esp\n"
                      "  bound 106 of the 128 properties the source declares now: INCOMPLETE for the current source, 22 unbound", text)
        self.assertIn("TLM:Act1Walk on 0008FD:TLMWorldSlice.esp (TLM_WS_A1), winning plugin TLMCommonwealthOpening141.esp\n"
                      "  bound 128 of the 128 properties the source declares now: COMPLETE", text)
        self.assertIn("unbound: RecordedAdaInquirySeconds (is 0.0 when the game runs)", text)
        self.assertIn("errors: 0", text)


def temp_copy():
    folder = Path(tempfile.mkdtemp(prefix="tlm-binding-graph-")) / "export"
    shutil.copytree(bg.EXPORT, folder)
    return folder


def edit_json(folder, name, change):
    data = json.loads((folder / name).read_text())
    change(data)
    (folder / name).write_text(json.dumps(data, indent=2) + "\n")


def test_only_pins(folder):
    """Coherent pins for a CHANGED TEMPORARY COPY, so that a test can get past
    the pins to the check it is about. Only ever under the temporary folder:
    the repository's provenance, and every pin of the product, stay as they are."""
    assert str(folder).startswith(tempfile.gettempdir()) and folder != bg.EXPORT, folder
    p = json.loads((folder / "provenance.json").read_text())
    for name in bg.DATA_FILES:
        lf = (folder / name).read_bytes().replace(b"\r\n", b"\n")
        crlf = lf.replace(b"\n", b"\r\n")
        (folder / name).write_bytes(lf)
        sha = [hashlib.sha256(x).hexdigest().upper() for x in (lf, crlf)]
        p["files"][name], p["rawExportFiles"][name] = sha
        p["fileRepresentations"][name].update(canonicalLFSHA256=sha[0], exportedCRLFSHA256=sha[1], canonicalLFBytes=len(lf), exportedCRLFBytes=len(crlf))
        if name == "bindings.json":
            p["subset"].update(publishedSubsetSHA256=sha[0], rawExportSubsetSHA256=sha[1], subsetBytes=len(lf), rawExportSubsetBytes=len(crlf))
    (folder / "provenance.json").write_text(json.dumps(p, indent=2) + "\n")


class TheFilesAndTheirPins(unittest.TestCase):
    PRODUCTION = hashlib.sha256((bg.EXPORT / "provenance.json").read_bytes()).hexdigest()

    def tearDown(self):
        self.assertEqual(hashlib.sha256((bg.EXPORT / "provenance.json").read_bytes()).hexdigest(), self.PRODUCTION)

    def test_the_repository_holds_the_canonical_form_of_each_file(self):
        self.assertEqual(REAL.file_forms, {name: bg.CANONICAL for name in bg.DATA_FILES})
        self.assertEqual([f for f in bg.validate(REAL) if f.code == "line-ends"], [])
        self.assertEqual(bg.file_pins(REAL.provenance)["bindings.json"],
                         {bg.CANONICAL: ("4C050105406B5FAB0435FEBBB0EA9BDB956C24307E79E206BAF5B1C534D2F3A6", 261718),
                          bg.EXPORTED: ("D4506F5498D0515236607E7C519BE0770E97CF44C9CA244ECF72B576704C06FB", 269944)})
        self.assertEqual((REAL.provenance["schema"], REAL.provenance["subset"]["subsetBytes"], REAL.provenance["subset"]["rawExportSubsetBytes"]),
                         (2, 261718, 269944))

    def test_the_exported_crlf_form_is_the_other_approved_one_and_is_said(self):
        folder = temp_copy()
        for name in bg.DATA_FILES:
            (folder / name).write_bytes((folder / name).read_bytes().replace(b"\n", b"\r\n"))
        g = bg.load(folder)
        self.assertEqual(g.file_forms, {name: bg.EXPORTED for name in bg.DATA_FILES})
        finds = bg.validate(g)
        self.assertEqual(bg.errors(finds), [])
        self.assertEqual(sorted(f.where for f in finds if f.code == "line-ends"), sorted(bg.DATA_FILES))
        self.assertEqual(sum(len(a.properties) for a in g.attachments.values()), 267)
        # One file in each form is still each file in an approved form.
        (folder / "bindings.json").write_bytes((folder / "bindings.json").read_bytes().replace(b"\r\n", b"\n"))
        self.assertEqual(bg.load(folder).file_forms["bindings.json"], bg.CANONICAL)

    def test_bytes_that_are_neither_approved_form_are_refused(self):
        def change(name, how):
            def do(folder):
                (folder / name).write_bytes(how((folder / name).read_bytes()))
            return do
        crlf = lambda raw: raw.replace(b"\n", b"\r\n")                                     # noqa: E731
        cases = {
            "one digit": change("bindings.json", lambda raw: raw.replace(b"13.84", b"13.85", 1)),
            "a trailing space": change("sdk-interfaces.json", lambda raw: raw + b" "),
            "a trailing line": change("bindings.json", lambda raw: raw + b"\n"),
            "no last line end": change("bindings.json", lambda raw: raw.rstrip(b"\n")),
            "one CRLF in the LF file": change("recording-metadata.json", lambda raw: raw.replace(b"\n", b"\r\n", 1)),
            "one LF in the CRLF file": change("recording-metadata.json", lambda raw: crlf(raw).replace(b"\r\n", b"\n", 1)),
            "CR line ends": change("sdk-interfaces.json", lambda raw: raw.replace(b"\n", b"\r")),
            "a byte-order mark": change("bindings.json", lambda raw: b"\xef\xbb\xbf" + raw),
            "the same data written out close": lambda folder: (folder / "sdk-interfaces.json").write_text(
                json.dumps(json.loads((folder / "sdk-interfaces.json").read_text()))),
        }
        for what, do in cases.items():
            with self.subTest(what=what):
                folder = temp_copy()
                do(folder)
                with self.assertRaisesRegex(GraphError, "neither approved form"):
                    bg.load(folder)

    def test_a_missing_or_unreadable_file_is_refused(self):
        for what, do in (("missing data", lambda f: (f / "recording-metadata.json").unlink()),
                         ("missing provenance", lambda f: (f / "provenance.json").unlink()),
                         ("provenance not JSON", lambda f: (f / "provenance.json").write_text("{")),
                         ("provenance a list", lambda f: (f / "provenance.json").write_text("[]"))):
            with self.subTest(what=what):
                folder = temp_copy()
                do(folder)
                with self.assertRaises(GraphError):
                    bg.load(folder)

    def test_only_schema_two_is_read(self):
        def gone(p):
            del p["schema"]
        for what, do in (("1", lambda p: p.update(schema=1)), ("3", lambda p: p.update(schema=3)), ("the text 2", lambda p: p.update(schema="2")),
                         ("2.0", lambda p: p.update(schema=2.0)), ("true", lambda p: p.update(schema=True)), ("none", gone)):
            with self.subTest(schema=what):
                folder = temp_copy()
                edit_json(folder, "provenance.json", do)
                with self.assertRaisesRegex(GraphError, "only schema 2 is read"):
                    bg.load(folder)

        def as_schema_one_was(p):                  # CRLF pins alone in `files`, no table of forms
            p["schema"], p["files"] = 1, p.pop("rawExportFiles")
            del p["fileRepresentations"]
        folder = temp_copy()
        edit_json(folder, "provenance.json", as_schema_one_was)
        with self.assertRaisesRegex(GraphError, "schema 1 pinned the CRLF export bytes alone and is not supported"):
            bg.load(folder)

    def test_a_table_of_forms_that_does_not_hold_together_is_refused(self):
        name = "bindings.json"

        def rep(p):
            return p["fileRepresentations"][name]

        def swapped(p):
            rep(p)["canonicalLFSHA256"], rep(p)["exportedCRLFSHA256"] = rep(p)["exportedCRLFSHA256"], rep(p)["canonicalLFSHA256"]

        def another_content_for_the_export(p):     # coherent with itself, and not the same content as the LF file
            rep(p)["exportedCRLFSHA256"] = p["rawExportFiles"][name] = "A" * 64

        cases = {
            "a file not pinned": (lambda p: p["files"].pop("sdk-interfaces.json"), "does not name exactly the three data files"),
            "a fourth file pinned": (lambda p: p["rawExportFiles"].update({"extra.json": "A" * 64}), "does not name exactly the three data files"),
            "no table of forms": (lambda p: p.pop("fileRepresentations"), "fileRepresentations is missing"),
            "a table that is a list": (lambda p: p.update(fileRepresentations=[]), "fileRepresentations is list"),
            "a form more": (lambda p: rep(p).update(strippedSHA256="A" * 64), "not exactly"),
            "a field less": (lambda p: rep(p).pop("conversion"), "not exactly"),
            "a count that is text": (lambda p: rep(p).update(canonicalLFBytes="261718"), "canonicalLFBytes is str"),
            "a count that is true": (lambda p: rep(p).update(exportedCRLFBytes=True), "exportedCRLFBytes is bool"),
            "a hash in small letters": (lambda p: rep(p).update(canonicalLFSHA256=rep(p)["canonicalLFSHA256"].lower()), "not a SHA-256 and a byte count"),
            "the two forms swapped": (swapped, "is not the hash provenance.json.files gives"),
            "files says another hash": (lambda p: p["files"].update({name: "B" * 64}), "is not the hash provenance.json.files gives"),
            "rawExportFiles says another hash": (lambda p: p["rawExportFiles"].update({name: "B" * 64}), "is not the hash provenance.json.rawExportFiles gives"),
            "one byte off": (lambda p: rep(p).update(canonicalLFBytes=261717), "neither approved form"),
            "a CRLF form no longer than the LF": (lambda p: rep(p).update(exportedCRLFBytes=261718), "not an LF file and its longer CRLF form"),
            "two pins of two contents": (another_content_for_the_export, "the two pins are not one content"),
        }
        for what, (do, said) in cases.items():
            with self.subTest(what=what):
                folder = temp_copy()
                edit_json(folder, "provenance.json", do)
                with self.assertRaisesRegex(GraphError, re.escape(said)):
                    bg.load(folder)

    def test_a_changed_copy_is_refused_until_a_test_pins_it_and_then_its_content_is_checked(self):
        def a_longer_account(b):
            prop(b, CURRENT, "RecordedAdaInquirySeconds")["value"] = 13.85

        def text_for_a_mark(b):
            prop(b, LEGACY, "PritchardOriginalVoice")["target"]["stockIdentifierOnly"] = "false"

        for change, code in ((a_longer_account, "recording-length"), (text_for_a_mark, "stock-flag")):
            with self.subTest(change=change.__name__):
                folder = temp_copy()
                edit_json(folder, "bindings.json", change)
                with self.assertRaisesRegex(GraphError, "neither approved form"):
                    bg.load(folder)
                test_only_pins(folder)
                self.assertEqual(error_codes(bg.load(folder)), [code])

        def a_row_with_no_key(b):
            del b["ownedWinningIndex"][3]["formKey"]

        def no_record(b):
            b["descriptors"][5] = None

        for change, said in ((a_row_with_no_key, "bindings.json.ownedWinningIndex[3].formKey is missing"),
                             (no_record, "bindings.json.descriptors[5] is NoneType")):
            with self.subTest(change=change.__name__):
                folder = temp_copy()
                edit_json(folder, "bindings.json", change)
                test_only_pins(folder)
                with self.assertRaisesRegex(GraphError, re.escape(said)):
                    bg.load(folder)


class MisshapenData(unittest.TestCase):
    """Nesting that is not what the export's is. Each is a GraphError that says
    where, or a finding; none is a KeyError, TypeError or AttributeError."""

    def test_a_place_that_holds_the_wrong_thing_is_named(self):
        def sound(b):
            return [d for d in b["descriptors"] if "SoundFiles" in d["record"]][0]["record"]

        def rec(r):
            return r["recordings"][2]

        cases = {
            "ownedWinningIndex[3].formKey is missing": lambda b, p, r, s: b["ownedWinningIndex"][3].pop("formKey"),
            "ownedWinningIndex[3] is NoneType": lambda b, p, r, s: b["ownedWinningIndex"].__setitem__(3, None),
            "bindings.json.ownedWinningIndex is dict": lambda b, p, r, s: b.update(ownedWinningIndex={}),
            "ownedWinningIndex[0].type is int": lambda b, p, r, s: b["ownedWinningIndex"][0].update(type=7),
            "ownedWinningIndex[0].editorId is int": lambda b, p, r, s: b["ownedWinningIndex"][0].update(editorId=7),
            "ownedWinningIndex[0].winningPlugin is list": lambda b, p, r, s: b["ownedWinningIndex"][0].update(winningPlugin=["TLMWorldSlice.esp"]),
            "descriptors[5] is NoneType": lambda b, p, r, s: b["descriptors"].__setitem__(5, None),
            "descriptors[5] is str": lambda b, p, r, s: b["descriptors"].__setitem__(5, "000886:TLMCommonwealthOpening141.esp"),
            "descriptors[5].record is list": lambda b, p, r, s: b["descriptors"][5].update(record=[]),
            "descriptors[5].record.formKey is missing": lambda b, p, r, s: b["descriptors"][5]["record"].pop("formKey"),
            "descriptors[5].provenance is list": lambda b, p, r, s: b["descriptors"][5].update(provenance=["x"]),
            "bindings.json.descriptors is missing": lambda b, p, r, s: b.pop("descriptors"),
            ".record.SoundFiles is str": lambda b, p, r, s: sound(b).update(SoundFiles="data\\Sound\\a.wav"),
            ".record.SoundFiles[0] is NoneType": lambda b, p, r, s: sound(b).update(SoundFiles=[None]),
            "attachments[1].properties is dict": lambda b, p, r, s: att(b, CURRENT).update(properties={}),
            "attachments[1].properties is NoneType": lambda b, p, r, s: att(b, CURRENT).update(properties=None),
            "attachments[1].properties is str": lambda b, p, r, s: att(b, CURRENT).update(properties="RecordedDunmoreYield"),
            "attachments[1].properties[4] is str": lambda b, p, r, s: att(b, CURRENT)["properties"].__setitem__(4, "RecordedDunmoreYield"),
            "].name is list": lambda b, p, r, s: prop(b, CURRENT, "RecordedDunmoreYield").update(name=["RecordedDunmoreYield"]),
            "].name is missing": lambda b, p, r, s: prop(b, CURRENT, "RecordedDunmoreYield").pop("name"),
            "].type is NoneType": lambda b, p, r, s: prop(b, CURRENT, "RecordedDunmoreYield").update(type=None),
            "].type is list": lambda b, p, r, s: prop(b, CURRENT, "RecordedDunmoreYield").update(type=["object"]),
            "bindings.json.attachments is NoneType": lambda b, p, r, s: b.update(attachments=None),
            "attachments[2] is list": lambda b, p, r, s: b["attachments"].__setitem__(2, []),
            "attachments[1].quest is str": lambda b, p, r, s: att(b, CURRENT).update(quest=CURRENT[0]),
            "attachments[1].quest.formKey is int": lambda b, p, r, s: att(b, CURRENT)["quest"].update(formKey=2301),
            "attachments[1].script is empty": lambda b, p, r, s: att(b, CURRENT).update(script=""),
            "attachments[1].script is NoneType": lambda b, p, r, s: att(b, CURRENT).update(script=None),
            "attachments[1].winningPlugin is list": lambda b, p, r, s: att(b, CURRENT).update(winningPlugin=[]),
            "attachments[1].provenance is NoneType": lambda b, p, r, s: att(b, CURRENT).update(provenance=None),
            "plugins[1] is str": lambda b, p, r, s: b["plugins"].__setitem__(1, "TLMWorldSlice.esp"),
            "plugins[1].masters is str": lambda b, p, r, s: b["plugins"][1].update(masters="Fallout4.esm"),
            "plugins[1].file is missing": lambda b, p, r, s: b["plugins"][1].pop("file"),
            "bindings.json.loadOrder is str": lambda b, p, r, s: b.update(loadOrder="TheLastMeridian.esp"),
            "bindings.json.loadOrder[1] is NoneType": lambda b, p, r, s: b["loadOrder"].__setitem__(1, None),
            "bindings.json.loadOrder is missing": lambda b, p, r, s: b.clear(),
            "bindings.json.exportProvenance is list": lambda b, p, r, s: b.update(exportProvenance=[]),
            "provenance.json.subset is list": lambda b, p, r, s: p.update(subset=[]),
            "recording-metadata.json.recordings is NoneType": lambda b, p, r, s: r.update(recordings=None),
            "recordings[2] is list": lambda b, p, r, s: r["recordings"].__setitem__(2, []),
            "recordings[2].path is NoneType": lambda b, p, r, s: rec(r).update(path=None),
            "recordings[2].durationSeconds is str": lambda b, p, r, s: rec(r).update(durationSeconds="6.0"),
            "recordings[2].durationSeconds is bool": lambda b, p, r, s: rec(r).update(durationSeconds=True),
            "recordings[2].durationSeconds is missing": lambda b, p, r, s: rec(r).pop("durationSeconds"),
            "recordings[2].durationSeconds is not a finite number": lambda b, p, r, s: rec(r).update(durationSeconds=float("nan")),
            "sdk-interfaces.json.declarations is dict": lambda b, p, r, s: s.update(declarations={}),
            "declarations[0] is str": lambda b, p, r, s: s["declarations"].__setitem__(0, "Function Say() native"),
        }
        for said, change in cases.items():
            with self.subTest(said=said), self.assertRaisesRegex(GraphError, re.escape(said)):
                damaged(change)

    def test_a_file_that_is_not_an_object_at_all(self):
        for i, said in enumerate(("bindings.json is list", "provenance.json is NoneType", "recording-metadata.json is str", "sdk-interfaces.json is int")):
            parts = [REAL.bindings, REAL.provenance, REAL.recordings, REAL.sdk]
            parts[i] = ([], None, "recordings", 4)[i]
            with self.subTest(said=said), self.assertRaisesRegex(GraphError, re.escape(said)):
                Graph(*parts)
        with self.assertRaisesRegex(GraphError, "the source handoff is list"):
            Graph(REAL.bindings, REAL.provenance, REAL.recordings, REAL.sdk, [])

    def test_a_graph_made_directly_from_a_misshapen_pin_table_is_refused_as_a_loaded_one_is(self):
        def rep(p):
            return p["fileRepresentations"]
        cases = {
            "provenance.json.fileRepresentations is list": lambda p: p.update(fileRepresentations=["x"]),
            "provenance.json.fileRepresentations is NoneType": lambda p: p.update(fileRepresentations=None),
            "provenance.json.fileRepresentations is str": lambda p: p.update(fileRepresentations="bindings.json"),
            "provenance.json.fileRepresentations is missing": lambda p: p.pop("fileRepresentations"),
            "provenance.json.fileRepresentations does not name exactly the three data files": lambda p: p.update(fileRepresentations={}),
            "provenance.json.fileRepresentations.bindings.json is list": lambda p: rep(p).update({"bindings.json": ["x"]}),
            "provenance.json.fileRepresentations.bindings.json is NoneType": lambda p: rep(p).update({"bindings.json": None}),
            "provenance.json.fileRepresentations.sdk-interfaces.json is str": lambda p: rep(p).update({"sdk-interfaces.json": "x"}),
            "fileRepresentations.bindings.json.canonicalLFBytes is list": lambda p: rep(p)["bindings.json"].update(canonicalLFBytes=[261718]),
            "provenance.json.files is list": lambda p: p.update(files=["x"]),
            "provenance.json.rawExportFiles is str": lambda p: p.update(rawExportFiles="x"),
            "provenance.json.rawExportFiles is missing": lambda p: p.pop("rawExportFiles"),
            "only schema 2 is read": lambda p: p.update(schema=1),
        }
        for said, change in cases.items():
            with self.subTest(said=said), self.assertRaisesRegex(GraphError, re.escape(said)):
                bg.validate(damaged(lambda b, p, r, s, change=change: change(p)))
        # What says which form each file was read in is held to the same two words.
        for forms in (["bindings.json"], "canonical LF", {"bindings.json": "as pinned"}, {"notes.json": bg.CANONICAL}, {"bindings.json": None}):
            with self.subTest(forms=forms), self.assertRaises(GraphError):
                Graph(REAL.bindings, REAL.provenance, REAL.recordings, REAL.sdk, REAL.handoff, forms)
        made = Graph(REAL.bindings, REAL.provenance, REAL.recordings, REAL.sdk)            # and a whole one, made directly, is checked
        self.assertEqual(bg.errors(bg.validate(made)), [])

    def test_a_misshapen_link_or_value_is_a_finding_about_that_property(self):
        cases = (
            ("RecordedDunmoreYield", lambda q: q.update(target="000B9D:TLMWorldSlice.esp"), "link-shape"),
            ("RecordedDunmoreYield", lambda q: q.update(target=None), "link-shape"),
            ("RecordedDunmoreYield", lambda q: q.pop("target"), "link-shape"),
            ("RecordedDunmoreYield", lambda q: q.update(target=["000B9D:TLMWorldSlice.esp"]), "link-shape"),
            ("RecordedDunmoreYield", lambda q: q["target"].pop("formKey"), "link-shape"),
            ("RecordedDunmoreYield", lambda q: q["target"].update(formKey=["000B9D:TLMWorldSlice.esp"]), "form-key"),
            ("RecordedDunmoreYield", lambda q: q["target"].update(formKey=None), "form-key"),
            ("RecordedDunmoreYield", lambda q: q.pop("alias"), "alias-number"),
            ("RecordedAdaInquiryHistory", lambda q: q.update(target=5), "link-shape"),
            # Not a number, and so not the clip's length either: both are said.
            ("RecordedAdaInquirySeconds", lambda q: q.pop("value"), "recording-length scalar-value"),
            ("RecordedAdaInquirySeconds", lambda q: q.update(value={"seconds": 13.84}), "recording-length scalar-value"),
            ("HelpCast", lambda q: q["value"].__setitem__(1, None), "link-shape"),
            ("HelpCast", lambda q: q["value"].__setitem__(1, "alias 18"), "link-shape"),
            ("HelpCast", lambda q: q.update(value="none"), "property-type"),
            ("HelpCast", lambda q: q.pop("value"), "property-type"),
        )
        for i, (name, change, code) in enumerate(cases):
            def do(b, *_, name=name, change=change):
                change(prop(b, CURRENT, name))
            with self.subTest(case=i, name=name):
                g = damaged(do)
                finds = bg.errors(bg.validate(g))
                self.assertEqual(sorted({f.code for f in finds}), code.split())
                self.assertTrue(all(f.where.split(".")[-1].split("[")[0] == name for f in finds), finds)

    def test_a_recording_with_no_frames_or_rate_is_a_finding(self):
        for field, value in (("frames", None), ("sampleRate", 0), ("sampleRate", "48000"), ("frames", [1])):
            def do(b, p, r, s, field=field, value=value):
                r["recordings"][2][field] = value
            with self.subTest(field=field, value=value):
                self.assertEqual(error_codes(damaged(do)), ["recording"])


class TheMarkOfTheGamesOwnRecords(unittest.TestCase):
    """stockIdentifierOnly is exactly true or exactly false. Text, a number, null
    or nothing is neither, whatever it would count as in an `if`."""
    _ABSENT = object()
    NOT_A_MARK = ("false", "true", "False", "", 0, 1, None, [], _ABSENT)

    def mark(self, key, name, value):
        def do(b, *_):
            target = prop(b, key, name)["target"]
            if value is self._ABSENT:
                del target["stockIdentifierOnly"]
            else:
                target["stockIdentifierOnly"] = value
        return damaged(do)

    def test_a_record_of_the_games_marked_with_anything_else_is_not_taken_for_one(self):
        self.assertEqual(REAL.attachment(*LEGACY).by_name()["PritchardOriginalVoice"]["target"]["stockIdentifierOnly"], True)
        for value in self.NOT_A_MARK:
            with self.subTest(value=value):
                g = self.mark(LEGACY, "PritchardOriginalVoice", value)
                finds = bg.validate(g)
                self.assertEqual([(f.code, f.where) for f in bg.errors(finds)],
                                 [("stock-flag", "TLM:Act1Walk on 000847:TheLastMeridian.esp.PritchardOriginalVoice")])
                self.assertEqual(len([f for f in finds if f.code == "stock-type"]), 10)      # one fewer taken as the game's
        # Exactly false on a record of the game's is a link to a plugin that is not ours.
        self.assertEqual(error_codes(self.mark(LEGACY, "PritchardOriginalVoice", False)), ["unresolved-link"])

    def test_an_owned_record_marked_with_anything_else_is_not_taken_for_owned(self):
        for value in self.NOT_A_MARK:
            with self.subTest(value=value):
                g = self.mark(CURRENT, "DunmoreRecordedVoice", value)
                self.assertEqual(error_codes(g), ["stock-flag"])
                self.assertEqual(len([f for f in bg.validate(g) if f.code == "stock-type"]), 11)
        self.assertEqual(error_codes(self.mark(CURRENT, "DunmoreRecordedVoice", True)), ["stock-flag"])

    def test_one_of_a_list_and_the_quest_itself(self):
        def one_of_a_list(b, *_):
            prop(b, CURRENT, "HelpCast")["value"][0]["target"]["stockIdentifierOnly"] = "false"
        self.assertEqual(error_codes(damaged(one_of_a_list)), ["stock-flag"])
        for value in ("false", True, 0, None):
            def quest(b, *_, value=value):
                att(b, CURRENT)["quest"]["stockIdentifierOnly"] = value
            with self.subTest(value=value):
                self.assertEqual(error_codes(damaged(quest)), ["stock-flag"])

        def unmarked(b, *_):
            del att(b, PROLOGUE)["quest"]["stockIdentifierOnly"]
        self.assertEqual(error_codes(damaged(unmarked)), ["stock-flag"])


class DamagedOneThingAtATime(unittest.TestCase):
    def assert_error(self, change, code, only=True):
        codes = error_codes(damaged(change))
        if only:
            self.assertEqual(codes, [code] if isinstance(code, str) else sorted(code))
        else:
            self.assertIn(code, codes)

    # ---- whose quest
    def test_one_quests_bindings_under_the_other_quests_name(self):
        def swapped_keys(b, *_):
            att(b, CURRENT)["quest"], att(b, LEGACY)["quest"] = att(b, LEGACY)["quest"], att(b, CURRENT)["quest"]
        self.assert_error(swapped_keys, "quest-identity", only=False)

        def name_of_the_other(b, *_):
            att(b, CURRENT)["quest"]["ownedEditorId"] = "TLM_A1"
        self.assert_error(name_of_the_other, "quest-identity")

        def raw_id_of_the_other(b, *_):
            att(b, CURRENT)["provenance"]["rawFormIdHex"] = "01000847"
        self.assert_error(raw_id_of_the_other, "quest-identity")

        def won_elsewhere(b, *_):
            att(b, CURRENT)["winningPlugin"] = "TLMWorldSlice.esp"
        self.assert_error(won_elsewhere, "quest-identity", only=False)

        def not_a_quest(b, *_):
            a = att(b, PROLOGUE)
            a["quest"] = link("000B9A:TLMWorldSlice.esp")
        self.assert_error(not_a_quest, "quest-identity", only=False)

    def test_the_same_script_twice_on_one_quest(self):
        def twice(b, *_):
            b["attachments"].append(copy.deepcopy(att(b, CURRENT)))
        self.assert_error(twice, ["duplicate-attachment", "provenance"])       # and one more than the pinned counts

    def test_the_same_script_in_other_letter_case_on_one_quest_is_the_same_script_twice(self):
        # With the provenance's count made to agree, so that nothing else gives it away.
        def again(as_name, on=CURRENT, at=2, count=128):
            def do(b, p, *_):
                extra = copy.deepcopy(att(b, on))
                extra["script"] = as_name
                b["attachments"].insert(at, extra)
                p["attachmentCounts"].insert(at, count)
            return do

        for name in ("tlm:act1walk", "TLM:ACT1WALK", "Tlm:Act1walk", "TLM:Act1Walk"):
            with self.subTest(name=name):
                g = damaged(again(name))
                finds = bg.errors(bg.validate(g))
                self.assertEqual([(f.code, f.where) for f in finds], [("duplicate-attachment", "%s on %s" % (name, CURRENT[0]))])
                self.assertIn("this repeats TLM:Act1Walk", finds[0].text)
                # Neither is dropped or passed off: the first keeps its written name, the later is kept apart,
                # and asking for that script on that quest is refused under either spelling.
                self.assertEqual(sorted(g.attachments), sorted([LEGACY, CURRENT, PROLOGUE]))
                self.assertEqual([(a.script, first) for a, first in g.duplicate_attachments], [(name, CURRENT)])
                for asked in ("TLM:Act1Walk", name):
                    with self.assertRaisesRegex(GraphError, "attached to 0008FD:TLMWorldSlice.esp 2 times"):
                        g.attachment(CURRENT[0], asked)
                self.assertEqual(len(g.attachment(*LEGACY).properties), 106)        # the other quest's is untouched
                self.assertEqual(g.quests_carrying("TLM:Act1Walk"), [LEGACY[0], CURRENT[0]])

        # The later one is checked like any other, not only counted.
        def again_and_wrong(b, p, *_):
            again("tlm:act1walk")(b, p)
            [q for q in b["attachments"][2]["properties"] if q["name"] == "RecordedAdaInquirySeconds"][0]["value"] = "13.84"
        self.assertEqual(error_codes(damaged(again_and_wrong)), ["duplicate-attachment", "recording-length", "scalar-value"])

        # The lower-case spelling first and the usual one second: the same, and shown as each was written.
        def lower_first(b, p, *_):
            again("TLM:Act1Walk")(b, p)
            b["attachments"][1]["script"] = "tlm:act1walk"
        g = damaged(lower_first)
        self.assertEqual([(f.code, f.where) for f in bg.errors(bg.validate(g))], [("duplicate-attachment", "TLM:Act1Walk on %s" % CURRENT[0])])
        self.assertEqual(sorted(g.attachments), sorted([LEGACY, (CURRENT[0], "tlm:act1walk"), PROLOGUE]))

        # Three times is two repeats.
        def thrice(b, p, *_):
            again("tlm:act1walk")(b, p)
            again("TLM:ACT1WALK")(b, p)
        self.assertEqual([f.code for f in bg.errors(bg.validate(damaged(thrice)))], ["duplicate-attachment"] * 2)

    def test_what_is_not_the_same_attachment_is_not_called_one(self):
        def add(as_name, on, at, count, quest=None):
            def do(b, p, *_):
                extra = copy.deepcopy(att(b, on))
                extra["script"] = as_name
                if quest:
                    extra["quest"] = link(quest)
                b["attachments"].insert(at, extra)
                p["attachmentCounts"].insert(at, count)
            return do
        # Another namespace's script of the same last name on the same quest: another script, with no source here.
        g = damaged(add("Other:Act1Walk", CURRENT, 2, 128))
        self.assertEqual([(f.code, f.where) for f in bg.errors(bg.validate(g))], [("script-identity", "Other:Act1Walk on %s" % CURRENT[0])])
        self.assertEqual((g.duplicate_attachments, len(g.attachments)), ([], 4))
        self.assertEqual(len(g.attachment(*CURRENT).properties), 128)
        # The same script on two quests is two attachments, as in the export itself, in whatever letter case.
        self.assertEqual((REAL.duplicate_attachments, REAL.quests_carrying("tlm:ACT1WALK")), ([], [LEGACY[0], CURRENT[0]]))
        self.assertIs(REAL.attachment(CURRENT[0], "tlm:act1walk"), REAL.attachment(*CURRENT))
        self.assertEqual(REAL.attachment(CURRENT[0], "tlm:act1walk").key, CURRENT)                 # shown as written
        def lower_on_the_older(b, *_):
            att(b, LEGACY)["script"] = "tlm:act1walk"
        g = damaged(lower_on_the_older)
        self.assertEqual((error_codes(g), g.duplicate_attachments), ([], []))
        self.assertEqual(sorted(g.attachments), sorted([(LEGACY[0], "tlm:act1walk"), CURRENT, PROLOGUE]))
        # A quest's FormKey is exact: letter case there is another key, and not a FormKey at all.
        with self.assertRaises(GraphError):
            REAL.attachment(CURRENT[0].lower(), "TLM:Act1Walk")
        for asked in ((None, "TLM:Act1Walk"), (CURRENT[0], None), (CURRENT[0], ["TLM:Act1Walk"])):
            with self.subTest(asked=asked), self.assertRaises(GraphError):
                REAL.attachment(*asked)

    def test_the_older_bindings_passed_off_as_the_playable_quests(self):
        # The 106 properties under the playable quest's identity: every alias and quest link still names
        # the older quest, so it is sound as links go, and it is shown incomplete, 22 short.
        def passed_off(b, *_):
            att(b, CURRENT)["properties"] = copy.deepcopy(att(b, LEGACY)["properties"])
        g = damaged(passed_off)
        self.assertIn("property-count", error_codes(g))
        c = bg.completeness(g, g.attachment(*CURRENT))
        self.assertEqual((c["bound"], c["complete"], len(c["unbound"])), (106, False, 22))

    def test_an_attachment_with_no_identity_is_no_graph(self):
        for field in ("quest", "script", "properties"):
            def without(b, *_, field=field):
                del att(b, CURRENT)[field]
            with self.subTest(field=field), self.assertRaises(GraphError):
                damaged(without)

    # ---- properties missing, twice, miscounted, undeclared
    def test_a_binding_taken_out(self):
        for name, default in (("RecordedAdaInquirySeconds", "0.0"), ("NativePritchardDispatchTopic195", "None"), ("DunmoreRecordedVoice", "None")):
            def without(b, *_, name=name):
                a = att(b, CURRENT)
                a["properties"] = [p for p in a["properties"] if p["name"] != name]
            with self.subTest(name=name):
                g = damaged(without)
                # Short by one against its own count, and against the count the provenance pins.
                self.assertEqual(error_codes(g), ["property-count", "provenance"])
                c = bg.completeness(g, g.attachment(*CURRENT))
                self.assertEqual((c["complete"], c["unbound"]), (False, {name: default}))

    def test_a_binding_given_twice_or_miscounted_or_not_declared(self):
        def twice(b, *_):
            a = att(b, CURRENT)
            a["properties"].append(copy.deepcopy(prop(b, CURRENT, "RecordedAdaInquirySeconds")))
            a["propertyCount"] += 1
        self.assert_error(twice, ["duplicate-property", "provenance"])     # and one over the pinned count

        def miscounted(b, *_):
            att(b, PROLOGUE)["propertyCount"] = 34
        self.assert_error(miscounted, "property-count")

        def undeclared(b, *_):
            prop(b, CURRENT, "RecordedDunmoreYield")["name"] = "RecordedDunmoreYeild"
        self.assert_error(undeclared, "undeclared-property")

    # ---- values of the wrong kind
    def test_a_number_that_is_not_one(self):
        for value in ("13.84", True, None, float("nan"), float("inf"), [13.84]):
            def wrong(b, *_, value=value):
                prop(b, CURRENT, "RecordedAdaInquirySeconds")["value"] = value
            with self.subTest(value=value):
                self.assertIn("scalar-value", error_codes(damaged(wrong)))

    def test_a_length_that_is_not_the_clips(self):
        for value in (13.5, 0.0, 6.0, -13.84):
            def wrong(b, *_, value=value):
                prop(b, CURRENT, "RecordedAdaInquirySeconds")["value"] = value
            with self.subTest(value=value):
                self.assertEqual(error_codes(damaged(wrong)), ["recording-length"])

    def test_a_value_bound_as_another_kind_than_declared(self):
        def number_for_a_sound(b, *_):
            p = prop(b, CURRENT, "RecordedDunmoreYield")
            p.clear()
            p.update({"name": "RecordedDunmoreYield", "type": "float", "value": 6.0})
        self.assert_error(number_for_a_sound, "property-type")

        def sound_for_a_number(b, *_):
            p = prop(b, CURRENT, "RecordedAdaInquirySeconds")
            p.clear()
            p.update({"name": "RecordedAdaInquirySeconds", "type": "object", "target": link("000886:TLMCommonwealthOpening141.esp"), "alias": -1})
        self.assert_error(sound_for_a_number, "property-type", only=False)

        def one_for_a_list(b, *_):
            p = prop(b, CURRENT, "HelpCast")
            p.clear()
            p.update({"name": "HelpCast", "type": "object", "target": link(CURRENT[0]), "alias": 18})
        self.assert_error(one_for_a_list, "property-type")

        def unread_type(b, *_):
            prop(b, CURRENT, "RecordedAdaInquirySeconds")["type"] = "double"
        self.assert_error(unread_type, "property-type")

    def test_a_record_of_the_wrong_kind(self):
        for name, key in (("RecordedAdaInquiryHistory", "000B71:TLMWorldSlice.esp"),          # a message
                          ("NativePritchardDispatchTopic195", "000B88:TLMWorldSlice.esp"),    # a voice type
                          ("NativePritchardDispatchTopic195", "000B9B:TLMWorldSlice.esp"),    # the response, not the topic
                          ("DunmoreRecordedVoice", "000B9A:TLMWorldSlice.esp"),               # a topic
                          ("PritchardOriginalVoice", "00083A:TheLastMeridian.esp"),           # the actor record
                          ("TLM_MQ01", "000849:TheLastMeridian.esp")):                        # a message for a quest
            def wrong(b, *_, name=name, key=key):
                prop(b, CURRENT, name)["target"] = link(key)
            with self.subTest(name=name, key=key):
                self.assertIn("record-kind", error_codes(damaged(wrong)))

    # ---- aliases
    def test_an_alias_where_there_is_none_and_none_where_there_is_one(self):
        def alias_on_a_sound(b, *_):
            prop(b, CURRENT, "RecordedDunmoreYield")["alias"] = 3
        self.assert_error(alias_on_a_sound, "alias-unexpected")

        def no_alias_on_an_alias(b, *_):
            prop(b, CURRENT, "Alias_Pritchard")["alias"] = -1
        self.assert_error(no_alias_on_an_alias, "alias-missing")

        def alias_of_a_message(b, *_):
            prop(b, CURRENT, "Alias_Pritchard")["target"] = link("000849:TheLastMeridian.esp")
        self.assert_error(alias_of_a_message, "alias-container")

        def one_of_a_list(b, *_):
            prop(b, CURRENT, "HelpCast")["value"][2]["target"] = link("000B88:TLMWorldSlice.esp")
        self.assert_error(one_of_a_list, "alias-container")

        for number in (-2, True, "18", None, 1.0):
            def wrong(b, *_, number=number):
                prop(b, CURRENT, "Alias_Pritchard")["alias"] = number
            with self.subTest(number=number):
                self.assertEqual(error_codes(damaged(wrong)), ["alias-number"])

    def test_an_alias_of_the_other_quest_is_seen_as_that_quests(self):
        # Sound as a link, and reported for what it is: the export cannot say what fills it.
        def other(b, *_):
            prop(b, CURRENT, "Alias_Pritchard")["target"] = link(LEGACY[0])
        g = damaged(other)
        self.assertEqual(error_codes(g), [])
        told = [f.text for f in bg.validate(g) if f.code == "alias-fill" and f.where.endswith("0008FD:TLMWorldSlice.esp.Alias_Pritchard")]
        self.assertEqual(len(told), 1)
        self.assertIn("alias 18 of quest 000847:TheLastMeridian.esp", told[0])

    # ---- links
    def test_a_link_that_leads_nowhere(self):
        def not_indexed(b, *_):
            prop(b, CURRENT, "RecordedAdaInquiryHistory")["target"]["formKey"] = "000887:TLMCommonwealthOpening141.esp"
        self.assert_error(not_indexed, "unresolved-link")

        def taken_from_the_index(b, *_):
            b["ownedWinningIndex"] = [r for r in b["ownedWinningIndex"] if r["formKey"] != "000B9A:TLMWorldSlice.esp"]
        self.assert_error(taken_from_the_index, "unresolved-link", only=False)

        def another_plugin(b, *_):
            prop(b, CURRENT, "DunmoreRecordedVoice")["target"]["formKey"] = "000884:SomebodyElses.esp"
        self.assert_error(another_plugin, "unresolved-link")

        def another_name(b, *_):
            prop(b, CURRENT, "DunmoreRecordedVoice")["target"]["ownedEditorId"] = "TLM_PRIVATE_VT_PritchardNoDefaultDialogue"
        self.assert_error(another_name, "link-name")

        for key in ("000b9a:TLMWorldSlice.esp", "B9A:TLMWorldSlice.esp", "02000B9A", "000B9A", "TLM_DIAL_PritchardCase195", 2970):
            def wrong(b, *_, key=key):
                prop(b, CURRENT, "NativePritchardDispatchTopic195")["target"]["formKey"] = key
            with self.subTest(key=key):
                self.assertEqual(error_codes(damaged(wrong)), ["form-key"])

    def test_a_record_of_the_games_cannot_be_an_owned_one_or_have_a_name(self):
        def owned_marked_stock(b, *_):
            prop(b, CURRENT, "PritchardOriginalVoice")["target"]["stockIdentifierOnly"] = True
        self.assert_error(owned_marked_stock, "stock-flag")

        def stock_with_a_name(b, *_):
            prop(b, LEGACY, "PritchardOriginalVoice")["target"]["ownedEditorId"] = "MaleBoston"
        self.assert_error(stock_with_a_name, "stock-flag")

    def test_a_voice_of_the_games_on_the_playable_quest_is_unknown_not_proven(self):
        # The older quest's value put on the playable one: a sound link whose type the export cannot give.
        def stock(b, *_):
            prop(b, CURRENT, "PritchardOriginalVoice")["target"] = copy.deepcopy(prop(b, LEGACY, "PritchardOriginalVoice")["target"])
        g = damaged(stock)
        self.assertEqual(error_codes(g), [])
        self.assertEqual(len([f for f in bg.validate(g) if f.code == "stock-type"]), 12)

    # ---- provenance
    def test_provenance_that_does_not_hold_together(self):
        def another_plugin_hash(b, p, *_):
            b["plugins"][1]["sha256"] = "0" * 64
        self.assert_error(another_plugin_hash, "provenance")

        def another_count(b, p, *_):
            p["attachmentCounts"] = [128, 106, 33]
        self.assert_error(another_count, "provenance")

        def another_descriptor_count(b, p, *_):
            p["descriptorCount"] = 33
        self.assert_error(another_descriptor_count, "provenance")

        def another_export(b, p, *_):
            b["exportProvenance"]["fullLocalExportSHA256"] = "F" * 64
        self.assert_error(another_export, "provenance")

        def subset_of_another_size(b, p, *_):
            p["subset"]["subsetBytes"] = 269944
        self.assert_error(subset_of_another_size, "provenance")

        def raw_subset_of_another_hash(b, p, *_):
            p["subset"]["rawExportSubsetSHA256"] = p["files"]["bindings.json"]
        self.assert_error(raw_subset_of_another_hash, "provenance")

        def load_order_turned(b, *_):
            b["loadOrder"] = ["TLMWorldSlice.esp", "TheLastMeridian.esp", "TLMCommonwealthOpening141.esp"]
        self.assert_error(load_order_turned, "provenance", only=False)

        def quest_record_of_another_hash(b, *_):
            att(b, CURRENT)["provenance"]["rawRecordSHA256"] = "A" * 64
        self.assert_error(quest_record_of_another_hash, "provenance")

        def no_vmad_hash(b, *_):
            att(b, CURRENT)["provenance"]["VMADSHA256"] = "unknown"
        self.assert_error(no_vmad_hash, "provenance")

        def index_row_dropped(b, *_):
            b["ownedWinningIndex"] = [r for r in b["ownedWinningIndex"] if r["formKey"] != "000801:TheLastMeridian.esp"]
        self.assert_error(index_row_dropped, "provenance", only=False)

    def test_a_described_record_that_is_not_the_indexed_one(self):
        def renamed(b, *_):
            [d for d in b["descriptors"] if d["record"]["formKey"] == "000886:TLMCommonwealthOpening141.esp"][0]["record"]["editorId"] = "TLM_SOUND_Other"
        self.assert_error(renamed, "descriptor")

        def twice(b, p, *_):
            b["descriptors"].append(copy.deepcopy(b["descriptors"][0]))
            p["descriptorCount"] += 1
        self.assert_error(twice, "duplicate-descriptor")

    # ---- recordings and interfaces
    def test_recordings_that_do_not_hold_together(self):
        def rec(r, name):
            return [x for x in r["recordings"] if x["path"].endswith(name)][0]

        def frames(b, p, r, s):
            rec(r, "dunmore_hold.wav")["frames"] += 24000
        self.assert_error(frames, "recording")

        def another_clip(b, p, r, s):
            rec(r, "ada_inquiry_history.wav")["sha256"] = "B" * 64
        self.assert_error(another_clip, "recording")

        def too_long_for_its_budget(b, p, r, s):
            x = rec(r, "dunmore_hold.wav")
            x["frames"], x["durationSeconds"] = int(6.5 * x["sampleRate"]), 6.5
        self.assert_error(too_long_for_its_budget, "recording-budget")

        def adas_clip_longer(b, p, r, s):
            x = rec(r, "ada_inquiry_history.wav")
            x["frames"], x["durationSeconds"] = int(14.5 * x["sampleRate"]), 14.5
        self.assert_error(adas_clip_longer, "recording-length")

        def file_not_listed(b, *_):
            [d for d in b["descriptors"] if d["record"]["formKey"] == "000B9D:TLMWorldSlice.esp"][0]["record"]["SoundFiles"] = ["data\\Sound\\FX\\MeridianRecordings\\dunmore_yield_2.wav"]
        self.assert_error(file_not_listed, "sound-file")

        def one_dropped(b, p, r, s):
            r["recordings"] = [x for x in r["recordings"] if not x["path"].endswith("talbot_gate.wav")]
        self.assert_error(one_dropped, "recording", only=False)

    def test_an_interface_that_is_not_a_native_declaration_of_that_name(self):
        def not_native(b, p, r, s):
            s["declarations"][0]["declaration"] = s["declarations"][0]["declaration"].replace(" native", "")
        self.assert_error(not_native, "interface")

        def another_name(b, p, r, s):
            s["declarations"][0]["method"] = "SayCustom"
        self.assert_error(another_name, "interface")

        def no_source(b, p, r, s):
            s["declarations"][1]["sourceFileSHA256"] = ""
        self.assert_error(no_source, "interface")


class TheSourceItIsHeldAgainst(unittest.TestCase):
    def scripts_with(self, old, new, name="Act1Walk.psc"):
        folder = Path(tempfile.mkdtemp(prefix="tlm-binding-graph-scripts-"))
        for f in bg.SCRIPTS.glob("*.psc"):
            shutil.copy(f, folder / f.name)
        text = (folder / name).read_text()
        self.assertEqual(text.count(old), 1, old)
        (folder / name).write_text(text.replace(old, new))
        return folder

    def test_a_source_that_declares_otherwise_is_noticed(self):
        a = REAL.attachment(*CURRENT)
        retyped = self.scripts_with("Topic Property NativePritchardDispatchTopic195 Auto Const", "Sound Property NativePritchardDispatchTopic195 Auto Const")
        self.assertEqual(sorted({f.code for f in bg.errors(bg.check_attachment(REAL, a, retyped))}), ["record-kind"])
        an_int = self.scripts_with("float Property RecordedAdaInquirySeconds Auto Const", "int Property RecordedAdaInquirySeconds Auto Const")
        self.assertEqual(sorted({f.code for f in bg.errors(bg.check_attachment(REAL, a, an_int))}), ["property-type"])
        removed = self.scripts_with("Sound Property RecordedDunmoreYield Auto Const\n", "")
        self.assertEqual(sorted({f.code for f in bg.errors(bg.check_attachment(REAL, a, removed))}), ["undeclared-property"])
        added = self.scripts_with("Sound Property RecordedDunmoreYield Auto Const\n", "Sound Property RecordedDunmoreYield Auto Const\nSound Property RecordedDunmoreLaugh Auto Const\n")
        c = bg.completeness(REAL, a, added)
        self.assertEqual((c["complete"], c["unbound"]), (False, {"RecordedDunmoreLaugh": "None"}))

    def test_a_script_is_its_whole_name_and_not_its_last_part(self):
        self.assertEqual(len(bg.declared_properties("TLM:Act1Walk")), 128)
        self.assertEqual(bg.declared_properties("tlm:ACT1WALK"), bg.declared_properties("TLM:Act1Walk"))    # letter case aside
        self.assertEqual(bg.script_source("TLM:OpeningPrologue")[1], "quest")
        for name in ("Other:Act1Walk", "Act1Walk", "TLM:Other:Act1Walk", "Other:TLM:Act1Walk", "TLMX:Act1Walk", "TLM:Act1Walk2", "TLM:", ":Act1Walk",
                     "TLM:Act1Walk ", "TLM/Act1Walk", "../TLM/Act1Walk", ""):
            for read in (bg.declared_properties, bg.recording_budgets, bg.script_source):
                with self.subTest(name=name, read=read.__name__), self.assertRaises(GraphError):
                    read(name)
        self.assertEqual(bg.recording_budgets("tlm:act1walk")["RecordedDunmoreHold"], [6.25])
        self.assertEqual((bg.native_base("tlm:act1walk"), bg.native_base("other:act1walk"), bg.native_base("act1walk")), ("quest", None, "act1walk"))

    def test_bindings_of_a_script_of_another_name_are_not_held_against_this_ones_source(self):
        for name in ("Other:Act1Walk", "Act1Walk", "TLM:Act1Walk2"):
            def renamed(b, *_, name=name):
                att(b, CURRENT)["script"] = name
            with self.subTest(name=name):
                g = damaged(renamed)
                finds = bg.errors(bg.validate(g))
                self.assertEqual([(f.code, f.where) for f in finds], [("script-identity", "%s on %s" % (name, CURRENT[0]))])
                with self.assertRaises(GraphError):
                    bg.completeness(g, g.attachment(CURRENT[0], name))
                self.assertIn("%s on %s (TLM_WS_A1), winning plugin TLMCommonwealthOpening141.esp\n  not held against any source: no source for %s"
                              % (name, CURRENT[0], name), bg.report(g))
                self.assertEqual(g.quests_carrying("TLM:Act1Walk"), [LEGACY[0]])

        def other_case(b, *_):
            att(b, CURRENT)["script"] = "tlm:act1walk"
        g = damaged(other_case)
        self.assertEqual(error_codes(g), [])
        self.assertEqual(bg.completeness(g, g.attachment(CURRENT[0], "tlm:act1walk"))["bound"], 128)

    def test_a_source_file_that_declares_another_script_is_not_this_scripts(self):
        a = REAL.attachment(*CURRENT)
        other = self.scripts_with("Scriptname TLM:Act1Walk extends Quest", "Scriptname Other:Act1Walk extends Quest")
        self.assertEqual([f.code for f in bg.errors(bg.check_attachment(REAL, a, other))], ["script-identity"])
        self.assertEqual(bg.check_recorded_sounds(REAL, a, other), [])
        self.assertEqual(len(bg.declared_properties("Other:Act1Walk", other)), 128)
        for read in (bg.declared_properties, bg.recording_budgets, bg.completeness):
            with self.subTest(read=read.__name__), self.assertRaisesRegex(GraphError, "Act1Walk.psc declares Other:Act1Walk, which is another script"):
                read(*((REAL, a, other) if read is bg.completeness else ("TLM:Act1Walk", other)))
        headless = self.scripts_with("Scriptname TLM:Act1Walk extends Quest", "; Scriptname TLM:Act1Walk extends Quest")
        with self.assertRaisesRegex(GraphError, "does not begin with a Scriptname header"):
            bg.declared_properties("TLM:Act1Walk", headless)

    def test_a_declared_type_is_followed_by_its_whole_name(self):
        a = REAL.attachment(*CURRENT)
        # Another namespace's Act1Walk is not ours: what it extends is unknown, not Quest.
        foreign = self.scripts_with("Quest Property FirstBrakeInquiry Auto Const", "Other:Act1Walk Property FirstBrakeInquiry Auto Const")
        finds = bg.check_attachment(REAL, a, foreign)
        self.assertEqual(bg.errors(finds), [])
        self.assertEqual([f.where.split(".")[-1] for f in finds if f.code == "inheritance"], ["FirstBrakeInquiry"])
        # Ours, in other letter case, is ours: it extends Quest and the binding is a quest.
        ours = self.scripts_with("Quest Property FirstBrakeInquiry Auto Const", "tlm:ACT1WALK Property FirstBrakeInquiry Auto Const")
        finds = bg.check_attachment(REAL, a, ours)
        self.assertEqual((bg.errors(finds), [f for f in finds if f.code == "inheritance"]), ([], []))
        # And held to it: a message bound where a script that extends Quest is declared is the wrong kind.
        g = damaged(lambda b, *_: prop(b, CURRENT, "FirstBrakeInquiry").update(target=link("000849:TheLastMeridian.esp")))
        self.assertEqual(sorted({f.code for f in bg.errors(bg.check_attachment(g, g.attachment(*CURRENT), ours))}), ["record-kind"])

    def test_a_type_whose_source_is_not_there_is_unknown(self):
        other = self.scripts_with("Quest Property FirstBrakeInquiry Auto Const", "TLM:NotHere Property FirstBrakeInquiry Auto Const")
        finds = bg.check_attachment(REAL, REAL.attachment(*CURRENT), other)
        self.assertEqual(bg.errors(finds), [])
        self.assertEqual([f.where.split(".")[-1] for f in finds if f.code == "inheritance"], ["FirstBrakeInquiry"])

    def test_a_shorter_budget_in_the_source_is_an_error_not_a_note(self):
        shorter = self.scripts_with("RecordedDunmoreHold,6.25,WHO_DUNMORE", "RecordedDunmoreHold,5.75,WHO_DUNMORE")
        found = [f for f in bg.check_recorded_sounds(REAL, REAL.attachment(*CURRENT), shorter) if f.code == "recording-budget"]
        self.assertEqual([(f.kind, f.where.split(".")[-1]) for f in found if f.kind == "error"], [("error", "RecordedDunmoreHold")])


if __name__ == "__main__":
    unittest.main(verbosity=2)
