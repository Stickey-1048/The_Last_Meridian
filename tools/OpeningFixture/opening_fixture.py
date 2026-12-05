"""The current private opening's metadata, made into a fixture for the existing
stand-in engine.

It joins two reviewed packets and nothing else:

  * docs/development/private-opening-050  the property bindings, read and
    checked by tools/BindingGraph/binding_graph.py;
  * docs/development/private-opening-059  the stored runtime records: alias
    tables, quest stages and objectives, messages with their buttons in order,
    globals, placed actors, actor bases.

and writes a description in the form tools/papyrus_sim/sim.py already reads.
It is apart from the older builders and does not use their output. Quest
running/highest-completed-stage reads use existing modeled Quest state only;
an unresolved record is not given state to make either read succeed.

What it holds to:

  * A script's bindings are taken by (quest FormKey, whole script name). The
    older quest's and the playable quest's TLM:Act1Walk are two instances on
    two quests, each with its own bindings; the older one stays incomplete.
  * Only owned records whose content is in the metadata are made, and only as
    classes the engine already has. Everything else is listed as UNSUPPORTED,
    with the reason, and a script that touches it stops the session there:
    nothing is given a stand-in value.
  * A stored alias selector is a selector. Before a quest starts every alias is
    empty. The engine's own rule for a quest that starts ("forced" aliases take
    their reference; see sim.Session.start_quest and what it marks [assumed])
    is used only for a selector whose reference is itself in the metadata, and
    that is the engine's rule, not an observed fill.
  * No quest carries the StartGameEnabled flag, so entering the game starts
    none. What starts them in the product is not in the metadata.

NOT A GAME TEST, not a compile. Nothing here speaks, plays, walks or says what
a native returns. The one observed race (native-state061.json) is evidence
about one actor at one moment and is not used as a rule for anybody.
"""
import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "BindingGraph"))
sys.path.insert(0, str(ROOT / "tools" / "papyrus_sim"))
import binding_graph as bg                                      # noqa: E402
import sim                                                      # noqa: E402
import entry_supplement105 as entry105                            # noqa: E402

RUNTIME = ROOT / "docs" / "development" / "private-opening-059"
NATIVES = ROOT / "tools" / "papyrus_natives.json"
PACKET_FILES = ("runtime.json", "native-evidence.json", "native-state061.json")
EXPECTED = {"aliases": 110, "quests": 5, "messages": 69, "globals": 11, "placedActors": 11, "npcBases": 7, "stockKinds": 11}
STAGE_ITEM_FLAGS = {"0": False, "CompleteQuest": True}           # what the engine's stages can say
# The engine's quest natives that only read. Every other n_quest_* (those it has now and any it is
# given later), start_quest, stop_quest and the delivery of an event are refused for a blocked quest.
QUEST_READS = {"n_quest_isrunning", "n_quest_iscompleted", "n_quest_getstagedone", "n_quest_getalias",
               "n_quest_isobjectivedisplayed", "n_quest_isobjectivecompleted", "n_quest_getcurrentstageid"}


class FixtureError(bg.GraphError):
    """The metadata cannot be made into a fixture as asked. Never worked around."""


class Unsupported:
    """One thing the fixture does not make, and why."""

    def __init__(self, kind, where, what, why):
        self.kind, self.where, self.what, self.why = kind, where, what, why

    def __repr__(self):
        return "UNSUPPORTED %s [%s] %s: %s" % (self.kind, self.where, self.what, self.why)


class Unresolved:
    """What a property is bound to when the metadata does not hold the record.
    It is bound (a script that asks whether it is None is told it is not) and
    it is nothing more: any use of it stops the session."""

    def __init__(self, form_key, kind, why):
        object.__setattr__(self, "_told", (form_key, kind, why))

    @staticmethod
    def of(form_key, kind, why):
        """One of a class named for what it stands for, so that the engine's own
        "X.Call is not modelled" names the record and not just this class."""
        return type("Unresolved<%s %s>" % (kind, form_key), (Unresolved,), {})(form_key, kind, why)

    def __repr__(self):
        return "[unresolved %s %s: %s]" % (self._told[1], self._told[0], self._told[2])

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        raise sim.SimError("the stand-in was asked for %s of %r" % (name, self))

    def __eq__(self, other):
        if other is self:
            return True
        raise sim.SimError("a script compared %r with %r; what it is cannot be said" % (self, other))

    def __ne__(self, other):
        return not self.__eq__(other)

    __hash__ = object.__hash__


class UnresolvedAlias(sim.Alias):
    """An alias whose stored selector the fixture cannot follow (its reference
    is not in the metadata, or it is created when the quest starts). Asking
    what it holds stops the session; a script that fills it itself has filled it."""
    _UNSET = object()

    @property
    def ref(self):
        held = self.__dict__.get("_held", self._UNSET)
        if held is self._UNSET:
            raise sim.SimError("%r was asked what it holds: %s. Not answered" % (self, self.__dict__.get("why", "unresolved")))
        return held

    @ref.setter
    def ref(self, value):
        if value is None and "_held" not in self.__dict__:
            return                                  # the engine's own "empty" at construction is not an answer
        self.__dict__["_held"] = value


def load_runtime(directory: Path = RUNTIME) -> dict:
    """runtime.json, after all three packet files are found to be exactly the
    bytes provenance.json pins: the canonical LF form or the raw export, by
    hash and length. Nothing is converted to find a match."""
    directory = Path(directory)
    for name in ("provenance.json",) + PACKET_FILES:
        if not (directory / name).is_file():
            raise FixtureError("%s is missing from %s" % (name, directory.name))
    try:
        provenance = json.loads((directory / "provenance.json").read_bytes().decode("utf-8"))
    except ValueError as bad:
        raise FixtureError("provenance.json cannot be read: %s" % bad)
    bg._need(provenance, dict, "provenance.json")
    if type(provenance.get("schema")) is not int or provenance["schema"] != 1:
        raise FixtureError("the 059 provenance is schema %r; schema 1 is the one read here" % (provenance.get("schema"),))
    files = bg._field(provenance, "files", dict, "provenance.json")
    if sorted(files) != sorted(PACKET_FILES):
        raise FixtureError("provenance.json does not pin exactly %s" % (PACKET_FILES,))
    raw = {}
    for name in PACKET_FILES:
        pin = bg._need(files[name], dict, "provenance.json.files.%s" % name)
        approved = {(bg._field(pin, "sha256", str, name), bg._field(pin, "bytes", int, name)),
                    (bg._field(pin, "rawExportSHA256", str, name), bg._field(pin, "rawExportBytes", int, name))}
        raw[name] = (directory / name).read_bytes()
        if (hashlib.sha256(raw[name]).hexdigest().upper(), len(raw[name])) not in approved:
            raise FixtureError("%s is neither pinned form of the file (%d bytes)" % (name, len(raw[name])))
    try:
        return json.loads(raw["runtime.json"].decode("utf-8"))
    except ValueError as bad:
        raise FixtureError("runtime.json cannot be read: %s" % bad)


def _key(link, where):
    return bg._field(bg._need(link, dict, where), "formKey", str, where)


class Fixture:
    """The two packets joined. Raises FixtureError where they do not agree."""

    def __init__(self, graph: bg.Graph, runtime: dict, entry_supplement=None):
        self.graph = graph
        expected = dict(EXPECTED)
        if entry_supplement is not None:
            try:
                runtime = entry105.merge(runtime, graph, entry_supplement)
            except (ValueError, KeyError, TypeError) as bad:
                raise FixtureError("105 entry supplement refused: %s" % bad) from bad
            expected.update(quests=6, aliases=111)
        r = self.runtime = bg._need(runtime, dict, "runtime.json")
        index = graph.index

        def records(name, of=None):
            found = {}
            for i, row in enumerate(bg._field(r, name, list, "runtime.json")):
                where = "runtime.json.%s[%d]" % (name, i)
                rec = bg._field(bg._need(row, dict, where), "record", dict, where)
                key, kind = bg._field(rec, "formKey", str, where), bg._field(rec, "type", str, where)
                bg._field(rec, "editorId", str, where)
                if of and not kind.startswith(of):
                    continue
                if key in found:
                    raise FixtureError("%s: %s is there twice" % (where, key))
                # A record the bindings also index must be the same record: same name, kind and bytes.
                if key in index:
                    mine = (rec["editorId"], kind, bg._field(row, "provenance", dict, where).get("rawRecordSHA256"))
                    theirs = (index[key]["editorId"], index[key]["type"], index[key]["rawRecordSHA256"])
                    if mine != theirs:
                        raise FixtureError("%s: %s is %r here and %r in the bindings' index" % (where, key, mine, theirs))
                found[key] = row
            return found

        self.quests = records("questContent")
        self.messages = records("messagesAndGlobals", "Message")
        self.globals = records("messagesAndGlobals", "Global")
        self.placed_actors = records("placedActors")
        self.npc_bases = records("npcBases")
        self.aliases = {}                              # (quest FormKey, alias id) -> the stored alias
        for i, table in enumerate(bg._field(r, "aliasTables", list, "runtime.json")):
            where = "runtime.json.aliasTables[%d]" % i
            quest = _key(bg._field(bg._need(table, dict, where), "quest", dict, where), where + ".quest")
            if quest not in self.quests:
                raise FixtureError("%s: aliases of %s, a quest whose content is not in the packet" % (where, quest))
            for a in bg._field(table, "aliases", list, where):
                at = "%s.aliases" % where
                ident = (quest, bg._field(bg._need(a, dict, at), "id", int, at))
                for name in ("name", "kind", "storedFillRule", "flags"):
                    bg._field(a, name, str, "%s[%d]" % (at, ident[1]))
                if ident in self.aliases:
                    raise FixtureError("%s: alias %d is defined twice" % (where, ident[1]))
                self.aliases[ident] = a
        self.stock_kinds = {}
        for i, row in enumerate(bg._field(r, "stockLinkRecordKinds", list, "runtime.json")):
            where = "runtime.json.stockLinkRecordKinds[%d]" % i
            key, kind = bg._field(bg._need(row, dict, where), "formKey", str, where), bg._field(row, "recordKind", str, where)
            if self.stock_kinds.setdefault(key, kind) != kind:
                raise FixtureError("%s: %s is given two record kinds" % (where, key))
        counts = {"aliases": len(self.aliases), "quests": len(self.quests), "messages": len(self.messages), "globals": len(self.globals),
                  "placedActors": len(self.placed_actors), "npcBases": len(self.npc_bases), "stockKinds": len(r["stockLinkRecordKinds"])}
        if counts != expected:
            raise FixtureError("the packet holds %r; the reviewed packet holds %r" % (counts, expected))
        if bg._field(r, "loadOrder", list, "runtime.json") != graph.load_order or r.get("plugins") != graph.bindings.get("plugins"):
            raise FixtureError("the runtime packet and the bindings are not of the same three plugins")
        for key, row in self.placed_actors.items():
            if _key(row["record"].get("Base"), key + ".Base") not in self.npc_bases:
                raise FixtureError("%s is placed from a base that is not in the packet" % key)
        # Every attachment's quest has its content, and every alias a property names is defined.
        for a in list(graph.attachments.values()):
            if a.quest not in self.quests:
                raise FixtureError("%s is attached to %s, whose content is not in the packet" % (a.script, a.quest))
            for prop, element in self._links(a):
                if element["alias"] != -1 and (element["target"]["formKey"], element["alias"]) not in self.aliases:
                    raise FixtureError("%s on %s.%s names alias %d of %s, which the alias tables do not define"
                                       % (a.script, a.quest, prop["name"], element["alias"], element["target"]["formKey"]))
                kind = index.get(element["target"]["formKey"], {}).get("type", "")
                if element["alias"] == -1 and kind.startswith(("Message", "Global")) and \
                        element["target"]["formKey"] not in self.messages and element["target"]["formKey"] not in self.globals:
                    raise FixtureError("%s on %s.%s is bound to %s, a %s whose content is not in the packet"
                                       % (a.script, a.quest, prop["name"], element["target"]["formKey"], kind))

    @staticmethod
    def _links(attachment):
        for p in attachment.properties:
            for e in ([p] if p["type"] == "object" else p["value"] if p["type"] == "object[]" else []):
                yield p, e

    # ---- what each stored thing becomes
    def buttons(self, editor_id: str) -> list:
        """The message's buttons, in the order the winning record stores them."""
        rows = [m for m in self.messages.values() if m["record"]["editorId"] == editor_id]
        if len(rows) != 1:
            raise FixtureError("%d messages are called %s" % (len(rows), editor_id))
        return [b["Text"] for b in rows[0]["record"].get("MenuButtons") or []]

    def _alias_fill(self, quest, a):
        """('forced <FormKey>', None) for a selector the engine's rule can follow, else (None, why)."""
        rule, fill = a["storedFillRule"], a.get("storedFill")
        if rule == "empty-no-stored-fill-selector":
            return None, None                           # stored empty: empty until a script fills it
        if rule == "forced-reference":
            key = _key(fill, "alias %d of %s" % (a["id"], quest))
            if key in self.placed_actors:
                return "forced " + key, None
            return None, "its stored selector is the reference %s (%s), whose record is not in the metadata" % (key, fill.get("ownedEditorId"))
        return None, "its stored selector is %s, which the engine has no rule for" % rule

    def _resolve(self, element, where, unsupported):
        """One link, as (description target, alias id or None), or an Unresolved."""
        key, alias = element["target"]["formKey"], element["alias"]
        if element["target"]["stockIdentifierOnly"] is True:
            kind = self.stock_kinds.get(key)
            if kind is None:
                raise FixtureError("%s: %s is a record of the game's with no header kind in the packet" % (where, key))
            unsupported.append(Unsupported("stock", where, key, "a record of the game's (%s by its header); only its identifier is known" % kind))
            return Unresolved.of(key, "stock " + kind, "a record of the game's; only its identifier and header kind are known")
        if alias != -1:
            return (self.quests[key]["record"]["editorId"], alias) if key in self.quests else None
        for table in (self.quests, self.messages, self.globals):
            if key in table:
                return table[key]["record"]["editorId"], None
        if key in self.placed_actors or (key in self.graph.descriptors and
                                         self.graph.index[key]["type"].startswith(("VoiceType", "SoundDescriptor", "DialogTopic"))):
            return (key if not self.graph.index[key]["type"].startswith(("SoundDescriptor", "DialogTopic")) else self.graph.index[key]["editorId"]), None
        kind = self.graph.index[key]["type"].replace("BinaryOverlay", "")
        unsupported.append(Unsupported("record", where, key, "an owned %s (%s) that the packets index and do not describe"
                                       % (kind, self.graph.index[key]["editorId"])))
        return Unresolved.of(key, "owned %s %s" % (kind, self.graph.index[key]["editorId"]), "indexed by hash only; its content is not in the metadata")

    def describe(self, keys=None):
        """(description, vanilla list, unsupported, deferred) for the attachments
        asked for by (quest FormKey, script); all of them by default."""
        keys = sorted(self.graph.attachments) if keys is None else list(keys)
        for k in keys:
            if not isinstance(k, tuple) or len(k) != 2 or not all(isinstance(x, str) for x in k):
                raise FixtureError("%r: an attachment is asked for by (quest FormKey, whole script name), never by a script's name alone" % (k,))
        chosen = [self.graph.attachment(*k) for k in keys]          # exact identity, or GraphError
        unsupported, deferred, quests_out = [], [], []
        names = {}

        def name_once(editor_id, key):
            if names.setdefault(editor_id.lower(), key) != key:
                raise FixtureError("%s names both %s and %s; the engine keeps one record per name" % (editor_id, names[editor_id.lower()], key))
            return editor_id

        for key, row in self.quests.items():
            rec, vmad = row["record"], row.get("vmadFragmentAndAliasMetadata") or {}
            blocked = []                                # why nothing may start, stage or send events to this quest here

            def block(kind, what, why, rec=rec, blocked=blocked):
                unsupported.append(Unsupported(kind, rec["editorId"], what, why))
                blocked.append("%s (%s)" % (why, what))

            # What the record would have the game do that the engine has no part for. None is read as absent:
            # each is named, and the quest is then one that cannot be started or staged here.
            if vmad.get("Fragments"):
                block("stage-fragment", "%d stored fragments" % len(vmad["Fragments"]),
                      "its stages have script fragments, which run when a stage is set and which the engine does not run")
            fragment_script = vmad.get("Script") or {}
            if fragment_script.get("Name") or fragment_script.get("Properties"):
                block("stage-fragment", "fragment script %r" % fragment_script.get("Name"), "its record names a fragment script, which the engine does not run")
            if rec.get("UnusedConditions"):
                block("quest-condition", "%d conditions" % len(rec["UnusedConditions"]), "its record has conditions of its own, which the engine does not read")
            for s in rec.get("Stages") or []:
                if str(s.get("Flags")) not in ("0", "None"):
                    block("stage-flag", "stage %s: %s" % (s.get("Index"), s.get("Flags")), "a stage has a flag the engine's stages do not have")
                if any(e.get("Conditions") for e in s.get("LogEntries") or []):
                    block("stage-condition", "stage %s" % s.get("Index"), "a stage item has conditions, which decide whether it runs and which the engine does not read")
            for o in rec.get("Objectives") or []:
                if str(o.get("Flags")) not in ("0", "None"):
                    block("objective-flag", "objective %s: %s" % (o.get("Index"), o.get("Flags")), "an objective has a flag the engine's objectives do not have")
                if any(t.get("Conditions") for t in o.get("Targets") or []):
                    block("objective-condition", "objective %s" % o.get("Index"), "an objective's target has conditions, which the engine does not read")
            stages = []
            for s in rec.get("Stages") or []:
                flags = [f for e in s.get("LogEntries") or [] for f in str(e.get("Flags")).split(", ")]
                if set(flags) - set(STAGE_ITEM_FLAGS):
                    raise FixtureError("%s stage %s: the stage-item flags %s are not ones the engine's stages have" % (rec["editorId"], s.get("Index"), sorted(set(flags))))
                stages.append({"Index": s["Index"], "Items": len(s.get("LogEntries") or []), "CompleteQuest": "CompleteQuest" in flags})
            alias_scripts = {}
            for i, entry in enumerate(vmad.get("Aliases") or []):
                number, where = entry["Property"]["Alias"], "%s alias %s" % (rec["editorId"], entry["Property"]["Alias"])
                if (key, number) not in self.aliases:
                    unsupported.append(Unsupported("alias-script", where, ", ".join(s["Name"] for s in entry["Scripts"]),
                                                   "the quest's record puts a script on this alias, and the alias itself is not defined in the packet"))
                    blocked.append("%s on alias %s is not there to hear its events: the alias is not defined in the packet"
                                   % (", ".join(s["Name"] for s in entry["Scripts"]), number))
                    continue
                for s in entry["Scripts"]:
                    props, missing = [], None
                    for p in s.get("Properties") or []:
                        kind = {"ScriptIntProperty": "int", "ScriptFloatProperty": "float", "ScriptBoolProperty": "bool", "ScriptStringProperty": "string",
                                "ScriptIntListProperty": "int[]", "ScriptStringListProperty": "string[]"}.get(p.get("type"))
                        if kind is not None:
                            props.append({"Name": p["Name"], "Kind": kind, "Value": p["Data"]})
                        elif p.get("type") == "ScriptObjectProperty":
                            link = _key(p.get("Object"), where)
                            table = [x for x in (self.quests, self.messages, self.globals) if link in x]
                            if p.get("Alias") != -1 or not table:
                                missing = "%s is bound to %s, which the packets do not describe" % (p["Name"], link)
                                break
                            props.append({"Name": p["Name"], "Kind": "object", "Target": table[0][link]["record"]["editorId"], "Alias": None})
                        else:
                            raise FixtureError("%s: %s.%s is a %s, which is not read here" % (where, s["Name"], p.get("Name"), p.get("type")))
                    if missing:
                        unsupported.append(Unsupported("alias-script", where, s["Name"], missing + "; the script is not put on the alias"))
                        blocked.append("%s on alias %s is not there to hear its events: %s" % (s["Name"], number, missing))
                    else:
                        alias_scripts.setdefault(number, []).append({"Name": s["Name"], "Props": props})
            aliases = []
            for (quest, number), a in sorted(self.aliases.items()):
                if quest != key:
                    continue
                fill, why = self._alias_fill(quest, a)
                if why:
                    unsupported.append(Unsupported("alias-fill", "%s alias %d (%s)" % (rec["editorId"], number, a["name"]), a["storedFillRule"], why))
                aliases.append({"Id": number, "Name": a["name"], "Kind": a["kind"], "Flags": [f for f in a["flags"].split(", ") if f and f != "0"],
                                "Fill": fill, "Scripts": alias_scripts.get(number, []), "Unresolved": why})
            binds = []
            for a in chosen:
                if a.quest != key:
                    continue
                props = []
                for p in a.properties:
                    where = "%s on %s.%s" % (a.script, a.quest, p["name"])
                    if p["type"] not in ("object", "object[]"):
                        props.append({"Name": p["name"], "Kind": p["type"], "Value": p["value"]})
                        continue
                    elements = [p] if p["type"] == "object" else p["value"]
                    found = [self._resolve(e, where, unsupported) for e in elements]
                    if any(isinstance(f, Unresolved) or f is None for f in found):
                        deferred.append((rec["editorId"], a.script, p["name"], p["type"], found))
                    elif p["type"] == "object":
                        props.append({"Name": p["name"], "Kind": "object", "Target": found[0][0], "Alias": found[0][1]})
                    else:
                        props.append({"Name": p["name"], "Kind": "object[]", "Value": [{"Target": t, "Alias": n} for t, n in found]})
                binds.append({"Name": a.script, "Props": props})
            vmad_hash = (row.get("provenance") or {}).get("VMADSHA256")
            if vmad_hash and not binds:
                # The record carries script data. Which quest-level scripts it attaches, and their bindings, are
                # in the packets only for the attachments asked for: for this quest they are not, name included.
                what = "quest-level script data, VMAD %s" % str(vmad_hash)[:16]
                unsupported.append(Unsupported("quest-script", rec["editorId"], what,
                                               "its record carries script data and no quest-level script of it is attached here: the name and bindings "
                                               "of its own script are not among the attachments asked for; the quest is made without it"))
                blocked.append("its own quest-level script is missing: the record carries script data (VMAD %s) whose script name and bindings "
                               "are not among the attachments asked for, so what it does on start, on a stage or on an event is unknown" % str(vmad_hash)[:16])
            quests_out.append({"EditorId": name_once(rec["editorId"], key), "FormKey": key, "Flags": [f for f in str(row.get("storedQuestFlags")).split(", ") if f],
                               "Stages": stages, "Objectives": [{"Index": o["Index"], "Text": o.get("DisplayText")} for o in rec.get("Objectives") or []],
                               "Aliases": aliases, "Scripts": binds, "Blocked": blocked})
        messages = []
        for key, row in self.messages.items():
            rec = row["record"]
            for b in rec.get("MenuButtons") or []:
                if b.get("Conditions"):
                    raise FixtureError("%s: a button with conditions in the stored form is not read here" % rec["editorId"])
            messages.append({"EditorId": name_once(rec["editorId"], key), "Box": "MessageBox" in str(rec.get("Flags")).split(", "),
                             "Buttons": [{"Text": b["Text"], "Conditions": []} for b in rec.get("MenuButtons") or []]})
        records = [{"EditorId": name_once(row["record"]["editorId"], key), "Type": "Global"} for key, row in self.globals.items()]
        records += [{"EditorId": name_once(row["record"]["editorId"], key), "Type": "Npc"} for key, row in self.npc_bases.items()]
        sounds, vanilla = [], []
        for key, d in self.graph.descriptors.items():
            rec, kind = d["record"], self.graph.index[key]["type"]
            if kind.startswith("SoundDescriptor"):
                sounds.append({"EditorId": name_once(rec["editorId"], key), "Files": list(rec.get("SoundFiles") or [])})
            elif kind.startswith("DialogTopic"):
                records.append({"EditorId": name_once(rec["editorId"], key), "Type": "Topic"})
            elif kind.startswith("VoiceType"):
                # The engine makes a VoiceType only from its by-FormKey list; an owned one is given to it there.
                vanilla.append({"Kind": "VoiceType", "FormKey": key, "EditorId": name_once(rec["editorId"], key)})
        cells = {}
        for key, row in self.placed_actors.items():
            rec = row["record"]
            groups = [g for g in bg._field(row, "provenance", dict, key).get("parentGroups") or [] if g.get("kind") in (6, 8, 9) and g.get("formKey")]
            if not groups:
                raise FixtureError("%s: the record's parent groups do not say which cell it is placed in" % key)
            cell = cells.setdefault(groups[-1]["formKey"], {"EditorId": None, "FormKey": groups[-1]["formKey"], "World": None, "Placed": []})
            cell["Placed"].append({"FormKey": key, "EditorId": name_once(rec["editorId"], key), "Kind": "PlacedNpc",
                                   "Base": self.npc_bases[rec["Base"]["formKey"]]["record"]["editorId"],
                                   "Position": rec["Position"], "Rotation": rec["Rotation"], "InitiallyDisabled": row["startsInitiallyDisabled"],
                                   "StartsDead": row["startsDead"], "LockLevel": None, "Primitive": None})
        for key, row in self.npc_bases.items():
            unsupported.append(Unsupported("template", row["record"]["editorId"], "packages, voice and traits",
                                           "taken from templates of the game's (flags %s); not in the metadata" % row["record"].get("UseTemplateActors")))
        description = {"Records": records, "Messages": messages, "Sounds": sounds, "Quests": quests_out, "Cells": list(cells.values()), "Npcs": []}
        return description, vanilla, unsupported, deferred

    def session(self, keys=None, unresolved="refuse"):
        """A session of the existing engine over the description. With
        unresolved="refuse" (the default) it is refused while any property or
        alias of the chosen attachments' quests cannot be made; with
        "explicit" those are bound as Unresolved / UnresolvedAlias, which stop
        the session where a script first touches them."""
        if unresolved not in ("refuse", "explicit"):
            raise FixtureError("unresolved is 'refuse' or 'explicit'")
        description, vanilla, unsupported, deferred = self.describe(keys)
        if unresolved == "refuse" and unsupported:
            by = {}
            for u in unsupported:
                by[u.kind] = by.get(u.kind, 0) + 1
            raise FixtureError("the metadata does not hold everything these attachments are bound to: %s. Nothing is made up for them; "
                               "ask for unresolved='explicit' to have each stop the session where it is first used"
                               % ", ".join("%d %s" % (n, k) for k, n in sorted(by.items())))
        folder = Path(tempfile.mkdtemp(prefix="tlm-opening-fixture-"))
        (folder / "fixture.json").write_text(json.dumps(description))
        (folder / "fixture.vanilla.json").write_text(json.dumps(vanilla))
        s = sim.Session(bg.SCRIPTS, folder / "fixture.json", folder / "fixture.vanilla.json", NATIVES)
        s.fixture_unsupported = unsupported
        for row in self.globals.values():
            s.forms[row["record"]["editorId"]].value = float(row["record"]["Data"])       # the stored starting value
        for q in description["Quests"]:
            for a in q["Aliases"]:
                if a["Unresolved"]:
                    alias = s.quests[q["EditorId"]].aliases[a["Id"]]
                    alias.__class__ = UnresolvedAlias
                    alias.__dict__["why"] = a["Unresolved"]
        for quest, script, name, kind, found in deferred:
            inst = [i for i in s.quests[quest].scripts if i.script.name.lower() == script.lower()]
            if len(inst) != 1:
                raise FixtureError("%s has %d instances of %s" % (quest, len(inst), script))
            made = [f if isinstance(f, Unresolved) else (s.quests[f[0]].aliases[f[1]] if f[1] is not None else s._target(f[0])) for f in found]
            inst[0].props[name.lower()] = made[0] if kind == "object" else made
        # A quest whose own scripts, alias scripts, fragments or conditions are missing or unreadable is
        # not started, stopped, staged, given objectives or sent events: the refusal comes before the
        # engine changes anything, and names what is missing. Reading it (is it running, is a stage done,
        # which alias) is answered from what is stored and what has happened, which is nothing.
        s.fixture_blocked = {q["EditorId"]: list(q["Blocked"]) for q in description["Quests"] if q["Blocked"]}

        def refuse_if_blocked(quest, doing):
            if isinstance(quest, sim.Quest) and quest.editor_id in s.fixture_blocked:
                raise sim.SimError("%s on %s is refused, and nothing of the quest is changed: %s. Not run without them"
                                   % (doing, quest.editor_id, "; ".join(s.fixture_blocked[quest.editor_id])))

        def guard(name):
            inner = getattr(s, name)

            def guarded(quest, *args, **more):
                refuse_if_blocked(quest, name)
                return inner(quest, *args, **more)
            return guarded
        for name in ["start_quest", "stop_quest"] + sorted(n for n in dir(sim.Session) if n.startswith("n_quest_") and n not in QUEST_READS):
            setattr(s, name, guard(name))
        send = s.send_event

        def guarded_send(inst, event, args, *rest, **more):
            owner = inst.obj.quest if isinstance(inst.obj, sim.Alias) else inst.obj
            refuse_if_blocked(owner, "the event %s for %s" % (event, inst.script.name))
            return send(inst, event, args, *rest, **more)
        s.send_event = guarded_send
        # Two refusals the engine does not make by itself. Neither answers anything.
        cast, business = s.cast, s._has_business

        def guarded_cast(value, type_name, frame, line):
            actual = sim.unwrap(value)
            if isinstance(actual, Unresolved):
                raise sim.SimError("%s line %d: cast of %r to %s; what it is cannot be said" % (frame["inst"].script.name, line, value, type_name))
            if isinstance(actual, UnresolvedAlias) and actual.quest is s.quests.get("TLM_WS_Entry"):
                raise sim.SimError("105 entry alias cast refused: its stock-player selector is unresolved, not a player/reference value")
            return cast(value, type_name, frame, line)

        def guarded_business(actor):
            if actor.base is not None and actor.base.editor_id in {r["record"]["editorId"] for r in self.npc_bases.values()}:
                raise sim.SimError("whether %r has packages of its own comes from a template of the game's: not in the metadata. Not answered" % actor)
            return business(actor)
        s.cast, s._has_business = guarded_cast, guarded_business
        return s


def load(entry_supplement=False) -> Fixture:
    return Fixture(bg.load(), load_runtime(), entry105.load() if entry_supplement else None)


def attempt_prologue(fixture: Fixture) -> dict:
    """One attempt at the prologue on the current source, as far as the engine
    goes and no further. Nothing is forced: no global, stage, answer, alias or
    actor is set by the attempt. It enters the game, notes which quests the
    stored flags started (none), and then calls the prologue script's own
    entry function, QueuePrologue, as the console's cqf would. What starts the
    prologue in the product is not in the metadata, and that call is the
    attempt's own act, not the product's."""
    s = fixture.session(unresolved="explicit")
    s.enter_game()
    out = {"started by stored flags": sorted(q.editor_id for q in s.quests.values() if q.running), "call": "TLM_OpeningPrologue.QueuePrologue()"}
    try:
        out["returned"] = s.invoke("TLM_OpeningPrologue", "QueuePrologue", [], until=60.0)
        out["stopped at"] = None
    except sim.SimError as stop:
        out["stopped at"] = str(stop)
    out["running after"] = sorted(q.editor_id for q in s.quests.values() if q.running)
    out["boxes answered"], out["messages shown"] = list(s.boxes_answered), list(s.messages_shown)
    out["trace"] = [line for line in s.papyrus_log if "TLM_PROLOGUE" in line or line.startswith("error")][:12]
    return out


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--with-entry105", action="store_true", help="Admit only pinned historical070 entry91C subset; execution stays blocked")
    args = parser.parse_args()
    try:
        f = load(entry_supplement=args.with_entry105)
    except bg.GraphError as refused:
        sys.exit("REFUSED: %s" % refused)
    d, v, unsupported, deferred = f.describe()
    print("quests %d, messages %d, globals %d, sounds %d, voice types %d, placed actors %d, alias definitions %d"
          % (len(d["Quests"]), len(d["Messages"]), sum(r["Type"] == "Global" for r in d["Records"]), len(d["Sounds"]), len(v),
             sum(len(c["Placed"]) for c in d["Cells"]), sum(len(q["Aliases"]) for q in d["Quests"])))
    for q in d["Quests"]:
        print("  %-22s %s stages %2d objectives %d aliases %2d (engine-forced %2d, stored empty %2d, unresolved %2d) scripts %s flags %s"
              % (q["EditorId"], q["FormKey"], len(q["Stages"]), len(q["Objectives"]), len(q["Aliases"]),
                 sum(bool(a["Fill"]) for a in q["Aliases"]), sum(not a["Fill"] and not a["Unresolved"] for a in q["Aliases"]),
                 sum(bool(a["Unresolved"]) for a in q["Aliases"]), [b["Name"] for b in q["Scripts"]], q["Flags"]))
    by = {}
    for u in unsupported:
        by[u.kind] = by.get(u.kind, 0) + 1
    print("unsupported, by kind: %s; properties bound after construction because of them: %d" % (by, len(deferred)))
    print("prologue attempt:")
    for k, val in attempt_prologue(f).items():
        print("  %s: %s" % (k, val))
