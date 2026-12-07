# Opening journal 298

The unvoiced first journal entry now connects Gantt's unfinished delivery to the immediate goal: find his sealed dispatch and take it to Pritchard's cabin. The maintenance ledger remains a separate, optional investigation. No accepted promise, player biography, deputy rank, dispatch contents or new plot fact is added.

> The wreck has stopped Gantt's journey, but his sealed dispatch still belongs with Sheriff Pritchard. Find the case beside Gantt and take it to Pritchard's cabin in Mercy Crossing. The maintenance ledger is separate, optional evidence.

## Source and exact local reproduction

The accompanying `tools/PluginBuilder/Spec.cs` is an exact copy from repository commit `4a11d302efa97db66bfa0b43930bfa943128c066` with only the MQ01 stage 10 journal literal replaced. It preserves all other canonical source bytes. Applying this source edit alone does not recreate the current private 75-file build.

`journal298.py` uses Python 3's standard library and the existing public `tools/OpeningDispatch277/plugin_bytes.py`, passed explicitly and hash checked against only SHA256 `7B8B8AB05E596F3C8108B64A68B0428CDEAA6731EA4BC3FBCE782C627C19E094` (public LF) or `85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C` (local CRLF). It requires matching project inputs: the private development 292 addon, main and world plugins listed in `evidence.json`. It is a fixed-parent recipe, not a full-stack build or an installer. No licensed plugins, assets, compiled scripts, SDK, audio or private logs are distributed.

```powershell
python journal298.py forward --input <292-addon.esp> --main <project-main.esp> --world <project-world.esp> --parser <repo>/tools/OpeningDispatch277/plugin_bytes.py --output <new-addon.esp>
python journal298.py inverse --input <new-addon.esp> --parser <repo>/tools/OpeningDispatch277/plugin_bytes.py --output <restored-parent.esp>
```

Forward must produce SHA256 `09C1DA11679D2589AE905E507788A47CF3088C312EA01C569053D15CCB3F79F8`; inverse returns exact parent `A60A66C6833F33256C0A446CC3A6B91DA29404D5B9C99A336877B79F13549A31`. Use new output filenames. Explicit guards reject a wrong parent, an occupied MQ01 override, wrong project main/world/parser, or an existing output, including under optimized Python. Forward verifies the full inverse before exclusively creating its output. It has no default game paths, installation, launch, profile or manifest operation.

## Scope and evidence limits

The actual current winner is main QUST `0100081A`. The pinned world and parent addon have no override. Their master lists preserve the required Fallout4/main/world prefix, so the copied winning quest's embedded references retain their meaning. Only its stage 10 `CNAM` changes; all other quest subrecords, aliases, VMAD, objectives, stages and flags remain literal. The addon uses the existing QUST group, increases the mechanical header count from 178 to 179, and retains next ID `8B1`. Every old addon record and path is unchanged.

The text is 234 ASCII characters. It preserves the approved voiced prologue and its accepted, declined and unheard request branches. It does not require an additional notification or quest-state write. Local exact forward/inverse and refusal checks passed; these are source reproduction checks, not game rendering or gameplay tests.

Native journal display, full opening completion, walking and audio certification remain unproved. No fresh native trial is claimed. Root subsequently installed this source-reviewed addon as development 299, with only the addon changed among 75 files. The other 74 files, six profile files and 555 protected regular files remained unchanged; QA/startup stayed off and the game was closed. This is source-record readback acceptance only: native journal display remains unverified. The exact retained manifest and receipt pin are recorded in evidence.json.

Parser compatibility amendment: only these two exact byte hashes are accepted before import; arbitrary normalized or modified parser files are refused. The LF and CRLF files contain identical code after line-ending comparison. Historical evidence/CLI parser pins remain records of the original CRLF validation; this amendment does not reclassify or rerun those results.
