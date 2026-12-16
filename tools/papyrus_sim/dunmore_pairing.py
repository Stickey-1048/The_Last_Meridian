"""The Dunmore hold-up menu as the current scripts are paired with it.

`TLM:Act1Walk.TalkDunmore` reads the player's answer by the button's place in
the message. The base plugin (tools/PluginBuilder/SpecAct1.cs) makes
TLM_MSG_A1_DunmoreHold in one order; the world-slice build changes the caption
(tools/WorldSliceBuilder/PrivateRoadVoices.cs, from
tools/PrivateRoadVoices/audio-map.json) and then clarifies two buttons and puts
the five in another order (tools/WorldSliceBuilder/DunmoreSafeChoices.cs). The
current script is written for that second order. The stand-in's plugin
description is of the base plugin, so a test of the current script against it
answers one thing and is taken as another.

The world-slice builder cannot be run where these tests run (it needs the
earlier world build and the game's master). This module is the explicit
stand-in for those two steps ON THIS ONE MESSAGE, and it is checked rather than
trusted:

  * the old labels, the renames, the order and the caption are READ OUT of
    DunmoreSafeChoices.cs each time, not copied here; a file this cannot read
    exactly is refused;
  * the caption is made from audio-map.json the way PrivateRoadVoices.cs makes
    it, and must be the one DunmoreSafeChoices.cs demands;
  * the description must meet the same demands DunmoreSafeChoices.Apply makes
    (the exact caption, the exact five labels in the old order, no conditions)
    or nothing is changed;
  * what each answer does is READ OUT of the script (which branch flips the
    coin, which starts the fight, which asks about the share, which calls the
    sheriff, which does nothing), and must agree, button by button, with what
    each label says. A description and a script that do not agree are refused
    before anybody plays.

The paired session also models the opening add-on's versioned 08DD offer
in memory. Its legacy 084A stays unchanged. A stand-in cannot prove the
shipping add-on's contents or make an absent add-on work in the game.

It writes a copy. The base description, the recorded game runs and the tests
that replay them are not touched and do not use this.

NOT SEEN IN THE GAME, and not the builder's output: nothing here says the
world-slice plugin holds this message. tools/DunmoreSafeChoices/check_world050.py
is the check of the built file, on a machine that has it. The other things the
world-slice build changes (the Talbot caption, the recorded sounds, the world)
are not in this copy.
"""
import copy
import json
import re
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REORDER_SOURCE = ROOT / "tools" / "WorldSliceBuilder" / "DunmoreSafeChoices.cs"
CAPTION_SOURCE = ROOT / "tools" / "PrivateRoadVoices" / "audio-map.json"
MESSAGE = "TLM_MSG_A1_DunmoreHold"
FORM_ID = 0x849
FORM_KEY = "%06X:TheLastMeridian.esp" % FORM_ID

# What a button is, by what it says to the player. The five kinds are the
# script's five roads; the labels are those of the builders, before and after
# the rename. A label that is none of these is refused.
LABEL_ACTION = {
    "[Call for help] Sheriff! Over here!": "help",
    "[Leave] I'm walking away.": "leave",
    "[Leave the caravan] I'm walking away.": "leave",
    "What kind of share?": "share",
    "What if I help you?": "share",
    "[Risk combat] Pritchard hangs road-takers. Leave.": "risk",
    "[Fight] Let them go.": "fight",
}
ACTIONS = ("help", "leave", "share", "risk", "fight")


class PairingError(Exception):
    """The menu and the script do not go together, or cannot be shown to."""


class Button(int):
    """A button of the hold-up menu as the proven pairing gives it for a road.
    It is the button's place and can be used as one; it also says which road
    it was proven for, which a bare number does not."""

    def __new__(cls, place, road):
        button = super().__new__(cls, place)
        button.road = road
        return button

    def __repr__(self):
        return "Button(%d, %r)" % (int(self), self.road)


class RawButton(int):
    """A button of the hold-up menu pressed by its number ON PURPOSE: for a
    test of an older order or of a fault, which must say so by writing this.
    It claims nothing about what the script does with that number. The tests
    of the current chapter do not use it (test_dunmore_pairing checks that)."""

    def __repr__(self):
        return "RawButton(%d)" % int(self)


def button_for(hold: dict, answer):
    """The button for an answer to the hold-up menu: a road's name, a button
    this pairing proved, or a RawButton. Anything else is refused, a bare
    number above all."""
    if isinstance(answer, RawButton):
        return answer
    if isinstance(answer, Button):
        if answer.road in hold and hold[answer.road] is answer:
            return answer
        raise PairingError("%r was not proven for the menu and scripts this person plays" % (answer,))
    if isinstance(answer, str) and answer in hold:
        return hold[answer]
    raise PairingError("the hold-up menu is answered by road %r (or, on purpose, by RawButton), not by %r"
                       % (sorted(hold), answer))


def check_waiting(waiting, hold: dict):
    """What is about to answer the hold-up box, however it was put there."""
    if waiting:
        button_for(hold, waiting[0])
        if isinstance(waiting[0], str):
            raise PairingError("the hold-up answer %r was put in by name without the person's press()" % waiting[0])


# ------------------------------------------------- the builder's own words

_STRING = r'"((?:[^"\\]|\\.)*)"'


def _one(pattern, text, what):
    found = re.findall(pattern, text, re.S)
    if len(found) != 1:
        raise PairingError("%s: %s is there %d times, not once" % (REORDER_SOURCE.name, what, len(found)))
    return found[0]


def _strings(text):
    return [json.loads('"%s"' % s) for s in re.findall(_STRING, text)]


def canonical(source: Path = REORDER_SOURCE) -> dict:
    """The transformation, read out of the builder's source."""
    text = source.read_text()
    caption = json.loads('"%s"' % _one(r'const string caption=' + _STRING + ';', text, "the caption"))
    old = _strings(_one(r'string\[\] old=\{(.*?)\};', text, "the old labels"))
    renames = re.findall(r'buttons\[(\d+)\]\.Text=' + _STRING + ';', text)
    if len(renames) != 2 or {int(place) for place, _ in renames} != {2, 3}:
        raise PairingError("%s must clarify exactly the share and leave labels" % source.name)
    order = [int(x) for x in _one(r'int\[\] order=\{([0-9,]+)\};', text, "the order").split(",")]
    form = int(_one(r'new FormKey\(ModKey\.FromNameAndExtension\("TheLastMeridian\.esp"\),0x([0-9A-Fa-f]+)\)', text, "the form"), 16)
    edid = _one(r'm\.EditorID=="([A-Za-z0-9_]+)"', text, "the message's name")
    if form != FORM_ID or edid != MESSAGE:
        raise PairingError("%s is about %s %X, not %s %X" % (source.name, edid, form, MESSAGE, FORM_ID))
    if len(old) != 5 or sorted(order) != [0, 1, 2, 3, 4]:
        raise PairingError("%s does not put five buttons in an order of five" % source.name)
    new = list(old)
    renamed = [(int(place), json.loads('"%s"' % words)) for place, words in renames]
    for place, words in renamed:
        new[place] = words
    return {"caption": caption, "old": old, "labels": [new[i] for i in order], "order": order,
            "renamed": next(r for r in renamed if r[0] == 3), "renames": renamed}


def voiced_caption(source: Path = CAPTION_SOURCE) -> str:
    """The caption as PrivateRoadVoices.cs makes it: speaker, colon, the line in quotes."""
    rows = [r for r in json.loads(source.read_text())["lines"] if r["messageId"] == FORM_ID]
    if len(rows) != 1 or rows[0]["messageEdid"] != MESSAGE:
        raise PairingError("%s has no one line for %s" % (source.name, MESSAGE))
    return '%s: "%s"' % (rows[0]["speaker"], rows[0]["text"])


# ------------------------------------------------------- the description

def hold_message(description: dict) -> dict:
    found = [m for m in description.get("Messages", []) if m["EditorId"] == MESSAGE]
    if len(found) != 1 or found[0]["FormKey"] != FORM_KEY:
        raise PairingError("the description has no one %s at %s" % (MESSAGE, FORM_KEY))
    return found[0]


def labels(description: dict) -> list:
    return [b["Text"] for b in hold_message(description)["Buttons"]]


def apply(description: dict, rule: dict = None, caption: str = None) -> dict:
    """The two world-slice steps on this one message, in the builder's order,
    with the builder's demands. Changes the description given; refuses, and
    changes nothing, if a demand is not met."""
    rule = rule or canonical()
    caption = voiced_caption() if caption is None else caption
    if caption != rule["caption"]:
        raise PairingError("the voiced caption is not the one the reorder demands: %r" % caption)
    message = hold_message(description)
    buttons = message["Buttons"]
    if len(buttons) != 5 or [b["Text"] for b in buttons] != rule["old"] or any(b["Conditions"] for b in buttons):
        raise PairingError("Expected exact current Dunmore caption and unconditional five choices: the description has %r"
                           % [b["Text"] for b in buttons])
    if not message.get("Box"):
        raise PairingError("%s is not a box with buttons" % MESSAGE)
    renamed = [dict(b) for b in buttons]
    for place, words in rule["renames"]:
        renamed[place]["Text"] = words
    message["Text"] = caption
    message["Buttons"] = [renamed[i] for i in rule["order"]]
    return message


# The optional opening add-on owns this form. It is never a master of the
# base plugin. Model only its exact file-local lookup on a paired session.
OFFER_FILE = "TLMCommonwealthOpening141.esp"
OFFER_ID = 0x8DD
OFFER = "TLM_MSG_A1_DunmoreOffer693"
OFFER_LABELS = ("[Leave] No deal. I'm leaving.", "[Help rob the wagon] Take the share.")


def offer_buttons(description: dict) -> list:
    """Derive a private copy from the unchanged base offer. No base writes."""
    legacy = "TLM_MSG_A1_DunmoreShare"
    key = "00084A:TheLastMeridian.esp"
    rows = [m for m in description["Messages"] if m.get("EditorId") == legacy or m.get("FormKey") == key]
    expected = [{"Text": text, "Conditions": []} for text in OFFER_LABELS]
    if (len(rows) != 1 or rows[0].get("EditorId") != legacy or rows[0].get("FormKey") != key
            or rows[0].get("Box") is not True or rows[0].get("Buttons") != expected[::-1]):
        raise PairingError("expected the original unconditional, accept-first 084A offer")
    return copy.deepcopy(rows[0]["Buttons"][::-1])


def _offer_lookup(session):
    from sim import Message

    if OFFER in session.forms or OFFER_FILE in session.plugin.get("Masters", []):
        raise PairingError("ambiguous opening offer in the base description")
    offer = Message(OFFER, True, offer_buttons(session.plugin))
    lookup = session.g_game_getformfromfile

    def resolve(form_id, filename):
        if form_id == OFFER_ID and filename == OFFER_FILE:
            return offer
        return lookup(form_id, filename)

    session.g_game_getformfromfile = resolve
    return offer


def _offer_branch(code: str) -> bool:
    """The guarded single Show and positive decision must enclose stage 33."""
    if "offer693" not in code and "SayDunmoreShare" not in code:
        return False
    lines = [line.strip() for line in code.splitlines() if line.strip()]
    gate = [
        'Message offer693 = Game.GetFormFromFile(0x8DD,"TLMCommonwealthOpening141.esp") as Message',
        "int offerEpoch = openingVoiceEpoch",
        "int offerAnswer693 = -1",
        "If offer693 && offer693 != SayDunmoreShare",
        "offerAnswer693 = ShowLine(offer693)",
        "EndIf",
        'Debug.Trace("TLM_DUNMORE_OFFER ANSWER raw=" + offerAnswer693)',
        "If offerAnswer693 == 1",
        "ShowLine(SayDunmoreDeal)",
        "TLM_MQ01.SetStage(33)",
    ]
    # The refusal may display one guarded hint. No other commands are allowed.
    tail = [
        'Game.GetPlayer().AddItem(Caps, DEAL_SHARE)',
        'EndIf',
        'ElseIf offerAnswer693 == 0 && begun && talking && !quiet',
        'TLM:MQ01Quest offerRoad = HelpRoad()',
        'If offerRoad && speakerActor && speakerActor == Alias_Dunmore.GetActorReference() && !speakerActor.IsDead() && !speakerActor.IsDisabled() && !speakerActor.IsInCombat() && !Game.GetPlayer().IsInCombat()',
        'If TLM_MQ01.IsRunning() && !TLM_MQ01.GetStageDone(37) && !TLM_MQ01.GetStageDone(40) && offerRoad.ResolutionStagesSet() == 0 && offerRoad.IsLive() && !offerRoad.SheriffHelpPending && !helpReturnDue && offerEpoch == openingVoiceEpoch',
        'Debug.Notification("Talk to Dunmore now for [Call for help].")',
        'EndIf',
        'EndIf',
        'EndIf',
    ]
    # Payment predicates have their own executable fault test in test_act1.
    if (lines[:len(gate)] != gate or len(lines) != len(gate) + len(tail) + 1
            or not lines[len(gate)].startswith("If Caps")
            or lines[-len(tail):] != tail):
        raise PairingError("the versioned offer must select the deal only on explicit answer 1")
    return True


# ------------------------------------------------------------ the script

_BRANCH = re.compile(r'^\s*(?:Else)?If answer == (\d+)\b(.*)$')


def script_actions(scripts: Path) -> dict:
    """What TalkDunmore does with each answer, from what the branch holds.
    A branch that is not plainly one of the five is refused."""
    text = (Path(scripts) / "Act1Walk.psc").read_text()
    body = re.findall(r'^Function TalkDunmore\(.*?^EndFunction', text, re.S | re.M)
    if len(body) != 1:
        raise PairingError("Act1Walk.psc has no one TalkDunmore")
    lines = body[0].splitlines()
    asked = [i for i, l in enumerate(lines) if "int answer = " in l and "SayDunmoreHold" in l]
    if len(asked) != 1:
        raise PairingError("TalkDunmore does not ask the hold-up question exactly once")
    starts = [(i, int(m.group(1)), m.group(2)) for i, l in enumerate(lines) for m in [_BRANCH.match(l)] if m and i > asked[0]]
    actions = {}
    for n, (at, index, rest) in enumerate(starts):
        end = starts[n + 1][0] if n + 1 < len(starts) else len(lines) - 1
        code = "\n".join(l.split(";")[0] for l in lines[at + 1:end])
        coin, turns, fight = "Coin()" in code, "ShowLine(SayDunmoreTurns)" in code, "SetStage(37)" in code
        share, sheriff = _offer_branch(code), "CallSheriffHelp()" in code
        if coin and turns and fight and "ShowLine(SayDunmoreBreaks)" in code and "SetStage(31)" in code and not (share or sheriff):
            action = "risk"
        elif turns and fight and not (coin or share or sheriff or "SetStage(31)" in code):
            action = "fight"
        elif share and "SetStage(33)" in code and not (coin or turns or fight or sheriff):
            action = "share"
        elif sheriff and not (coin or turns or fight or share or "SetStage" in code):
            action = "help"
        elif not (coin or turns or fight or share or sheriff or "SetStage" in code or "StartCombat" in code):
            # Nothing but, at most, sending home a sheriff already called.
            left = [l.strip() for l in code.splitlines() if l.strip() and l.strip() != "EndIf"]
            if left not in ([], ["HelpRoad().EndSheriffHelp()"]):
                raise PairingError("TalkDunmore, answer %d: not plainly one of the five roads: %r" % (index, left))
            action = "leave"
        else:
            raise PairingError("TalkDunmore, answer %d: not plainly one of the five roads" % index)
        if index in actions:
            raise PairingError("TalkDunmore reads answer %d twice" % index)
        actions[index] = action
    if sorted(actions) != [0, 1, 2, 3, 4] or sorted(actions.values()) != sorted(ACTIONS):
        raise PairingError("TalkDunmore does not read five answers as the five roads: %r" % actions)
    return actions


# ----------------------------------------------------------- the pairing

def contract(description: dict, scripts: Path) -> dict:
    """Which button to press for which road: only if every button says what
    the script does with it. Otherwise refused, naming the first that does not."""
    said = labels(description)
    does = script_actions(scripts)
    if len(said) != 5:
        raise PairingError("%s has %d buttons and the script reads five answers" % (MESSAGE, len(said)))
    for index, label in enumerate(said):
        if label not in LABEL_ACTION:
            raise PairingError("%s, button %d: %r is not a label of the hold-up menu" % (MESSAGE, index, label))
        if LABEL_ACTION[label] != does[index]:
            raise PairingError("the menu and the script are not a pair: button %d reads %r and TalkDunmore takes answer %d as '%s'"
                               % (index, label, index, does[index]))
    return {does[i]: Button(i, does[i]) for i in range(5)}


_made = {}


def paired_plugin(base_plugin: Path, scripts: Path):
    """A copy of the base description with the paired menu, beside copies of
    the two files that go with it, and the contract proven for these scripts.
    Returns (plugin path, vanilla path, {road: button})."""
    base_plugin = Path(base_plugin)
    key = (str(base_plugin), base_plugin.stat().st_mtime_ns)
    if key not in _made:
        data = json.loads(base_plugin.read_text())
        apply(data)
        if labels(data) != canonical()["labels"]:
            raise PairingError("the copy does not hold the builder's five labels in the builder's order")
        folder = Path(tempfile.mkdtemp(prefix="tlm-dunmore-pair-"))
        (folder / base_plugin.name).write_text(json.dumps(data))
        for name in ("TheLastMeridian.vanilla.json", "TheLastMeridian.arrivals.json"):
            shutil.copy(base_plugin.with_name(name), folder / name)
        _made[key] = (folder / base_plugin.name, folder / "TheLastMeridian.vanilla.json", data)
    plugin, vanilla, data = _made[key]
    return plugin, vanilla, contract(copy.deepcopy(data), scripts)


def guard(session, hold: dict):
    """Has the session ask, each time the hold-up box opens, whether what is
    about to answer it is a proven button or a RawButton: whether it came
    through the person's press(), by the message's full name, or was put
    straight into the session's answers. sim.py is not changed: the session
    looks its natives up by name, on itself."""
    offer = _offer_lookup(session)
    show = session.n_message_show

    def guarded_show(message, context, *floats):
        if message.editor_id == MESSAGE:
            check_waiting(session.answers.get(MESSAGE), hold)
        if message.editor_id == OFFER:
            if message is not offer or not message.box or message.buttons != offer_buttons(session.plugin):
                raise PairingError("the versioned offer must have Leave first and explicit acceptance second")
        return show(message, context, *floats)

    session.n_message_show = guarded_show
