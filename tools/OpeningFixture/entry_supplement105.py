"""One immutable historical070 quest/alias subset; no exporter or native state."""
import copy
import hashlib
import json
from pathlib import Path

KEY = "00091C:TLMWorldSlice.esp"
RECORD_SHA = "17388383A93959A07774529AE432F246788567D071120230FBB55EFBF2447D19"
SOURCE_SHA = "7B2D04864C86097B5EC28D6D9B4DA546B97ABF7AFE2AAB464B28B96BE95556F4"
# Canonical LF bytes, independent of050/059 and their immutable provenance.
SHA = "62C3427C113B854347B2B803BFF0F0592123BBE29BD4661FB91521DDD6C8DAFE"
SIZE = 6876


def load(path=None):
    raw = (Path(path) if path is not None else Path(__file__).with_name("entry91c105.json")).read_bytes()
    if len(raw) != SIZE or hashlib.sha256(raw).hexdigest().upper() != SHA:
        raise ValueError("105 entry supplement is not the exact pinned canonical LF bytes")
    return json.loads(raw)


def merge(runtime, graph, source):
    if not isinstance(source, dict) or set(source) != {"schemaVersion", "source070SHA256", "historicalPlugins", "questContent", "aliasTable"}:
        raise ValueError("105 exact supplement schema required")
    if type(source["schemaVersion"]) is not int or source["schemaVersion"] != 1 or source["source070SHA256"] != SOURCE_SHA:
        raise ValueError("105 schema/source provenance mismatch")
    # Even callers supplying a decoded document cannot bypass the pinned subset.
    canonical = (json.dumps(source, indent=2, ensure_ascii=True) + "\n").encode("utf-8")
    if len(canonical) != SIZE or hashlib.sha256(canonical).hexdigest().upper() != SHA:
        raise ValueError("105 decoded supplement differs from the reviewed subset")
    row, table = source["questContent"], source["aliasTable"]
    rec = row["record"]
    if rec["formKey"] != KEY or rec["editorId"] != "TLM_WS_Entry" or rec["type"] != "QuestBinaryOverlay":
        raise ValueError("105 quest identity/type mismatch")
    if row["provenance"]["rawRecordSHA256"] != RECORD_SHA or table["provenance"]["rawRecordSHA256"] != RECORD_SHA or graph.index[KEY]["rawRecordSHA256"] != RECORD_SHA:
        raise ValueError("105 record does not match050 indexed bytes")
    if source["historicalPlugins"] != runtime["plugins"]:
        raise ValueError("105 historical025 plugin pins disagree with059")
    if row["storedFlagsRaw"] != 1280 or row["storedQuestFlags"] != "RunOnce, WarnOnAliasFillFailure" or rec["Stages"] != [] or rec["Objectives"] != []:
        raise ValueError("105 only stored1280/no-stages/no-objectives quest admitted")
    if table["quest"]["formKey"] != KEY or table["aliasCount"] != 1 or len(table["aliases"]) != 1:
        raise ValueError("105 exactly one alias required")
    alias = table["aliases"][0]
    if type(alias["id"]) is not int or alias["id"] != 0 or alias["flags"] is not None or type(alias["flagsRaw"]) is not int or alias["flagsRaw"] != 0 or alias["storedFields"]["Flags"] is not None:
        raise ValueError("105 only exact null/raw-zero alias flags admitted")
    result = copy.deepcopy(runtime)
    result["questContent"].append(copy.deepcopy(row))
    modeled_table = copy.deepcopy(table)
    # Preserve the immutable source null/raw0. The existing adapter expects a
    # flag-string; zero becomes '0' ONLY on this private modeled copy.
    modeled_table["aliases"][0]["flags"] = "0"
    result["aliasTables"].append(modeled_table)
    return result
