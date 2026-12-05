"""The exported bindings of the private opening, read as a graph and checked.

Reads docs/development/private-opening-050/ (bindings.json, provenance.json,
recording-metadata.json, sdk-interfaces.json) and the scripts' own property
declarations, and says where they agree, where they do not, and what cannot be
known from them. It reads; it writes nothing, runs no script and is no part of
the stand-in engine (tools/papyrus_sim/sim.py is not used or changed).

What it will not do, because the export does not hold it:

  * make an actor, a live voice, the contents of an alias, a playback, or any
    piece of a game world;
  * say what type a record of the game's own masters is (those are
    identifiers only), what an actor inherits from a template, which
    reference fills an alias when the game runs, or what state an actor is in.

Each of those is reported as an UNKNOWN, by name, and never filled in.

A script's bindings belong to one quest. Attachments are kept and looked up by
(quest FormKey, script name) and never by script name alone: two quests carry
TLM:Act1Walk here, with 106 and 128 properties, and they are different things.

NOT A GAME TEST and not a compile. A clean result says the exported metadata is
whole, consistent with itself and consistent with the scripts' declarations.
"""
import hashlib
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXPORT = ROOT / "docs" / "development" / "private-opening-050"
SOURCE_HANDOFF = ROOT / "docs" / "development" / "private-opening-source-046.json"
SCRIPTS = ROOT / "scripts" / "Source" / "User" / "TLM"

FORM_KEY = re.compile(r"^[0-9A-F]{6}:[A-Za-z0-9_]+\.(esp|esm|esl)$")
SHA = re.compile(r"^[0-9A-F]{64}$")
ALIAS_TYPES = {"alias", "referencealias", "locationalias", "refcollectionalias"}
SCALARS = {"float", "int", "bool", "string"}
# Which exported record kinds a declared Papyrus type may be bound to. "form"
# takes any record. A declared type not listed here is reported, not guessed.
RECORD_KINDS = {
    "quest": {"QuestBinaryOverlay"},
    "message": {"MessageBinaryOverlay"},
    "sound": {"SoundDescriptorBinaryOverlay"},
    "voicetype": {"VoiceTypeBinaryOverlay"},
    "topic": {"DialogTopicBinaryOverlay"},
    "cell": {"CellBinaryOverlay"},
    "globalvariable": {"GlobalShortBinaryOverlay", "GlobalFloatBinaryOverlay", "GlobalIntBinaryOverlay", "GlobalBoolBinaryOverlay"},
    "objectreference": {"PlacedNpcBinaryOverlay", "PlacedObjectBinaryOverlay"},
    "actor": {"PlacedNpcBinaryOverlay"},
    "book": {"BookBinaryOverlay"},
    "miscobject": {"MiscItemBinaryOverlay"},
    "actorbase": {"NpcBinaryOverlay"},
}
DEFAULTS = {"float": 0.0, "int": 0, "bool": False, "string": ""}


class GraphError(Exception):
    """The export cannot be read as a graph at all: a file is missing or is
    not the file the provenance names, or an attachment has no identity."""


class Finding:
    """One thing the validator has to say. kind is 'error' (the data disagree),
    'unknown' (the export does not say) or 'note' (true and worth reading)."""

    def __init__(self, kind, code, where, text):
        self.kind, self.code, self.where, self.text = kind, code, where, text

    def __repr__(self):
        return "%s %s [%s] %s" % (self.kind.upper(), self.code, self.where, self.text)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest().upper()


def pinned_form(path: Path, pinned: str):
    """How a file is the file a hash pins: 'as pinned' if its bytes are; 'LF
    copy of the pinned CRLF file' if it has no carriage return at all and its
    bytes with every line end made CRLF are. Nothing else is the pinned file:
    None. (The export was hashed with CRLF line ends and git stores it with LF;
    the source handoff 046 records the same conversion for its scripts.)"""
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest().upper() == pinned:
        return "as pinned"
    if b"\r" not in raw and hashlib.sha256(raw.replace(b"\n", b"\r\n")).hexdigest().upper() == pinned:
        return "LF copy of the pinned CRLF file"
    return None


# ------------------------------------------------------------- the scripts

def declared_properties(script: str, scripts: Path = SCRIPTS) -> dict:
    """{name: (type in lower case, is array)} as the script's source declares."""
    path = Path(scripts) / (script.split(":")[-1] + ".psc")
    if not path.exists():
        raise GraphError("no source for %s at %s" % (script, path.name))
    found = {}
    for line in path.read_text().splitlines():
        m = re.match(r"^\s*([A-Za-z_][\w:]*)(\[\])?\s+Property\s+(\w+)\b", line.split(";")[0])
        if m:
            if m.group(3) in found:
                raise GraphError("%s declares %s twice" % (path.name, m.group(3)))
            found[m.group(3)] = (m.group(1).lower(), bool(m.group(2)))
    return found


def native_base(type_name: str, scripts: Path = SCRIPTS):
    """The engine type a declared type ends in: itself, or what a script of
    this project extends. None if a script's source is not there to read."""
    seen = set()
    while ":" in type_name:
        if type_name in seen:
            return None
        seen.add(type_name)
        path = Path(scripts) / (type_name.split(":")[-1] + ".psc")
        if not path.exists():
            return None
        m = re.search(r"^\s*Scriptname\s+\S+\s+extends\s+([\w:]+)", path.read_text(), re.I | re.M)
        if not m:
            return None
        type_name = m.group(1).lower()
    return type_name


def recording_budgets(script: str, scripts: Path = SCRIPTS) -> dict:
    """{sound property: [seconds, ...]} where the script itself gives a
    recording a number of seconds in a Show…Recording call. A budget is how
    long the script allows, not how long the clip is."""
    text = (Path(scripts) / (script.split(":")[-1] + ".psc")).read_text()
    budgets = {}
    for line in text.splitlines():
        code = line.split(";")[0]
        m = re.search(r"Show(?:Opening|Gantt)Recording\((.*)\)", code)
        if not m or "Function " in code:
            continue
        args = [a.strip() for a in m.group(1).split(",")]
        for i, a in enumerate(args[:-1]):
            if a.startswith("Recorded") and re.fullmatch(r"\d+(\.\d+)?", args[i + 1]):
                if float(args[i + 1]) not in budgets.setdefault(a, []):
                    budgets[a].append(float(args[i + 1]))
    return budgets


# --------------------------------------------------------------- the graph

class Attachment:
    def __init__(self, raw):
        self.raw = raw
        self.quest = raw["quest"]["formKey"]
        self.quest_editor_id = raw["quest"].get("ownedEditorId")
        self.script = raw["script"]
        self.winning_plugin = raw.get("winningPlugin")
        self.properties = raw["properties"]

    @property
    def key(self):
        return (self.quest, self.script)

    def by_name(self) -> dict:
        return {p["name"]: p for p in self.properties}


class Graph:
    """The export as read. Nothing here is made up: every value is the
    export's, and what the export does not hold is not here."""

    def __init__(self, bindings, provenance, recordings, sdk, handoff=None, file_forms=None):
        self.bindings, self.provenance, self.recordings, self.sdk, self.handoff = bindings, provenance, recordings, sdk, handoff
        self.file_forms = dict(file_forms or {})       # {file name: how it is the pinned file}
        self.load_order = list(bindings.get("loadOrder", []))
        self.index = {}
        self.index_duplicates = []
        for row in bindings.get("ownedWinningIndex", []):
            if row["formKey"] in self.index:
                self.index_duplicates.append(row["formKey"])
            self.index[row["formKey"]] = row
        self.descriptors = {}
        self.descriptor_duplicates = []
        for d in bindings.get("descriptors", []):
            key = d["record"]["formKey"]
            if key in self.descriptors:
                self.descriptor_duplicates.append(key)
            self.descriptors[key] = d
        self.attachments = {}
        self.attachment_duplicates = []
        for raw in bindings.get("attachments", []):
            try:
                a = Attachment(raw)
            except (KeyError, TypeError) as missing:
                raise GraphError("an attachment has no quest FormKey, script or properties: %r" % (missing,))
            if not isinstance(a.quest, str) or not a.script:
                raise GraphError("an attachment has no quest FormKey or no script name")
            if a.key in self.attachments:
                self.attachment_duplicates.append(a.key)
            self.attachments[a.key] = a

    def attachment(self, quest_form_key: str, script: str) -> Attachment:
        """By quest and script, exactly. There is no lookup by script alone."""
        if (quest_form_key, script) not in self.attachments:
            raise GraphError("no attachment of %s on %s; the export has %s"
                             % (script, quest_form_key, sorted(self.attachments)))
        return self.attachments[(quest_form_key, script)]

    def quests_carrying(self, script: str) -> list:
        """Every quest that carries the script: a list, so that nobody takes one for the other."""
        return sorted(q for q, s in self.attachments if s == script)

    def recording_for(self, sound_form_key: str):
        """(descriptor record, recording row) for a sound record, through its
        one file path; None where the export holds no descriptor or no row."""
        d = self.descriptors.get(sound_form_key)
        if not d:
            return None, None
        files = d["record"].get("SoundFiles") or []
        if len(files) != 1:
            return d["record"], None
        want = re.sub(r"^data/", "", files[0].replace("\\", "/"), flags=re.I).lower()
        rows = [r for r in self.recordings.get("recordings", []) if r["path"].lower() == want]
        return d["record"], (rows[0] if len(rows) == 1 else None)


def load(directory: Path = EXPORT, handoff: Path = SOURCE_HANDOFF) -> Graph:
    """Reads the four files. The three data files must be, byte for byte, the
    files the provenance names; a graph is not built from anything else."""
    directory = Path(directory)
    names = ("provenance.json", "bindings.json", "recording-metadata.json", "sdk-interfaces.json")
    for name in names:
        if not (directory / name).is_file():
            raise GraphError("%s is missing from %s" % (name, directory.name))
    try:
        provenance = json.loads((directory / "provenance.json").read_text())
    except ValueError as bad:
        raise GraphError("provenance.json cannot be read: %s" % bad)
    files = provenance.get("files")
    if not isinstance(files, dict) or sorted(files) != sorted(names[1:]):
        raise GraphError("provenance.json does not name exactly the three data files")
    read, forms = {}, {}
    for name in names[1:]:
        forms[name] = pinned_form(directory / name, files[name])
        if forms[name] is None:
            raise GraphError("%s is not the file the provenance names: %s, not %s, also with CRLF line ends restored"
                             % (name, sha256_file(directory / name)[:16], str(files[name])[:16]))
        try:
            read[name] = json.loads((directory / name).read_text())
        except ValueError as bad:
            raise GraphError("%s cannot be read: %s" % (name, bad))
    known = json.loads(Path(handoff).read_text()) if handoff and Path(handoff).is_file() else None
    return Graph(read["bindings.json"], provenance, read["recording-metadata.json"], read["sdk-interfaces.json"], known, forms)


# ----------------------------------------------------------- the checking

def _target(graph, finds, where, target, alias):
    """Checks one link. Returns ('none'|'stock'|'owned'|'bad', record kind or None)."""
    def error(code, text):
        finds.append(Finding("error", code, where, text))

    if not isinstance(target, dict) or "formKey" not in target:
        error("link-shape", "the link is not a target with a FormKey")
        return "bad", None
    if isinstance(alias, bool) or not isinstance(alias, int) or alias < -1:
        error("alias-number", "the alias number is %r; it is -1 for none or a number from 0" % (alias,))
        return "bad", None
    key = target["formKey"]
    if key == "Null":
        if alias != -1:
            error("alias-without-quest", "alias %d of no quest" % alias)
        return "none", None
    if not isinstance(key, str) or not FORM_KEY.match(key):
        error("form-key", "%r is not a normalised FormKey (six capital hex digits, a colon, the plugin)" % (key,))
        return "bad", None
    plugin = key.split(":", 1)[1]
    if target.get("stockIdentifierOnly"):
        if plugin in graph.load_order:
            error("stock-flag", "%s is marked as a record of the game's but %s is one of the owned plugins" % (key, plugin))
            return "bad", None
        if target.get("ownedEditorId") is not None:
            error("stock-flag", "%s is marked as a record of the game's and has an owned editor ID" % key)
            return "bad", None
        finds.append(Finding("unknown", "stock-type", where, "%s is a record of %s: an identifier only, its type is not in the export" % (key, plugin)))
        return "stock", None
    if plugin not in graph.load_order:
        error("unresolved-link", "%s names %s, which is not one of the owned plugins %s" % (key, plugin, graph.load_order))
        return "bad", None
    row = graph.index.get(key)
    if row is None:
        error("unresolved-link", "%s is not in the owned index" % key)
        return "bad", None
    if row.get("editorId") != target.get("ownedEditorId"):
        error("link-name", "%s is %r in the owned index and %r in the link" % (key, row.get("editorId"), target.get("ownedEditorId")))
        return "bad", None
    return "owned", row["type"]


def _check_object(graph, finds, where, declared, target, alias, scripts):
    state, kind = _target(graph, finds, where, target, alias)
    if state in ("bad", "none"):
        return
    base = native_base(declared, scripts)
    if base is None:
        finds.append(Finding("unknown", "inheritance", where, "what %s extends is not readable here" % declared))
        return
    if base in ALIAS_TYPES:
        if alias < 0:
            finds.append(Finding("error", "alias-missing", where, "declared %s and bound to a record with no alias number" % declared))
        elif state == "owned" and kind != "QuestBinaryOverlay":
            finds.append(Finding("error", "alias-container", where, "alias %d of %s, which is a %s and not a quest" % (alias, target["formKey"], kind)))
        elif state == "owned":
            finds.append(Finding("unknown", "alias-fill", where, "alias %d of quest %s: that the quest has that alias, and what fills it when the game runs, are not in the export" % (alias, target["formKey"])))
        return
    if alias >= 0:
        finds.append(Finding("error", "alias-unexpected", where, "declared %s and bound to alias %d" % (declared, alias)))
        return
    if state == "stock" or base == "form":
        return
    if base not in RECORD_KINDS:
        finds.append(Finding("unknown", "declared-type", where, "no rule here says which records a %s may be" % declared))
    elif kind not in RECORD_KINDS[base]:
        finds.append(Finding("error", "record-kind", where, "declared %s and bound to %s, which is a %s" % (declared, target["formKey"], kind)))


def _check_scalar(finds, where, kind, value):
    ok = {"float": isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value),
          "int": isinstance(value, int) and not isinstance(value, bool),
          "bool": isinstance(value, bool), "string": isinstance(value, str)}.get(kind, False)
    if not ok:
        finds.append(Finding("error", "scalar-value", where, "a %s property holds %r" % (kind, value)))
    return ok


def check_attachment(graph: Graph, a: Attachment, scripts: Path = SCRIPTS) -> list:
    finds = []
    here = "%s on %s" % (a.script, a.quest)

    def error(code, text, where=here):
        finds.append(Finding("error", code, where, text))

    # Whose quest this is.
    prov = a.raw.get("provenance") or {}
    row = graph.index.get(a.quest)
    if not FORM_KEY.match(a.quest):
        error("form-key", "the quest's FormKey %r is not normalised" % a.quest)
    elif row is None:
        error("unresolved-link", "the quest is not in the owned index")
    else:
        if row["type"] != "QuestBinaryOverlay":
            error("quest-identity", "the record the script is attached to is a %s" % row["type"])
        if not (row.get("editorId") == a.quest_editor_id == prov.get("editorId")):
            error("quest-identity", "the quest is %r in the index, %r in the attachment and %r in its provenance"
                  % (row.get("editorId"), a.quest_editor_id, prov.get("editorId")))
        if row.get("rawRecordSHA256") != prov.get("rawRecordSHA256"):
            error("provenance", "the quest's raw-record hash in the index is not the attachment's")
        if not (row.get("winningPlugin") == a.winning_plugin == prov.get("winningPlugin")):
            error("quest-identity", "the winning plugin is %r in the index, %r in the attachment and %r in its provenance"
                  % (row.get("winningPlugin"), a.winning_plugin, prov.get("winningPlugin")))
    # The raw form ID, as the winning plugin writes it, must be this quest.
    masters = {p["file"]: p.get("masters", []) for p in graph.bindings.get("plugins", [])}
    raw_id = prov.get("rawFormIdHex")
    if a.winning_plugin not in masters or not isinstance(raw_id, str) or not re.fullmatch(r"[0-9A-F]{8}", raw_id):
        error("provenance", "no raw form ID, or no winning plugin of the three, to hold the quest against")
    elif FORM_KEY.match(a.quest):
        files = masters[a.winning_plugin] + [a.winning_plugin]
        slot = int(raw_id[:2], 16)
        owner = files[slot] if slot < len(files) else None
        if "%s:%s" % (raw_id[2:], owner) != a.quest:
            error("quest-identity", "the raw form ID %s in %s is %s:%s, not %s" % (raw_id, a.winning_plugin, raw_id[2:], owner, a.quest))
    for field in ("rawRecordSHA256", "decompressedPayloadSHA256", "VMADSHA256"):
        if not SHA.match(str(prov.get(field))):
            error("provenance", "%s is not a SHA-256" % field)

    # The properties as bound.
    if a.raw.get("propertyCount") != len(a.properties):
        error("property-count", "says %r properties and holds %d" % (a.raw.get("propertyCount"), len(a.properties)))
    names = [p.get("name") for p in a.properties]
    for name in sorted({n for n in names if names.count(n) > 1}, key=str):
        error("duplicate-property", "%s is bound %d times" % (name, names.count(name)))
    declared = declared_properties(a.script, scripts)
    for p in a.properties:
        name, kind = p.get("name"), p.get("type")
        where = "%s.%s" % (here, name)
        if name not in declared:
            finds.append(Finding("error", "undeclared-property", where, "bound, and the script's source declares no such property"))
            continue
        d_type, d_array = declared[name]
        if kind == "object":
            if d_array or d_type in SCALARS:
                finds.append(Finding("error", "property-type", where, "declared %s%s and bound as one object" % (d_type, "[]" if d_array else "")))
            else:
                _check_object(graph, finds, where, d_type, p.get("target"), p.get("alias"), scripts)
        elif kind == "object[]":
            if not d_array or d_type in SCALARS:
                finds.append(Finding("error", "property-type", where, "declared %s%s and bound as a list of objects" % (d_type, "[]" if d_array else "")))
            elif not isinstance(p.get("value"), list):
                finds.append(Finding("error", "property-type", where, "a list of objects with no list"))
            else:
                for i, e in enumerate(p["value"]):
                    _check_object(graph, finds, "%s[%d]" % (where, i), d_type, e.get("target") if isinstance(e, dict) else None,
                                  e.get("alias") if isinstance(e, dict) else None, scripts)
        elif kind in SCALARS or (isinstance(kind, str) and kind.endswith("[]") and kind[:-2] in SCALARS):
            is_list = kind.endswith("[]")
            base = kind[:-2] if is_list else kind
            if (d_type, d_array) != (base, is_list):
                finds.append(Finding("error", "property-type", where, "declared %s%s and bound as %s" % (d_type, "[]" if d_array else "", kind)))
            elif is_list:
                if not isinstance(p.get("value"), list):
                    finds.append(Finding("error", "scalar-value", where, "a %s with no list" % kind))
                else:
                    for i, v in enumerate(p["value"]):
                        _check_scalar(finds, "%s[%d]" % (where, i), base, v)
            else:
                _check_scalar(finds, where, base, p.get("value"))
        else:
            finds.append(Finding("error", "property-type", where, "the export gives it the type %r, which is not read here" % (kind,)))
    return finds


def completeness(graph: Graph, a: Attachment, scripts: Path = SCRIPTS) -> dict:
    """The attachment against the script's source as it is now: what is bound,
    and what the source declares that this quest does not bind, with what such
    a property is when the game runs (None, or 0 for a number)."""
    declared = declared_properties(a.script, scripts)
    bound = a.by_name()
    unbound = {}
    for name, (d_type, d_array) in declared.items():
        if name not in bound:
            unbound[name] = "an empty array" if d_array else (repr(DEFAULTS[d_type]) if d_type in DEFAULTS else "None")
    return {"declared": len(declared), "bound": len([n for n in bound if n in declared]),
            "unbound": unbound, "complete": not unbound}


def check_export(graph: Graph) -> list:
    """The export against itself: provenance, index, descriptors, recordings, interfaces."""
    finds = []

    def error(code, where, text):
        finds.append(Finding("error", code, where, text))

    b, p = graph.bindings, graph.provenance
    for name, form in sorted(graph.file_forms.items()):
        if form != "as pinned":
            finds.append(Finding("note", "line-ends", name, "this copy is an %s: its own bytes do not have the pinned hash" % form))
    for key in graph.attachment_duplicates:
        error("duplicate-attachment", "%s on %s" % (key[1], key[0]), "the same script is attached twice to the same quest")
    for key in graph.index_duplicates:
        error("duplicate-index", key, "twice in the owned index")
    for key in graph.descriptor_duplicates:
        error("duplicate-descriptor", key, "described twice")
    if b.get("plugins") != p.get("sourcePlugins"):
        error("provenance", "plugins", "the three plugins in the bindings are not the three the provenance pins")
    plugins = b.get("plugins") or []
    if [x.get("file") for x in plugins] != graph.load_order or len(graph.load_order) != 3:
        error("provenance", "loadOrder", "the load order %r is not the three pinned plugins in order" % (graph.load_order,))
    for i, x in enumerate(plugins):
        if not SHA.match(str(x.get("sha256"))):
            error("provenance", x.get("file"), "its hash is not a SHA-256")
        mine = [m for m in x.get("masters", []) if m in graph.load_order]
        if mine != graph.load_order[:len(mine)] or len(mine) > i:
            error("provenance", x.get("file"), "its owned masters %r do not come before it in the load order" % (mine,))
    counts = [len(a["properties"]) for a in b.get("attachments", [])]
    if counts != p.get("attachmentCounts"):
        error("provenance", "attachmentCounts", "the attachments hold %r properties and the provenance says %r" % (counts, p.get("attachmentCounts")))
    if len(b.get("descriptors", [])) != p.get("descriptorCount"):
        error("provenance", "descriptorCount", "%d descriptors and the provenance says %r" % (len(b.get("descriptors", [])), p.get("descriptorCount")))
    subset, exported = p.get("subset") or {}, b.get("exportProvenance") or {}
    if not (p.get("originalExportSHA256") == subset.get("sourceSHA256") == exported.get("fullLocalExportSHA256")):
        error("provenance", "originalExport", "the hash of the full export is given three ways and they are not one")
    if subset.get("publishedSubsetSHA256") != (p.get("files") or {}).get("bindings.json"):
        error("provenance", "subset", "the subset's hash is not the hash of bindings.json")
    if not (subset.get("referencedIndex") == exported.get("includedOwnedIndexCount") == len(b.get("ownedWinningIndex", []))):
        error("provenance", "ownedIndex", "the owned index holds %d rows and the provenance says otherwise" % len(b.get("ownedWinningIndex", [])))
    for key, row in graph.index.items():
        if not FORM_KEY.match(key) or key.split(":")[1] not in graph.load_order:
            error("form-key", key, "an owned-index row that is not a normalised FormKey of an owned plugin")
        if row.get("winningPlugin") not in graph.load_order or not SHA.match(str(row.get("rawRecordSHA256"))):
            error("provenance", key, "an owned-index row with no winning plugin of the three or no raw-record hash")
    for key, d in graph.descriptors.items():
        row, record = graph.index.get(key), d["record"]
        if row is None:
            error("unresolved-link", key, "described and not in the owned index")
        elif (row["editorId"], row["type"], row["winningPlugin"], row["rawRecordSHA256"]) != (
                record.get("editorId"), record.get("type"), d.get("winningPlugin"), (d.get("provenance") or {}).get("rawRecordSHA256")):
            error("descriptor", key, "its name, kind, winning plugin or raw-record hash is not the owned index's")
        if record.get("type") == "NpcBinaryOverlay":
            finds.append(Finding("unknown", "template-inheritance", key, "%s: the Voice and template fields are the record's; what an actor made from it has when the game runs is not in the export" % record.get("editorId")))
        if record.get("type") == "PlacedNpcBinaryOverlay":
            finds.append(Finding("unknown", "actor-state", key, "%s: a placed person; whether it is enabled, alive, loaded or speaking is the game's and is not in the export" % record.get("editorId")))
    # The recordings.
    rows = graph.recordings.get("recordings", [])
    paths = [r.get("path") for r in rows]
    for path in sorted({x for x in paths if paths.count(x) > 1}, key=str):
        error("recording", path, "listed %d times" % paths.count(path))
    known = (graph.handoff or {}).get("matchingPrivateProductFileHashes") or {}
    wavs = {k: v for k, v in known.items() if k.lower().endswith(".wav")}
    for r in rows:
        where = r.get("path")
        if not SHA.match(str(r.get("sha256"))):
            error("recording", where, "its hash is not a SHA-256")
        try:
            if abs(r["frames"] / r["sampleRate"] - r["durationSeconds"]) > 0.005:
                error("recording", where, "%d frames at %d a second is not %s seconds" % (r["frames"], r["sampleRate"], r["durationSeconds"]))
        except (KeyError, TypeError, ZeroDivisionError):
            error("recording", where, "no frames, rate or length to check")
        if graph.handoff is not None and wavs.get(where) != r.get("sha256"):
            error("recording", where, "its hash is not the one the source handoff lists for the product")
    if graph.handoff is not None and sorted(wavs) != sorted(x for x in paths if isinstance(x, str)):
        error("recording", "recordings", "the recordings listed are not the %d the source handoff lists" % len(wavs))
    # The interfaces.
    for d in graph.sdk.get("declarations", []):
        where = "%s.%s" % (d.get("declaringType"), d.get("method"))
        text = str(d.get("declaration"))
        if not re.search(r"\bFunction\s+%s\(.*\)\s+native\b" % re.escape(str(d.get("method"))), text):
            error("interface", where, "the declaration is not a native function of that name")
        if not SHA.match(str(d.get("sourceFileSHA256"))) or not isinstance(d.get("sourceLine"), int):
            error("interface", where, "no source line or source-file hash")
        finds.append(Finding("unknown", "native-behaviour", where, "a declaration gives the shape of the call; what the game does when it is called is not in the export"))
    return finds


def check_recorded_sounds(graph: Graph, a: Attachment, scripts: Path = SCRIPTS) -> list:
    """Every Sound property of the attachment, through its record and its one
    file to the recording's header: is it there, and does the clip fit the
    seconds the script allows it. Says nothing about what is heard."""
    finds = []
    declared = declared_properties(a.script, scripts)
    budgets = recording_budgets(a.script, scripts)
    for p in a.properties:
        name = p.get("name")
        if declared.get(name, ("", False))[0] != "sound" or p.get("type") != "object":
            continue
        where = "%s on %s.%s" % (a.script, a.quest, name)
        key = (p.get("target") or {}).get("formKey")
        record, row = graph.recording_for(key)
        if record is None:
            finds.append(Finding("unknown", "sound-descriptor", where, "%s is not among the described records: its file is not in the export" % key))
            continue
        if row is None:
            finds.append(Finding("error", "sound-file", where, "%s names %r, which is not one listed recording" % (key, record.get("SoundFiles"))))
            continue
        for seconds in budgets.get(name, []):
            if row["durationSeconds"] > seconds + 0.005:
                finds.append(Finding("error", "recording-budget", where, "the clip is %s seconds and the script allows it %s" % (row["durationSeconds"], seconds)))
            elif abs(row["durationSeconds"] - seconds) > 0.005:
                finds.append(Finding("note", "recording-budget", where, "the clip is %s seconds; the script allows it %s (a budget, not the clip's length)" % (row["durationSeconds"], seconds)))
    # A length the attachment itself carries must be the clip's.
    bound = a.by_name()
    pair = (bound.get("RecordedAdaInquiryHistory"), bound.get("RecordedAdaInquirySeconds"))
    if pair[0] and pair[1] and pair[0].get("type") == "object":
        where = "%s on %s.RecordedAdaInquirySeconds" % (a.script, a.quest)
        _, row = graph.recording_for((pair[0].get("target") or {}).get("formKey"))
        value = pair[1].get("value")
        if row is None:
            finds.append(Finding("unknown", "sound-descriptor", where, "no recording to hold the %r seconds against" % (value,)))
        elif isinstance(value, bool) or not isinstance(value, (int, float)) or abs(value - row["durationSeconds"]) > 0.005:
            finds.append(Finding("error", "recording-length", where, "bound as %r seconds and the clip is %s" % (value, row["durationSeconds"])))
        elif not 0.0 < value <= 35.0:
            finds.append(Finding("error", "recording-length", where, "%r seconds is outside what the script accepts (above 0, at most 35)" % (value,)))
    return finds


def validate(graph: Graph, scripts: Path = SCRIPTS) -> list:
    finds = check_export(graph)
    for key in sorted(graph.attachments):
        a = graph.attachments[key]
        finds += check_attachment(graph, a, scripts)
        finds += check_recorded_sounds(graph, a, scripts)
    return finds


def errors(finds) -> list:
    return [f for f in finds if f.kind == "error"]


# ------------------------------------------------------------- the report

def report(graph: Graph, scripts: Path = SCRIPTS) -> str:
    finds = validate(graph, scripts)
    out = ["Binding graph of the private opening export", ""]
    out.append("plugins, in load order: " + ", ".join(graph.load_order))
    out.append("owned index rows: %d; described records: %d; recordings: %d; interface declarations: %d"
               % (len(graph.index), len(graph.descriptors), len(graph.recordings.get("recordings", [])), len(graph.sdk.get("declarations", []))))
    out.append("")
    for key in sorted(graph.attachments):
        a = graph.attachments[key]
        c = completeness(graph, a, scripts)
        out.append("%s on %s (%s), winning plugin %s" % (a.script, a.quest, a.quest_editor_id, a.winning_plugin))
        out.append("  bound %d of the %d properties the source declares now: %s"
                   % (c["bound"], c["declared"], "COMPLETE" if c["complete"] else "INCOMPLETE for the current source, %d unbound" % len(c["unbound"])))
        for name in sorted(c["unbound"]):
            out.append("    unbound: %s (is %s when the game runs)" % (name, c["unbound"][name]))
    out.append("")
    by = {}
    for f in finds:
        by.setdefault((f.kind, f.code), []).append(f)
    out.append("errors: %d" % len(errors(finds)))
    for f in errors(finds):
        out.append("  " + repr(f))
    out.append("unknown, by kind (not filled in):")
    for (kind, code), group in sorted(by.items()):
        if kind == "unknown":
            out.append("  %-22s %d" % (code, len(group)))
    out.append("notes:")
    for f in finds:
        if f.kind == "note":
            out.append("  [%s] %s" % (f.where, f.text))
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    try:
        g = load()
    except GraphError as refused:
        sys.exit("REFUSED: %s" % refused)
    sys.stdout.write(report(g))
    sys.exit(1 if errors(validate(g)) else 0)
