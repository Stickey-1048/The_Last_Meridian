"""The optional Ada/Pritchard brake inquiry, played on the project's stand-in
engine from the ACTUAL scripts/Source/User/TLM/Act1Walk.psc.

    python3 tools/FirstBrakeInquiry/test_runtime_inquiry.py

What is real here: every line of TLM:Act1Walk, TLM:Act1Talk, TLM:MQ01Quest and
the other project scripts is parsed from the working tree and executed. The
nine inquiry pages, their button order and the journal's two objectives are
read from the approved, hash-pinned tools/FirstBrakeInquiry/contract.json and
bound to TLM:Act1Walk the way tools/WorldSliceBuilder/FirstBrakeInquiry.cs
binds them (ten properties, a scriptless two-alias journal on the two
original actors).

What is NOT real, and is said so where it is written:
  - There is no Papyrus compiler, no Creation Kit SDK and no Fallout 4 here.
    Nothing below is a compile, a load, a played conversation, heard audio,
    or a statement about input, camera or walking.
  - The plugin description is the stand-in master build (tools/StandInMaster
    + tools/PluginBuilder), not TLMWorldSlice.esp. The journal, its messages
    and the Sound forms are added to that description by this file.
  - tools/papyrus_sim does not model six natives this source calls, and its
    parser predates remote-event handlers. They are supplied below, in this
    file only (tools/papyrus_sim is left byte-identical): each is [assumed]
    from the SDK declaration recorded in tools/papyrus_natives.json. A
    RegisterForRemoteEvent that returns true and a load that reaches the
    registered handler are assumptions, not observations.
  - "A box held open for N virtual seconds" is the stand-in's clock, not the
    game's: [documented] script waits and timers do not count while a menu
    is open.

A pass means: this source, run under those rules, does what the tests say.
It is not native acceptance and not an independent review.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools" / "papyrus_sim"))
import psc                                                        # noqa: E402
import sim                                                        # noqa: E402
from sim import FRAME, Session, SimError                          # noqa: E402

SCRIPTS = ROOT / "scripts" / "Source" / "User" / "TLM"
NATIVES = ROOT / "tools" / "papyrus_natives.json"
CONTRACT = HERE / "contract.json"
CONTRACT_SHA256 = "21DFB0BB760C6DAAB630E3B77FCD170BB07970AB8DA663A181E89B438F3E6EAE"
REF = "TLM_REF_A1_"
A1 = "TLM_MSG_A1_"
INQ = "TLM_MSG_"
JOURNAL = "TLM_FirstBrakeInquiry"
ROAD_SOUND = "TLM_SOUND_PritchardRoads"
PLAY = 900                       # the scenario that sets the section up for a person
ADA_ACCOUNT = ("The railway used to buy brake shoes every season. It hasn't taken a pair since spring. "
               "That's what I can tell you about its purchases; it doesn't tell me what happened to that carriage.")
INTERRUPTED = "Conversation interrupted. Ask Ada about the brake shoes again when she is available."
UNRESOLVED = "The inquiry is unresolved. Speak again when the person is available."


# ------------------------------------------------------------------ fixture

def _built():
    """The stand-in build tools/run_checks.sh leaves in build/sim; made here if it is not there."""
    folder = Path(os.environ.get("TLM_SIM_BUILD", ROOT / "build" / "sim"))
    if not (folder / "TheLastMeridian.json").exists():
        folder = ROOT / "build" / "first-brake-inquiry-sim"
        master = folder / "Fallout4.esm"
        for args in (["tools/StandInMaster", str(master), "default"],
                     ["tools/PluginBuilder", "--out", str(folder), "--fallout4-esm", str(master)]):
            got = subprocess.run(["dotnet", "run", "--project", args[0], "--"] + args[1:], cwd=ROOT, capture_output=True, text=True)
            if got.returncode:
                raise AssertionError("the stand-in build failed:\n" + got.stdout + got.stderr)
    return folder


def contract():
    data = CONTRACT.read_bytes()
    if hashlib.sha256(data).hexdigest().upper() != CONTRACT_SHA256:
        raise AssertionError("tools/FirstBrakeInquiry/contract.json is not the approved contract")
    return json.loads(data)


_plugin = None


def inquiry_plugin():
    """The stand-in plugin description with the journal, its nine pages and the ten properties
    added as tools/WorldSliceBuilder/FirstBrakeInquiry.cs adds them to the world slice."""
    global _plugin
    if _plugin is not None:
        return _plugin
    built = _built()
    data = json.loads((built / "TheLastMeridian.json").read_text())
    c = contract()
    a1 = [q for q in data["Quests"] if q["EditorId"] == "TLM_A1"][0]
    walk = [s for s in a1["Scripts"] if s["Name"] == "TLM:Act1Walk"][0]
    by_id = {a["Id"]: a for a in a1["Aliases"]}
    # The builder refuses any other pair: A1 alias 19 "Pike" and 18 "Pritchard", the originals.
    assert by_id[19]["Name"] == "Pike" and by_id[18]["Name"] == "Pritchard"
    fills = {0: by_id[19]["Fill"], 1: by_id[18]["Fill"]}
    data["Quests"].append({
        "EditorId": JOURNAL, "FormKey": "FBI000:Synthetic", "Name": c["quest"]["title"], "Type": "None", "Priority": 30,
        "Flags": ["WarnOnAliasFillFailure"], "Stages": [],
        "Objectives": [{"Index": o["id"], "Text": o["text"], "TargetAliases": [o["targetAlias"]], "HasFlags": False}
                       for o in c["quest"]["objectives"]],
        "Aliases": [{"Id": a["id"], "Name": a["name"], "Kind": "reference", "Flags": list(a["flags"]), "Fill": fills[a["id"]],
                     "Scripts": [], "DisplayName": None} for a in c["quest"]["aliases"]],
        "Scripts": [], "HasConditionMarker": True})

    def prop(name, target):
        walk["Props"].append({"Name": name, "Kind": "object", "Target": target, "Alias": None, "Value": None})
    assert not any("Inquiry" in p["Name"] for p in walk["Props"])
    prop("FirstBrakeInquiry", JOURNAL)
    for i, m in enumerate(c["messages"]):
        data["Messages"].append({"EditorId": INQ + m["property"], "FormKey": "FBI%03X:Synthetic" % (i + 1), "Title": "",
                                 "Text": m["text"], "Box": True, "Buttons": [{"Text": b, "Conditions": []} for b in m["buttons"]]})
        prop(m["property"], INQ + m["property"])
    # The description names Sound records the stand-in has no kind for: a plain form each.
    known = {r["EditorId"] for r in data["Records"]}
    binds = [s for q in data["Quests"] for s in q["Scripts"]] + [s for q in data["Quests"] for a in q["Aliases"] for s in a["Scripts"]]
    for bind in binds:
        for p in bind["Props"]:
            target = p.get("Target")
            if isinstance(target, str) and target.startswith("TLM_SOUND_") and target not in known:
                known.add(target)
                data["Records"].append({"Type": "Sound", "EditorId": target, "FormKey": target + ":Synthetic", "Name": target,
                                        "Model": None, "Holds": None})
    folder = Path(tempfile.mkdtemp(prefix="tlm-inquiry-"))
    (folder / "TheLastMeridian.json").write_text(json.dumps(data))
    for name in ("TheLastMeridian.vanilla.json", "TheLastMeridian.arrivals.json"):
        shutil.copy(built / name, folder / name)
    _plugin = folder / "TheLastMeridian.json"
    return _plugin


def changed_scripts(old, new, file_name="Act1Walk.psc"):
    """The scripts folder with one piece of one script changed: a fault put in on purpose."""
    folder = Path(tempfile.mkdtemp(prefix="tlm-inquiry-scripts-"))
    for f in SCRIPTS.glob("*.psc"):
        shutil.copy(f, folder / f.name)
    text = (folder / file_name).read_text()
    if text.count(old) != 1:
        raise AssertionError("%s: %r is there %d times" % (file_name, old, text.count(old)))
    (folder / file_name).write_text(text.replace(old, new))
    return folder


# ------------------------------------------- what tools/papyrus_sim lacks

def lex_with_remote_events(text, name):
    """[SDK syntax] "Event Actor.OnPlayerLoadGame(Actor akSender)": the handler of an event of another
    object. The stand-in's parser stops at the dot; the three tokens are joined into one name here."""
    toks = psc.lex(text, name)
    out, i = [], 0
    while i < len(toks):
        t = toks[i]
        if (t.kind == "id" and t.low == "event" and i + 3 < len(toks) and toks[i + 1].kind == "id"
                and toks[i + 2].kind == "op" and toks[i + 2].text == "." and toks[i + 3].kind == "id"):
            out.append(t)
            out.append(psc.Tok("id", toks[i + 1].text + "." + toks[i + 3].text, toks[i + 1].line))
            i += 4
            continue
        out.append(t)
        i += 1
    return out


def parse_folder(folder):
    scripts = {}
    for p in sorted(Path(folder).glob("*.psc")):
        s = psc.Parser(lex_with_remote_events(p.read_text(), p.name), p.name).parse_script(str(p))
        scripts[s.name.lower()] = s
    return scripts


class _SoundScript:
    """The global script Sound, as a thing "Sound.StopInstance(handle)" can be called on."""


class InquirySession(Session):
    """The stand-in, with the natives this source calls and it does not model. All [assumed]."""

    def __init__(self, scripts_folder, plugin_json, vanilla_json, natives_json):
        self.remote = []                 # (instance, source, event in lower case)
        self.register_result = True      # what RegisterForRemoteEvent answers
        self.sound_plays = []            # (sound EditorID, the reference it was played on, handle)
        self.sound_stops = []
        self.fades = 0
        self._sound = _SoundScript()
        with mock.patch.object(sim, "parse_folder", parse_folder):
            super().__init__(scripts_folder, plugin_json, vanilla_json, natives_json)

    def lookup(self, name, frame):
        found, value = super().lookup(name, frame)
        if not found and name.lower() == "sound":
            return True, self._sound
        return found, value

    # ScriptObject.psc:133 / :238
    def n_scriptobject_registerforremoteevent(self, obj, context, source, event):
        self._need_context(context, "RegisterForRemoteEvent")
        key = (context, source, event.lower())
        if self.register_result and key not in self.remote:
            self.remote.append(key)
        return self.register_result

    def n_scriptobject_unregisterforremoteevent(self, obj, context, source, event):
        self._need_context(context, "UnregisterForRemoteEvent")
        key = (context, source, event.lower())
        if key in self.remote:
            self.remote.remove(key)

    def load_game(self):
        """A saved game is loaded: every script registered for the player's OnPlayerLoadGame hears it."""
        for inst, source, event in list(self.remote):
            fn = inst.script.functions.get("actor." + event)
            if fn and event == "onplayerloadgame":
                self.later(0.0, "remote %s" % event, lambda inst=inst, fn=fn, source=source: self.call(inst, fn, [source]), exact=True)
        self.actor_event(self.player, "OnPlayerLoadGame", [], 0)

    # Quest.psc:101 / :95
    def n_quest_getalias(self, quest, context, alias_id):
        return quest.aliases.get(alias_id)

    def n_quest_completequest(self, quest, context):
        quest.completed = True

    # Sound.psc:5 / :11
    def n_form_play(self, form, context, source):
        if form.kind != "Sound":
            raise SimError("Play called on %r, which is not a sound" % form)
        handle = len(self.sound_plays) + 1
        self.sound_plays.append((form.editor_id, source, handle))
        return handle

    def n__soundscript_stopinstance(self, obj, context, handle):
        self.sound_stops.append(handle)

    # Actor.psc: the owned original Pritchard keeps his voice type. Nothing here hears a voice.
    def n_actor_setoverridevoicetype(self, actor, context, voice):
        actor.voice_override = voice

    def n_actor_getvoicetype(self, actor, context):
        return getattr(actor, "voice_override", None)

    # ObjectReference.psc:574, Game.psc:25
    def n_objectreference_isactivationblocked(self, ref, context):
        return ref.activation_blocked

    def g_game_fadeoutgame(self, fading_out, black, before, duration, stay=False):
        self.fades += 1

    def n_message_show(self, m, context, *floats):
        """As the stand-in's, and two things more for a test: an answer of -1 (the box came back with
        no button), and (button, seconds): the box stays open that long on the stand-in's clock."""
        if not m.box:
            return super().n_message_show(m, context, *floats)
        self.messages_shown.append(m.editor_id)
        waiting = self.answers.get(m.editor_id)
        if not waiting:
            raise SimError("the message box %s opened and nobody is there to answer it" % m.editor_id)
        entry = waiting.pop(0)
        button, held = entry if isinstance(entry, tuple) else (entry, 0.0)
        if button != -1:
            if not 0 <= button < len(m.buttons):
                raise SimError("a test pressed button %r of %s, which has %d" % (button, m.editor_id, len(m.buttons)))
            if not self._button_shown(m, button):
                raise SimError("a test pressed button %r of %s, which is not shown as things stand" % (button, m.editor_id))
        self.boxes_answered.append((m.editor_id, button))
        if self.on_box:
            self.on_box(m.editor_id)
        return self._held(button, held)

    def _held(self, value, seconds):
        yield ("sleep", max(FRAME, seconds))
        return value


# ------------------------------------------------------------------- a person

class Person:
    """Somebody at the keyboard, in a section set up by the actual Begin()."""

    def __init__(self, test, scripts=SCRIPTS):
        self.test = test
        s = InquirySession(scripts, inquiry_plugin(), inquiry_plugin().with_name("TheLastMeridian.vanilla.json"), NATIVES)
        s.enable_seconds = {}
        s.set_global("TLM_G_DevScenario", PLAY)
        s.enter_game()
        s.run(10.0)
        self.s = s
        self.walk = [i for i in s.quests["TLM_A1"].scripts if i.script.name.lower() == "tlm:act1walk"][0]
        self.journal = s.quests[JOURNAL]
        self.ada = s.placed[REF + "Pike"]
        self.sheriff = s.placed[REF + "Pritchard"]
        self.mark = len(s.notifications)
        test.assertTrue(self.v("begun"), "the section was not set up")

    def v(self, name):
        return self.walk.vars[name.lower()]

    def pause(self, seconds=2.0):
        self.s.run(self.s.now + seconds)
        self.test.assertNotEqual(self.s.ended, "quit", "the game was closed")

    def go(self, where):
        self.s.walk_to(REF + where)
        self.pause()

    def press(self, what, boxes=None, during=None, seconds=2.0):
        """Walks up to somebody, presses the button, answers the boxes that open (by full message id).
        during: {message id: something to do while that box is open}. Returns the boxes that opened."""
        waiting = {m: list(b) for m, b in (boxes or {}).items()}
        self.s.answers = waiting
        hooks = dict(during or {})
        self.s.on_box = lambda m: hooks.pop(m)() if m in hooks else None
        before = len(self.s.boxes_answered)
        self.s.walk_to(REF + what)
        self.s.press_activate(REF + what)
        self.pause(seconds)
        self.s.on_box = None
        self.test.assertEqual({m: b for m, b in waiting.items() if b}, {}, "boxes expected and never seen, at " + what)
        self.test.assertEqual(hooks, {}, "a box that was to be interrupted never opened, at " + what)
        self.test.assertEqual([l for l in self.s.papyrus_log if l.startswith("error")], [], "after pressing " + what)
        return [m for m, _ in self.s.boxes_answered[before:]]

    # ---- what the journal shows
    def objective(self, index):
        return (self.journal.displayed.get(index, False), self.journal.completed_objectives.get(index, False))

    def facts(self):
        """Everything the inquiry could wrongly touch, in one comparable piece."""
        s = self.s
        mq, sq = s.quests["TLM_MQ01"], s.quests["TLM_SQ01"]
        return {"state": self.v("inquiryState"), "busy": self.v("inquiryBusy"), "talking": self.v("talking"),
                "journal": (self.journal.running, self.journal.completed, self.objective(10), self.objective(20)),
                "main stages": sorted(mq.done), "main done": mq.completed, "side stages": sorted(sq.done),
                "evidence": s.get_global("TLM_G_SQ01_EvidenceLevel"), "side outcome": s.get_global("TLM_G_SQ01_Outcome"),
                "regard": s.get_global("TLM_G_Rep_MercyCrossing"), "player's cell": s.player.cell,
                "people at": (self.ada.cell, self.ada.pos, self.sheriff.cell, self.sheriff.pos),
                "registered": len(s.remote)}

    def said(self):
        """The notices on the screen since Pritchard's request was answered."""
        return self.s.notifications[self.mark:]

    def notes(self, text=INTERRUPTED):
        return self.said().count(text)

    def road_audio(self):
        return [p for p in self.s.sound_plays if p[0] == ROAD_SOUND]

    # ---- pieces of the opening
    def deliver(self, offer=0):
        """The dispatch taken, the caravan walked past, the case handed to Pritchard and acknowledged,
        his question answered with silence, and his request for Ada's account answered with offer."""
        self.press("Dispatch")
        self.go("AmbushSight")
        self.go("TownGate")
        seen = self.press("Pritchard", {A1 + "PritchardCase": [0], A1 + "DebriefEvaded": [2], self.offer(): [offer]}, seconds=8.0)
        self.test.assertIn(60, self.s.quests["TLM_MQ01"].done)
        self.mark = len(self.s.notifications)
        return seen

    def offer(self):
        """Pritchard's request as the source words it: for a dead marshal only if the marshal's alias holds a dead actor."""
        return INQ + ("SayInquiryOfferDead" if self.s.placed[REF + "Marshal"].dead else "SayInquiryOffer")

    def accepted(self):
        self.deliver()
        self.test.assertEqual(self.v("inquiryState"), 2)
        return self

    def heard(self):
        self.accepted()
        self.press("Pike", {INQ + "SayInquiryAdaMenu": [0], INQ + "SayInquiryHistory": [0]})
        self.test.assertEqual(self.v("inquiryState"), 3)
        self.test.assertEqual(self.said(), [])
        return self


# What can take the conversation away while a box is open: each breaks one of the source's own guards.
def losses(p, who):
    s = p.s
    alias = {"ada": 19, "sheriff": 18}[who]
    actor = p.ada if who == "ada" else p.sheriff

    def far():
        s.player.pos = (actor.pos[0] + 400.0, actor.pos[1], s.player.pos[2])

    def other_cell():
        s.player.cell = s._cell("SomewhereElse")

    def swapped():
        s.quests["TLM_A1"].aliases[alias].ref = s.placed[REF + "Vane"]

    return {
        "the player is more than 320 units away": far,
        "the player is in another cell": other_cell,
        "the speaker is dead": lambda: setattr(actor, "dead", True),
        "the speaker is disabled": lambda: setattr(actor, "disabled", True),
        "the speaker is in combat": lambda: setattr(actor, "combat_target", s.player),
        "the speaker is in a scene": lambda: setattr(actor, "in_scene", True),
        "the player is in a scene": lambda: setattr(s.player, "in_scene", True),
        "the speaker is talking": lambda: setattr(actor, "talking", True),
        "the speaker is in dialogue with the player": lambda: setattr(actor, "talking_to_player", True),
        "the alias no longer holds the original": swapped,
        "a saved game is loaded": s.load_game,
    }


def restore(p):
    """Puts back what losses() took, so that a later attempt is a fair one."""
    s = p.s
    for actor in (p.ada, p.sheriff, s.player):
        actor.dead = False
        actor.disabled = False
        actor.combat_target = None
        actor.in_scene = False
        actor.talking = False
        actor.talking_to_player = False
    s.quests["TLM_A1"].aliases[19].ref = p.ada
    s.quests["TLM_A1"].aliases[18].ref = p.sheriff
    s.player.cell = p.ada.cell


ADA_MENU = INQ + "SayInquiryAdaMenu"
HISTORY = INQ + "SayInquiryHistory"
REPORT = INQ + "SayInquiryReport"
REPORTED = INQ + "SayInquiryReported"
HANDOFF = "TLM_MSG_MB_HandOff"       # the hand-off line as the bound Mercy briefing words it


# ====================================================================== tests

class TheButtonsAsBuilt(unittest.TestCase):
    """What each returned index means: the contract's order is the order the builder writes
    (tools/WorldSliceBuilder/FirstBrakeInquiry.cs adds MenuButtons in the contract's order, and
    tools/OpeningEditorial/copy.json replaces descriptions only), and the source reads those indices."""

    def setUp(self):
        self.by = {m["property"]: m for m in contract()["messages"]}
        self.source = (SCRIPTS / "Act1Walk.psc").read_text()

    def test_the_button_order(self):
        self.assertEqual(self.by["SayInquiryAdaMenu"]["buttons"], ["About the brake-shoe purchases.", "Something else.", "Not now."])
        self.assertEqual(self.by["SayInquiryHistory"]["buttons"], ["I'll tell Pritchard what you said.", "I need a minute."])
        self.assertEqual(self.by["SayInquiryReport"]["buttons"], ["That's what she told me.", "I need a minute."])
        self.assertEqual(self.by["SayInquiryReported"]["buttons"], ["Tell me about the roads.", "Not now."])
        self.assertEqual(self.by["SayInquirySheriffMenu"]["buttons"], ["About Ada's brake repairs.", "About the ledger.", "Not now."])

    def test_adas_account_is_the_canonical_one(self):
        self.assertEqual(self.by["SayInquiryHistory"]["text"], "Ada: " + ADA_ACCOUNT)

    def test_the_builder_keeps_that_order_and_the_editorial_copy_changes_no_button(self):
        builder = (ROOT / "tools/WorldSliceBuilder/FirstBrakeInquiry.cs").read_text()
        self.assertIn('foreach(var b in row.GetProperty("buttons").EnumerateArray())msg.MenuButtons.Add(new MessageButton{Text=b.GetString()!});', builder)
        self.assertIn(CONTRACT_SHA256, builder)
        copy = json.loads((ROOT / "tools/OpeningEditorial/copy.json").read_text())
        for row in copy["messages"]:
            self.assertEqual(set(row), {"localId", "editorId", "old", "new", "characters"})

    def test_the_source_reads_roads_as_index_0_only(self):
        self.assertEqual(self.source.count("roads = afterReport == 0 && InquiryContext(speakerActor,0,generation)"), 1)
        self.assertEqual(self.source.count("ShowOpeningRecording(HandOffLine(),speakerActor,RecordedRoadHandOff,12.5)"), 1)
        self.assertEqual(self.source.count("ElseIf roads && current"), 1)

    def test_the_refusal_notice_is_one_added_branch_and_nothing_else(self):
        start = self.source.index("bool Function OfferAdaBrakeInquiry(Actor speakerActor)")
        body = self.source[start:self.source.index("\nEndFunction", start)]
        added = (' ElseIf choice == 0\n'
                 '  ; The purchase question was chosen but this owned conversation was lost while the menu was open.\n'
                 '  ; Say so only: nothing is recorded, advanced or retried, and "Something else"/"Not now"/no answer stay silent.\n'
                 '  Debug.Notification("' + INTERRUPTED + '")\n')
        self.assertEqual(body.count(added), 1)
        self.assertEqual(self.source.count(INTERRUPTED), 1)
        before = body.replace(added, "")
        # What the function was at the base of this change, guard for guard.
        self.assertEqual(hashlib.sha256(before.encode()).hexdigest(), BASE_ADA_FUNCTION_SHA256)
        for forbidden in ("While", "Utility.Wait", "StartTimer", "SetStage", "MoveTo"):
            self.assertNotIn(forbidden, body)


# sha256 of OfferAdaBrakeInquiry's text, declaration to the line before EndFunction, at ebb7f763 (the base).
BASE_ADA_FUNCTION_SHA256 = "dddb8c1d12c9f276be7596a8f4548be654b0ed746725363164f319530f376283"


class AdaGivesHerAccount(unittest.TestCase):
    def test_the_account_is_acknowledged_and_recorded_once(self):
        p = Person(self).accepted()
        before = p.facts()
        self.assertEqual(p.objective(10), (True, False))
        seen = p.press("Pike", {ADA_MENU: [0], HISTORY: [0]})
        self.assertEqual(seen, [ADA_MENU, HISTORY])
        after = p.facts()
        self.assertEqual(after["state"], 3)
        self.assertEqual(p.objective(10), (False, True))       # hidden, complete
        self.assertEqual(p.objective(20), (True, False))       # Pritchard is owed the account
        self.assertFalse(p.journal.completed)
        self.assertEqual(p.said(), [])
        # Only the attributed account: no evidence, custody, stage or outcome of either quest.
        for key in ("main stages", "main done", "side stages", "evidence", "side outcome", "regard"):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual((after["busy"], after["talking"], after["registered"]), (False, False, 0))

    def test_she_must_be_acknowledged(self):
        for answer in (1, -1):
            with self.subTest(answer=answer):
                p = Person(self).accepted()
                before = p.facts()
                p.press("Pike", {ADA_MENU: [0], HISTORY: [answer]})
                self.assertEqual(p.facts(), before)
                self.assertEqual(p.notes(), 0)

    def test_something_else_is_her_old_business_and_not_now_is_nothing(self):
        p = Person(self).accepted()
        before = p.facts()
        self.assertEqual(p.press("Pike", {ADA_MENU: [1], A1 + "PikeHello": [0]}), [ADA_MENU, A1 + "PikeHello"])
        self.assertEqual(p.press("Pike", {ADA_MENU: [2]}), [ADA_MENU])
        self.assertEqual(p.press("Pike", {ADA_MENU: [-1]}), [ADA_MENU])
        self.assertEqual(p.facts(), before)
        self.assertEqual(p.said(), [])

    def test_a_box_open_for_600_virtual_seconds_alone_loses_nothing(self):
        p = Person(self).accepted()
        seen = p.press("Pike", {ADA_MENU: [(0, 600.0)], HISTORY: [(0, 600.0)]}, seconds=1300.0)
        self.assertEqual(seen, [ADA_MENU, HISTORY])
        self.assertEqual(p.v("inquiryState"), 3)
        self.assertEqual(p.said(), [])


class TheConversationIsLostWhileHerMenuIsOpen(unittest.TestCase):
    def test_asking_about_the_purchases_says_so_and_changes_nothing(self):
        names = list(losses(Person(self).accepted(), "ada"))
        self.assertEqual(len(names), 11)
        for name in names:
            with self.subTest(lost=name):
                p = Person(self).accepted()
                before = p.facts()
                seen = p.press("Pike", {ADA_MENU: [0]}, during={ADA_MENU: losses(p, "ada")[name]})
                self.assertEqual(seen, [ADA_MENU], "her account was shown to nobody")
                self.assertEqual(p.said(), [INTERRUPTED])
                restore(p)
                after = p.facts()
                moved = {k for k in after if after[k] != before[k]}
                self.assertEqual(moved, set(), "an interrupted question changed something")
                self.assertEqual(p.road_audio(), [])
                # Nothing is retried for the player, and nothing is closed to them: asking again works.
                p.pause(30.0)
                self.assertEqual(p.said(), [INTERRUPTED])
                self.assertEqual(p.press("Pike", {ADA_MENU: [0], HISTORY: [0]}), [ADA_MENU, HISTORY])
                self.assertEqual(p.v("inquiryState"), 3)
                self.assertEqual(p.said(), [INTERRUPTED])

    def test_the_other_answers_stay_silent(self):
        for answer in (1, 2, -1):
            for name in ("the player is more than 320 units away", "the speaker is talking", "a saved game is loaded"):
                with self.subTest(answer=answer, lost=name):
                    p = Person(self).accepted()
                    before = p.facts()
                    seen = p.press("Pike", {ADA_MENU: [answer]}, during={ADA_MENU: losses(p, "ada")[name]})
                    self.assertEqual(seen, [ADA_MENU])            # her old business is not opened either
                    self.assertEqual(p.said(), [])
                    restore(p)
                    after = p.facts()
                    self.assertEqual({k for k in after if after[k] != before[k]}, set())

    def test_every_interrupted_attempt_says_so_once(self):
        p = Person(self).accepted()
        for count in (1, 2, 3):
            p.press("Pike", {ADA_MENU: [0]}, during={ADA_MENU: losses(p, "ada")["the speaker is talking"]})
            restore(p)
            self.assertEqual(p.notes(), count)
            self.assertEqual(p.v("inquiryState"), 2)
        p.press("Pike", {ADA_MENU: [0], HISTORY: [0]})
        self.assertEqual((p.v("inquiryState"), p.notes()), (3, 3))

    def test_without_the_added_branch_the_refusal_is_silent(self):
        """The fault this change answers, shown on the source as it was."""
        old = changed_scripts(' ElseIf choice == 0\n'
                              '  ; The purchase question was chosen but this owned conversation was lost while the menu was open.\n'
                              '  ; Say so only: nothing is recorded, advanced or retried, and "Something else"/"Not now"/no answer stay silent.\n'
                              '  Debug.Notification("' + INTERRUPTED + '")\n', "")
        p = Person(self, scripts=old).accepted()
        seen = p.press("Pike", {ADA_MENU: [0]}, during={ADA_MENU: losses(p, "ada")["the speaker is talking"]})
        self.assertEqual((seen, p.said(), p.v("inquiryState")), ([ADA_MENU], [], 2))


class ALoadAndAStaleOwner(unittest.TestCase):
    def test_a_load_ends_the_owned_conversation_and_keeps_what_was_earned(self):
        p = Person(self).heard()
        before = p.facts()
        seen = p.press("Pike", {ADA_MENU: [0]}, during={ADA_MENU: p.s.load_game})
        self.assertEqual(seen, [ADA_MENU])
        self.assertEqual(p.facts(), before)                  # state 3 and its markers, as earned
        self.assertEqual(p.said(), [INTERRUPTED])

    def test_a_stale_owner_cannot_touch_the_conversation_that_replaced_it(self):
        p = Person(self).accepted()

        def load_and_ask_again():
            p.s.load_game()                                  # ends the first owner, and frees the claim
            p.s.press_activate(REF + "Pike")                 # a second conversation, while the first box is open
        seen = p.press("Pike", {ADA_MENU: [(0, 20.0), 0], HISTORY: [(0, 40.0)]}, during={ADA_MENU: load_and_ask_again}, seconds=5.0)
        self.assertEqual(seen, [ADA_MENU, ADA_MENU, HISTORY])
        # The first box is still open, and so is the second conversation's account.
        self.assertEqual((p.v("inquiryState"), p.v("inquiryBusy"), p.said()), (2, True, []))
        owner = p.v("inquiryEpoch")
        p.pause(25.0)
        # The first box has come back with "About the brake-shoe purchases": it is told, and owns nothing.
        self.assertEqual(p.said(), [INTERRUPTED])
        self.assertEqual((p.v("inquiryState"), p.v("inquiryBusy"), p.v("inquiryEpoch"), len(p.s.remote)), (2, True, owner, 1))
        p.pause(30.0)
        # The second conversation finishes as if the first had never been.
        self.assertEqual((p.v("inquiryState"), p.v("inquiryBusy"), len(p.s.remote)), (3, False, 0))
        self.assertEqual((p.objective(10), p.objective(20)), ((False, True), (True, False)))
        self.assertEqual(p.said(), [INTERRUPTED])

    def test_a_registration_that_fails_is_said_and_opens_no_box(self):
        p = Person(self).accepted()
        before = p.facts()
        p.s.register_result = False
        self.assertEqual(p.press("Pike"), [])
        self.assertEqual(p.said(), [UNRESOLVED])
        p.s.register_result = True
        self.assertEqual(p.facts(), before)


class AfterTheAccount(unittest.TestCase):
    def test_she_can_be_asked_again_and_nothing_is_recorded_twice(self):
        p = Person(self).heard()
        before = p.facts()
        p.press("Pike", {ADA_MENU: [0], HISTORY: [0]})
        p.press("Pike", {ADA_MENU: [0], HISTORY: [1]})
        p.press("Pike", {ADA_MENU: [2]})
        self.assertEqual(p.facts(), before)
        self.assertEqual(p.said(), [])

    def test_once_reported_she_has_only_her_old_business(self):
        p = Person(self).heard()
        p.press("Pritchard", {REPORT: [0], REPORTED: [1]})
        self.assertEqual(p.press("Pike", {A1 + "PikeHello": [0]}), [A1 + "PikeHello"])


class PritchardsReport(unittest.TestCase):
    def test_nothing_is_complete_until_the_report_is_acknowledged(self):
        for answer in (1, -1):
            with self.subTest(answer=answer):
                p = Person(self).heard()
                before = p.facts()
                self.assertEqual(p.press("Pritchard", {REPORT: [answer]}), [REPORT])
                self.assertEqual(p.facts(), before)
                self.assertEqual((p.objective(10), p.objective(20)), ((False, True), (True, False)))
                self.assertEqual(p.road_audio(), [])

    def test_a_report_lost_while_its_box_is_open_is_not_a_report(self):
        for name in ("the player is more than 320 units away", "the speaker is talking", "a saved game is loaded"):
            with self.subTest(lost=name):
                p = Person(self).heard()
                before = p.facts()
                self.assertEqual(p.press("Pritchard", {REPORT: [0]}, during={REPORT: losses(p, "sheriff")[name]}), [REPORT])
                restore(p)
                after = p.facts()
                self.assertEqual({k for k in after if after[k] != before[k]}, set())
                self.assertEqual(p.road_audio(), [])

    def test_not_now_completes_the_report_and_starts_no_road(self):
        """Index 1 of "Tell me about the roads." / "Not now."."""
        p = Person(self).heard()
        before = p.facts()
        plays = len(p.s.sound_plays)
        seen = p.press("Pritchard", {REPORT: [0], REPORTED: [1]}, seconds=20.0)
        self.assertEqual(seen, [REPORT, REPORTED])
        after = p.facts()
        self.assertEqual(after["state"], 4)
        # Both objectives complete and neither an active target; the local journal closed.
        self.assertEqual((p.objective(10), p.objective(20)), ((False, True), (False, True)))
        self.assertTrue(p.journal.completed)
        # No road audio, no hand-off page, nobody moved, no travel point, stage or outcome.
        self.assertEqual(p.s.sound_plays[plays:], [])
        self.assertNotIn(HANDOFF, p.s.messages_shown)
        self.assertNotIn(A1 + "PritchardHandOff", p.s.messages_shown)
        for key in ("main stages", "main done", "side stages", "evidence", "side outcome", "regard", "player's cell", "people at"):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(p.s.player.pos[:2], (p.sheriff.pos[0] - 50.0, p.sheriff.pos[1]))   # where the person walked to
        self.assertEqual((p.s.fades, after["busy"], after["talking"], after["registered"]), (0, False, False, 0))
        self.assertEqual(p.said(), [])

    def test_the_other_ways_of_not_choosing_the_roads_start_none_either(self):
        p = Person(self).heard()
        p.press("Pritchard", {REPORT: [0], REPORTED: [-1]}, seconds=20.0)
        self.assertEqual((p.v("inquiryState"), p.road_audio()), (4, []))
        self.assertNotIn(HANDOFF, p.s.messages_shown)
        for name in ("the player is more than 320 units away", "a saved game is loaded"):
            with self.subTest(lost=name):
                q = Person(self).heard()
                q.press("Pritchard", {REPORT: [0], REPORTED: [0]}, during={REPORTED: losses(q, "sheriff")[name]}, seconds=20.0)
                # The report was acknowledged before the box: it stands. The roads were not shown.
                self.assertEqual((q.v("inquiryState"), q.road_audio()), (4, []))
                self.assertNotIn(HANDOFF, q.s.messages_shown)

    def test_the_roads_are_index_0_and_are_still_there(self):
        p = Person(self).heard()
        plays = len(p.s.sound_plays)
        seen = p.press("Pritchard", {REPORT: [0], REPORTED: [0], HANDOFF: [0]}, seconds=20.0)
        self.assertEqual(seen, [REPORT, REPORTED, HANDOFF])
        self.assertEqual(p.v("inquiryState"), 4)
        self.assertEqual([(name, on) for name, on, _ in p.s.sound_plays[plays:]], [(ROAD_SOUND, p.sheriff)])
        self.assertEqual((p.objective(10), p.objective(20), p.journal.completed), ((False, True), (False, True), True))

    def test_after_not_now_the_roads_can_still_be_asked_for(self):
        """The finished inquiry no longer takes Pritchard's conversation: what he had before it is back."""
        p = Person(self).heard()
        p.press("Pritchard", {REPORT: [0], REPORTED: [1]}, seconds=20.0)
        p.s.answers = {}
        p.s.walk_to(REF + "Pritchard")
        p.s.press_activate(REF + "Pritchard")
        with self.assertRaises(SimError) as stopped:
            p.pause(5.0)
        opened = str(stopped.exception)
        self.assertIn("opened and nobody is there to answer it", opened)
        self.assertIn("TLM_MSG_MB_Hub ", opened)                # the Mercy briefing's own road directions
        self.assertEqual(p.v("inquiryState"), 4)

    def test_a_not_now_read_as_roads_would_be_caught(self):
        """A fault put in on purpose: the two buttons the wrong way round."""
        wrong = changed_scripts("roads = afterReport == 0 && InquiryContext(speakerActor,0,generation)",
                                "roads = afterReport == 1 && InquiryContext(speakerActor,0,generation)")
        p = Person(self, scripts=wrong).heard()
        p.press("Pritchard", {REPORT: [0], REPORTED: [1], HANDOFF: [0]}, seconds=20.0)
        self.assertEqual([name for name, _, _ in p.road_audio()], [ROAD_SOUND])
        self.assertIn(HANDOFF, p.s.messages_shown)


class TheOfferItself(unittest.TestCase):
    def test_delivery_is_acknowledged_before_anything_is_asked(self):
        p = Person(self)
        seen = p.deliver()
        self.assertEqual(seen, [A1 + "PritchardCase", A1 + "DebriefEvaded", INQ + "SayInquiryOfferDead"])
        mq = p.s.quests["TLM_MQ01"]
        self.assertTrue({50, 60} <= set(mq.done))
        self.assertFalse(mq.displayed.get(20, False))         # the delivered objective is not left as a target
        self.assertEqual((p.v("inquiryState"), p.objective(10), p.objective(20)), (2, (True, False), (False, False)))
        self.assertEqual(p.road_audio(), [])

    def test_the_wording_for_a_dead_marshal_needs_a_dead_marshal(self):
        p = Person(self)
        p.s.placed[REF + "Marshal"].dead = False
        self.assertEqual(p.deliver()[-1], INQ + "SayInquiryOffer")
        self.assertEqual(p.v("inquiryState"), 2)

    def test_a_minute_first_starts_no_journal_and_no_road(self):
        p = Person(self)
        p.deliver(offer=1)
        self.assertEqual((p.v("inquiryState"), p.journal.running, p.road_audio()), (1, False, []))
        self.assertNotIn(HANDOFF, p.s.messages_shown)


if __name__ == "__main__":
    unittest.main(verbosity=2)
