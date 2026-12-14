# Clear choices at the wagon

Two narrow changes are kept separate here:

- **319 choice label:** the unvoiced “Take the share.” button becomes “[Help rob the wagon] Take the share.” It makes the existing action explicit. It does not promise a death, reward or faction membership. Dunmore's spoken caption/audio, the Leave button, raw button indices and all outcome behavior remain unchanged.
- **323 guarded retry notice:** only after existing Dunmore-yield playback returns false, the reused notification-only helper can say: “The wagon is still held. When everyone is quiet and safe, speak to Dunmore and choose [Call for help] again.” Current full help context, pending/return authority, outcome/fighting and epoch checks remain required. No automatic retry, voice replay, movement, quest state, rewards or safety relaxation is introduced.

## Source and local reproduction

The accompanying canonical SpecAct1.cs is the exact319 single quoted-button-literal change from bed5412d989c30718e9e525052879608141a21fb. Act1Walk.psc is the exact source-reviewed323 canonical LF artifact: one call in the existing failed-yield branch plus the literal previously reviewed186 helper appended to the307 parent. Other source bytes invert exactly. No compiled script, licensed plugin/assets/SDK, raw logs, audio, saves or private paths are distributed.

The standard-library choice319.py uses the existing public tools/OpeningDispatch277/plugin_bytes.py, supplied explicitly and pinned to SHA7B8B8AB05E596F3C8108B64A68B0428CDEAA6731EA4BC3FBCE782C627C19E094 (public LF) or 85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C (local CRLF). It requires exact matching private project inputs: current308 addon5E41, mainC715 and worldA4F (full hashes in evidence.json). This versioned recipe reconstructs only the addon label delta, not the full75-file build or the compiled323 script.

```powershell
python choice319.py forward --input <308-addon.esp> --main <project-main.esp> --world <project-world.esp> --parser <repo>/tools/OpeningDispatch277/plugin_bytes.py --output <new-addon.esp>
python choice319.py inverse --input <new-addon.esp> --parser <repo>/tools/OpeningDispatch277/plugin_bytes.py --output <restored-parent.esp>
```

Forward must produce AD8738F1E39A656FEA9B3C4ED9754DBD8C05BA6A4BD81F49E8E87FD879C8A154; inverse returns exact5E41 parent. It proves the actual winning main MESG0100084A and compatible master prefixes, changes only first ITXT, preserves the two-button order and every other field, and checks whole inverse before exclusively creating new output. Wrong parent/project inputs/parser, occupied override and occupied output refuse, including optimized Python. No default game paths, install, launch, profile or manifest writes.

## Evidence boundaries

Actual321 used a caption-only own QA helper on319 plus the oldED9F runtime. The included unmodified game image shows the full36-character first button and full Leave button without clipping/garbling. Root selected Leave; native raw1 was logged and never forwarded to the real encounter. Natural process exit/VM frozen/log closed/no force/no save and restoration of308 were verified. This is caption readability/input acceptance, not a robbery, help, leave, reward, physical approach or story outcome test.

Separately,323 compiled against the matching local SDK with1succeeded/0failed and passed seven bounded checks. Actual helper/context functions ran against synthetic participants; a whole-handler check used disclosed approach/warning/context/failed-yield doubles. Dead, resolved/fighting, stale/pending/return and cancellation refusals remained. These source/SDK/check results are not native evidence that the retry cue appeared. The321 screenshot cannot certify323 or their combined runtime.

Root subsequently installed these two reviewed components as development324: addonAD87 and matching323 PEX4A146, with manifest CF0E3694023A17FD1CE4465184886C76B40020DDA8DD9C8E7B4AC259259B4E87. Only those two files changed among75; other73, six profile files and555 protected regular files remained unchanged, with QA/startup off and the game closed. This historical installation is source-reviewed and caption-readability-tested; the retry cue and their combined route were not observed natively. Physical walking, audio/acting, Havok and full-opening readiness remain unproved. Earlier308 baseline and321 cleanup do not become acceptance of the later union. Exact receipt and component pins are in evidence.json.

Parser compatibility amendment: only these two exact byte hashes are accepted before import; arbitrary normalized or modified parser files are refused. The LF and CRLF files contain identical code after line-ending comparison. Historical evidence/CLI parser pins remain records of the original CRLF validation; this amendment does not reclassify or rerun those results.
