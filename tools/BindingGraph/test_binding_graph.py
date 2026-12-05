"""The binding-graph reader and validator (binding_graph.py) against the
export as published, and against copies of it damaged one thing at a time.

The expected values written out here are the export's own, as the handoff
(docs/development/PRIVATE_OPENING_BINDING_HANDOFF_050.md) states them or as the
export holds them; none is made up. NOT A GAME TEST: nothing here plays a
recording, makes an actor or says a line is heard.
"""
import copy
import json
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


class TheFilesAndTheirPins(unittest.TestCase):
    def copy(self):
        folder = Path(tempfile.mkdtemp(prefix="tlm-binding-graph-")) / "export"
        shutil.copytree(bg.EXPORT, folder)
        return folder

    def test_each_file_is_the_pinned_file_or_its_lf_copy_and_says_which(self):
        self.assertEqual(sorted(REAL.file_forms), ["bindings.json", "recording-metadata.json", "sdk-interfaces.json"])
        for name, form in REAL.file_forms.items():
            self.assertIn(form, ("as pinned", "LF copy of the pinned CRLF file"), name)
        notes = [f.where for f in bg.validate(REAL) if f.code == "line-ends"]
        self.assertEqual(sorted(notes), sorted(n for n, f in REAL.file_forms.items() if f != "as pinned"))

    def test_the_crlf_file_is_the_pinned_one(self):
        folder = self.copy()
        for name in REAL.file_forms:
            raw = (folder / name).read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            (folder / name).write_bytes(raw)
        self.assertEqual(set(bg.load(folder).file_forms.values()), {"as pinned"})

    def test_a_changed_missing_or_unnamed_file_is_refused(self):
        def one_digit(folder):
            raw = (folder / "bindings.json").read_bytes()
            (folder / "bindings.json").write_bytes(raw.replace(b"13.84", b"13.85", 1))

        def one_space(folder):
            (folder / "sdk-interfaces.json").write_bytes((folder / "sdk-interfaces.json").read_bytes() + b" ")

        def mixed_line_ends(folder):
            raw = (folder / "recording-metadata.json").read_bytes()
            (folder / "recording-metadata.json").write_bytes(raw.replace(b"\n", b"\r\n", 1))

        def missing(folder):
            (folder / "recording-metadata.json").unlink()

        def repinned_to_nothing(folder):
            p = json.loads((folder / "provenance.json").read_text())
            del p["files"]["bindings.json"]
            (folder / "provenance.json").write_text(json.dumps(p))

        def not_json(folder):
            (folder / "provenance.json").write_text("{")

        for change in (one_digit, one_space, mixed_line_ends, missing, repinned_to_nothing, not_json):
            with self.subTest(change=change.__name__):
                folder = self.copy()
                change(folder)
                with self.assertRaises(GraphError):
                    bg.load(folder)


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
        self.assert_error(twice, "duplicate-attachment", only=False)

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
