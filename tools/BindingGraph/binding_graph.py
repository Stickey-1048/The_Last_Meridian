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


DATA_FILES = ("bindings.json", "recording-metadata.json", "sdk-interfaces.json")
PROVENANCE_SCHEMA = 2
REPRESENTATION_FIELDS = {"canonicalLFSHA256", "exportedCRLFSHA256", "conversion", "canonicalLFBytes", "exportedCRLFBytes"}
CANONICAL, EXPORTED = "canonical LF", "exported CRLF"


def _describe(value):
    return "missing" if value is _MISSING else "%s (%.40r)" % (type(value).__name__, value)


_MISSING = object()


def _need(value, kind, path):
    """value is of the kind (a bool is never a number), or the export is not readable: GraphError naming where."""
    if not isinstance(value, kind) or (isinstance(value, bool) and kind is not bool):
        names = "/".join(k.__name__ for k in kind) if isinstance(kind, tuple) else kind.__name__
        raise GraphError("%s is %s, where a %s is needed" % (path, _describe(value), names))
    return value


def _field(obj, name, kind, path):
    return _need(obj.get(name, _MISSING), kind, "%s.%s" % (path, name))


def file_pins(provenance) -> dict:
    """{file: {form: (SHA-256, bytes)}} from a schema-2 provenance: for each of
    the three data files the two approved forms, exactly as enumerated. The
    table must agree with `files` (the LF bytes git holds) and `rawExportFiles`
    (the CRLF bytes first exported). Anything else is refused; schema 1, which
    pinned only the CRLF bytes, is not read here."""
    _need(provenance, dict, "provenance.json")
    schema = provenance.get("schema", _MISSING)
    if type(schema) is not int or schema != PROVENANCE_SCHEMA:
        raise GraphError("provenance.json is schema %s; only schema %d is read (schema 1 pinned the CRLF export bytes alone and is not supported)"
                         % (_describe(schema), PROVENANCE_SCHEMA))
    tables = {}
    for name in ("files", "rawExportFiles", "fileRepresentations"):
        tables[name] = _field(provenance, name, dict, "provenance.json")
        if sorted(tables[name]) != sorted(DATA_FILES):
            raise GraphError("provenance.json.%s does not name exactly the three data files: %s" % (name, sorted(tables[name])))
    pins = {}
    for name in DATA_FILES:
        where = "provenance.json.fileRepresentations.%s" % name
        rep = _need(tables["fileRepresentations"][name], dict, where)
        if set(rep) != REPRESENTATION_FIELDS:
            raise GraphError("%s has the fields %s, not exactly %s" % (where, sorted(rep), sorted(REPRESENTATION_FIELDS)))
        _field(rep, "conversion", str, where)
        forms = {}
        for form, hash_field, size_field, table in ((CANONICAL, "canonicalLFSHA256", "canonicalLFBytes", "files"),
                                                    (EXPORTED, "exportedCRLFSHA256", "exportedCRLFBytes", "rawExportFiles")):
            digest, size = _field(rep, hash_field, str, where), _field(rep, size_field, int, where)
            if not SHA.match(digest) or size <= 0:
                raise GraphError("%s.%s/%s is not a SHA-256 and a byte count" % (where, hash_field, size_field))
            if tables[table][name] != digest:
                raise GraphError("%s.%s is not the hash provenance.json.%s gives for the file" % (where, hash_field, table))
            forms[form] = (digest, size)
        if forms[CANONICAL] == forms[EXPORTED] or forms[CANONICAL][1] >= forms[EXPORTED][1]:
            raise GraphError("%s: the two forms are not an LF file and its longer CRLF form" % where)
        pins[name] = forms
    return pins


def pinned_form(raw: bytes, forms: dict):
    """Which approved form these bytes are: CANONICAL, EXPORTED or None. Hash
    and length must both be exactly one form's; nothing is converted to find a
    match. The other form is then made from these bytes (line ends only) and
    must be the other pin, which shows the two pins are one content."""
    mine = (hashlib.sha256(raw).hexdigest().upper(), len(raw))
    for form, other, made in ((CANONICAL, EXPORTED, raw.replace(b"\n", b"\r\n")), (EXPORTED, CANONICAL, raw.replace(b"\r\n", b"\n"))):
        if mine == forms[form]:
            if (hashlib.sha256(made).hexdigest().upper(), len(made)) != forms[other]:
                raise GraphError("the file is the pinned %s bytes, but its %s form is not the other pin: the two pins are not one content" % (form, other))
            return form
    return None


# ------------------------------------------------------------- the scripts

def script_source(script: str, scripts: Path = SCRIPTS):
    """(path, what it extends in lower case or None) of the one source whose
    Scriptname header is this script's whole name, namespace and all, letter
    case aside. A file of the same last name that declares another script is
    not it: GraphError. Papyrus keeps Ns:Name in Ns/Name.psc; the folder read
    here is one namespace's, so the header is what settles identity."""
    if not isinstance(script, str) or not re.fullmatch(r"[A-Za-z_]\w*(:[A-Za-z_]\w*)*", script):
        raise GraphError("%r is not a script name" % (script,))
    last = script.split(":")[-1].lower()
    named = sorted(f for f in Path(scripts).glob("*.psc") if f.stem.lower() == last)
    if not named:
        raise GraphError("no source for %s: no %s.psc among the scripts" % (script, script.split(":")[-1]))
    if len(named) > 1:
        raise GraphError("%d sources could be %s: %s" % (len(named), script, [f.name for f in named]))
    header = None
    for line in named[0].read_text().splitlines():
        code = line.split(";")[0].strip()
        if code:
            header = re.match(r"^Scriptname\s+([\w:]+)(?:\s+extends\s+([\w:]+))?", code, re.I)
            break
    if not header:
        raise GraphError("%s does not begin with a Scriptname header" % named[0].name)
    if header.group(1).lower() != script.lower():
        raise GraphError("no source for %s: %s declares %s, which is another script" % (script, named[0].name, header.group(1)))
    return named[0], (header.group(2).lower() if header.group(2) else None)


def declared_properties(script: str, scripts: Path = SCRIPTS) -> dict:
    """{name: (type in lower case, is array)} as the source of exactly this script declares."""
    path, _ = script_source(script, scripts)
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
    this project extends, followed by whole script name. None if the source of
    exactly that script is not there to read."""
    seen = set()
    while ":" in type_name:
        if type_name in seen:
            return None
        seen.add(type_name)
        try:
            _, type_name = script_source(type_name, scripts)
        except GraphError:
            return None                     # no source of that identity: unknown, reported by the caller
        if type_name is None:
            return None
    return type_name


def recording_budgets(script: str, scripts: Path = SCRIPTS) -> dict:
    """{sound property: [seconds, ...]} where the script itself gives a
    recording a number of seconds in a Show…Recording call. A budget is how
    long the script allows, not how long the clip is."""
    text = script_source(script, scripts)[0].read_text()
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


# --------------------------------------------------------------- the shape

def check_shape(bindings, provenance, recordings, sdk, handoff=None):
    """The nesting every later check relies on, looked at once and by name.
    Raises GraphError saying which place holds what; it never mends, skips or
    guesses. Values inside a well-shaped place are for the validator."""
    b = _need(bindings, dict, "bindings.json")
    _need(provenance, dict, "provenance.json")
    for name in ("subset", "files"):
        if name in provenance:
            _field(provenance, name, dict, "provenance.json")
    for i, x in enumerate(_field(b, "loadOrder", list, "bindings.json")):
        _need(x, str, "bindings.json.loadOrder[%d]" % i)
    for i, x in enumerate(_field(b, "plugins", list, "bindings.json")):
        where = "bindings.json.plugins[%d]" % i
        _field(_need(x, dict, where), "file", str, where)
        for j, m in enumerate(_field(x, "masters", list, where)):
            _need(m, str, "%s.masters[%d]" % (where, j))
    if "exportProvenance" in b:
        _field(b, "exportProvenance", dict, "bindings.json")
    for i, row in enumerate(_field(b, "ownedWinningIndex", list, "bindings.json")):
        where = "bindings.json.ownedWinningIndex[%d]" % i
        _need(row, dict, where)
        for name in ("formKey", "type", "winningPlugin", "rawRecordSHA256"):
            _field(row, name, str, where)
        _field(row, "editorId", (str, type(None)), where)
    for i, d in enumerate(_field(b, "descriptors", list, "bindings.json")):
        where = "bindings.json.descriptors[%d]" % i
        record = _field(_need(d, dict, where), "record", dict, where)
        _field(record, "formKey", str, where + ".record")
        _field(d, "provenance", dict, where)
        if "SoundFiles" in record:
            for j, f in enumerate(_field(record, "SoundFiles", list, where + ".record")):
                _need(f, str, "%s.record.SoundFiles[%d]" % (where, j))
    for i, a in enumerate(_field(b, "attachments", list, "bindings.json")):
        where = "bindings.json.attachments[%d]" % i
        quest = _field(_need(a, dict, where), "quest", dict, where)
        _field(quest, "formKey", str, where + ".quest")
        if not _field(a, "script", str, where):
            raise GraphError("%s.script is empty" % where)
        _field(a, "winningPlugin", str, where)
        _field(a, "provenance", dict, where)
        for j, prop in enumerate(_field(a, "properties", list, where)):
            at = "%s.properties[%d]" % (where, j)
            _field(_need(prop, dict, at), "name", str, at)
            _field(prop, "type", str, at)
    r = _need(recordings, dict, "recording-metadata.json")
    for i, row in enumerate(_field(r, "recordings", list, "recording-metadata.json")):
        where = "recording-metadata.json.recordings[%d]" % i
        _field(_need(row, dict, where), "path", str, where)
        if not math.isfinite(_field(row, "durationSeconds", (int, float), where)):
            raise GraphError("%s.durationSeconds is not a finite number" % where)
    s = _need(sdk, dict, "sdk-interfaces.json")
    for i, d in enumerate(_field(s, "declarations", list, "sdk-interfaces.json")):
        _need(d, dict, "sdk-interfaces.json.declarations[%d]" % i)
    if handoff is not None:
        _need(handoff, dict, "the source handoff")
        if "matchingPrivateProductFileHashes" in handoff:
            _field(handoff, "matchingPrivateProductFileHashes", dict, "the source handoff")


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
        """As written: what it is shown and listed by."""
        return (self.quest, self.script)

    @property
    def identity(self):
        """What it is: the quest's FormKey exactly, the script's whole name in any letter case."""
        return (self.quest, self.script.lower())

    def by_name(self) -> dict:
        return {p["name"]: p for p in self.properties}


class Graph:
    """The export as read. Nothing here is made up: every value is the
    export's, and what the export does not hold is not here."""

    def __init__(self, bindings, provenance, recordings, sdk, handoff=None, file_forms=None):
        check_shape(bindings, provenance, recordings, sdk, handoff)
        file_pins(provenance)                  # the pin tables are whole and agree, or this is no graph; load() has done the same
        if file_forms is not None:
            for name, form in _need(file_forms, dict, "file_forms").items():
                if name not in DATA_FILES or form not in (CANONICAL, EXPORTED):
                    raise GraphError("file_forms says %r is %r; it says of a data file which approved form it is" % (name, form))
        self.bindings, self.provenance, self.recordings, self.sdk, self.handoff = bindings, provenance, recordings, sdk, handoff
        self.file_forms = dict(file_forms or {})       # {file name: which approved form its bytes are}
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
        # An attachment is one script on one quest. A script's name is the same name in any letter
        # case (Papyrus's rule, and script_source's), so TLM:Act1Walk and tlm:act1walk on one quest
        # are the same attachment given twice. The first is kept under the name it was written
        # with; every later one is kept apart, checked like the rest, and reported.
        self.attachments = {}
        self.duplicate_attachments = []        # [(the later Attachment, the key of the one it repeats)]
        self._identity = {}                    # (quest FormKey, script name in lower case) -> key as written
        for raw in bindings.get("attachments", []):
            a = Attachment(raw)                   # its shape was checked above
            first = self._identity.setdefault(a.identity, a.key)
            if first in self.attachments:
                self.duplicate_attachments.append((a, first))
            else:
                self.attachments[a.key] = a

    def attachment(self, quest_form_key: str, script: str) -> Attachment:
        """By quest and script, both whole; the script's letter case aside. There
        is no lookup by script alone, and none of an attachment given twice."""
        if not isinstance(quest_form_key, str) or not isinstance(script, str):
            raise GraphError("an attachment is asked for by a quest FormKey and a script name")
        key = self._identity.get((quest_form_key, script.lower()))
        if key is None:
            raise GraphError("no attachment of %s on %s; the export has %s"
                             % (script, quest_form_key, sorted(self.attachments)))
        again = [a.script for a, first in self.duplicate_attachments if first == key]
        if again:
            raise GraphError("%s is attached to %s %d times (as %s): which one is meant cannot be said"
                             % (key[1], quest_form_key, 1 + len(again), ", ".join([key[1]] + again)))
        return self.attachments[key]

    def quests_carrying(self, script: str) -> list:
        """Every quest that carries the script: a list, so that nobody takes one for the other."""
        return sorted({q for q, s in self._identity if s == str(script).lower()})

    def recording_for(self, sound_form_key: str):
        """(descriptor record, recording row) for a sound record, through its
        one file path; None where the export holds no descriptor or no row."""
        d = self.descriptors.get(sound_form_key)
        if not d:
            return None, None
        files = d["record"].get("SoundFiles", [])
        if len(files) != 1:
            return d["record"], None
        want = re.sub(r"^data/", "", files[0].replace("\\", "/"), flags=re.I).lower()
        rows = [r for r in self.recordings.get("recordings", []) if r["path"].lower() == want]
        return d["record"], (rows[0] if len(rows) == 1 else None)


def load(directory: Path = EXPORT, handoff: Path = SOURCE_HANDOFF) -> Graph:
    """Reads the four files. Each data file's bytes must be exactly one of the
    two forms the provenance enumerates for it; a graph is not built from
    anything else, and nothing is converted, trimmed or repinned to get one."""
    directory = Path(directory)
    for name in ("provenance.json",) + DATA_FILES:
        if not (directory / name).is_file():
            raise GraphError("%s is missing from %s" % (name, directory.name))
    try:
        provenance = json.loads((directory / "provenance.json").read_bytes().decode("utf-8"))
    except ValueError as bad:
        raise GraphError("provenance.json cannot be read: %s" % bad)
    pins = file_pins(provenance)
    read, forms = {}, {}
    for name in DATA_FILES:
        raw = (directory / name).read_bytes()
        forms[name] = pinned_form(raw, pins[name])
        if forms[name] is None:
            raise GraphError("%s is neither approved form of the file: %d bytes, SHA-256 %s; the provenance approves %s"
                             % (name, len(raw), hashlib.sha256(raw).hexdigest().upper()[:16],
                                " and ".join("%s %d bytes %s" % (f, pins[name][f][1], pins[name][f][0][:16]) for f in (CANONICAL, EXPORTED))))
        try:
            read[name] = json.loads(raw.decode("utf-8"))
        except ValueError as bad:
            raise GraphError("%s cannot be read: %s" % (name, bad))
    known = None
    if handoff and Path(handoff).is_file():
        try:
            known = json.loads(Path(handoff).read_bytes().decode("utf-8"))
        except ValueError as bad:
            raise GraphError("the source handoff %s cannot be read: %s" % (Path(handoff).name, bad))
    return Graph(read["bindings.json"], provenance, read["recording-metadata.json"], read["sdk-interfaces.json"], known, forms)


# ----------------------------------------------------------- the checking

def _target(graph, finds, where, target, alias):
    """Checks one link. Returns ('none'|'stock'|'owned'|'bad', record kind or None)."""
    def error(code, text):
        finds.append(Finding("error", code, where, text))

    if not isinstance(target, dict) or "formKey" not in target:
        error("link-shape", "the link is %s, not a target with a FormKey" % _describe(target if target is not None else _MISSING))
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
    stock = target.get("stockIdentifierOnly", _MISSING)
    if not isinstance(stock, bool):
        error("stock-flag", "stockIdentifierOnly is %s; it is exactly true or false" % _describe(stock))
        return "bad", None
    if stock:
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

    # Whose script this is: the source of exactly this name, or nothing is held against it.
    try:
        declared = declared_properties(a.script, scripts)
    except GraphError as no_source:
        error("script-identity", str(no_source))
        declared = None
    # Whose quest this is.
    prov = a.raw["provenance"]
    if a.raw["quest"].get("stockIdentifierOnly", _MISSING) is not False:
        error("stock-flag", "the quest's stockIdentifierOnly is %s; a quest a script of ours is attached to is exactly false"
              % _describe(a.raw["quest"].get("stockIdentifierOnly", _MISSING)))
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
    names = [p["name"] for p in a.properties]
    for name in sorted({n for n in names if names.count(n) > 1}):
        error("duplicate-property", "%s is bound %d times" % (name, names.count(name)))
    if declared is None:
        return finds
    for p in a.properties:
        name, kind = p["name"], p["type"]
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
        elif kind in SCALARS or (kind.endswith("[]") and kind[:-2] in SCALARS):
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
        if form != CANONICAL:
            finds.append(Finding("note", "line-ends", name, "this copy is the %s form the provenance approves, not the %s bytes the repository holds" % (form, CANONICAL)))
    for a, first in graph.duplicate_attachments:
        error("duplicate-attachment", "%s on %s" % (a.script, a.quest),
              "the same script is attached to the same quest more than once: this repeats %s%s"
              % (first[1], "" if first[1] == a.script else " (a script's name is one name in any letter case)"))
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
    if not isinstance(p.get("fileRepresentations") or {}, dict):
        error("provenance", "fileRepresentations", "not a table of the files' forms")
    if not (p.get("originalExportSHA256") == subset.get("sourceSHA256") == exported.get("fullLocalExportSHA256")):
        error("provenance", "originalExport", "the hash of the full export is given three ways and they are not one")
    if subset.get("publishedSubsetSHA256") != (p.get("files") or {}).get("bindings.json"):
        error("provenance", "subset", "the subset's hash is not the hash of bindings.json")
    rep = (p.get("fileRepresentations") or {}).get("bindings.json")
    if isinstance(rep, dict) and (subset.get("subsetBytes"), subset.get("rawExportSubsetSHA256"), subset.get("rawExportSubsetBytes")) != (
            rep.get("canonicalLFBytes"), rep.get("exportedCRLFSHA256"), rep.get("exportedCRLFBytes")):
        error("provenance", "subset", "the subset's byte counts or raw-export hash are not those of the two forms of bindings.json")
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
    for path in sorted({x for x in paths if paths.count(x) > 1}):
        error("recording", path, "listed %d times" % paths.count(path))
    known = (graph.handoff or {}).get("matchingPrivateProductFileHashes", {})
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
    if graph.handoff is not None and sorted(wavs) != sorted(paths):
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
    try:
        declared = declared_properties(a.script, scripts)
        budgets = recording_budgets(a.script, scripts)
    except GraphError:
        return finds                        # no source of this identity: check_attachment says so

    def linked(p):
        """The FormKey a well-shaped object property points to, or None; a misshapen link is check_attachment's to report."""
        target = p.get("target")
        key = target.get("formKey") if isinstance(target, dict) else None
        return key if isinstance(key, str) else None

    for p in a.properties:
        name = p["name"]
        if declared.get(name, ("", False))[0] != "sound" or p["type"] != "object":
            continue
        where = "%s on %s.%s" % (a.script, a.quest, name)
        key = linked(p)
        if key is None:
            continue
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
    if pair[0] and pair[1] and pair[0]["type"] == "object" and linked(pair[0]) is not None:
        where = "%s on %s.RecordedAdaInquirySeconds" % (a.script, a.quest)
        _, row = graph.recording_for(linked(pair[0]))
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
    for a in [graph.attachments[key] for key in sorted(graph.attachments)] + [a for a, _ in graph.duplicate_attachments]:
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
        out.append("%s on %s (%s), winning plugin %s" % (a.script, a.quest, a.quest_editor_id, a.winning_plugin))
        try:
            c = completeness(graph, a, scripts)
        except GraphError as no_source:
            out.append("  not held against any source: %s" % no_source)
            continue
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
