# Wooded-road reference batch502

A versioned source recipe for nine passive roadside references: four maple trees, two stumps and three boulders using four existing stock STAT types. It reproduces the separately reviewed502 layout without changing any existing actor, marker, quest, script, audio, terrain or precombine record. It neither installs nor launches the game.

## Exact local inputs

Use Python's standard library, your matching local project addon, and the existing public `tools/OpeningDispatch277/plugin_bytes.py` parser supplied explicitly. Before import the parser bytes must equal exactly one approved representation:

- LF: `7B8B8AB05E596F3C8108B64A68B0428CDEAA6731EA4BC3FBCE782C627C19E094`
- CRLF: `85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C`

Fixed parent addon SHA256:
`48D948672C0F4A354F162095898EC95FC20B9B2BF1387A2E583D435C29A6C937`

Result addon SHA256:
`5741815E55E329AA0A8464C18E4289F864E93AA7489F45C738A89830F9495D4A`

This is one partial step in a fixed-parent project chain, not a full-stack rebuild or an arbitrary-addon editor. Later generations are not valid inputs. You supply the matching files locally; this packet includes no plugin, native record payload, mesh, texture, material, compiled script, WAV, raw mesh evidence, game log or save. The game supplies the existing stock assets; no new asset or dependency is added.

## Run only in a workspace

Create an empty output directory and use new output filenames:

```text
python -O wooded502.py forward --parser plugin_bytes.py --input parent.esp --output output/wooded502.esp
python -O wooded502.py inverse --parser plugin_bytes.py --input output/wooded502.esp --output output/parent-restored.esp
```

Forward adds only REFR030008C6 through030008CE, in the existing Commonwealth cell temporary-reference group. All196 previous nonheader records and complete paths, plus group metadata, are literal. Header count212 becomes221; next local8C6 becomes8CF. Reserved bench8B1 and retired8BF are not reused. The full inverse removes only those nine records and restores the entire parent byte for byte. Exact output and full inverse are checked before exclusive output creation; occupied output files or links refuse.

## Checks and limits

Six optimized CLI cases ran once with the exact LF parser: forward matched the source-reviewed candidate byte for byte; inverse restored the full parent; wrong parent, wrong candidate, occupied output and unapproved parser each refused. The bad parser was rejected before import, and refused outputs were not written. These are source/binary checks, not native tests.

The earlier private layout work used finite donor, render-mesh, terrain, canopy, route and actor/marker-envelope screens. This portable recipe reproduces its fixed poses and IDs; it does not repeat or certify geometry analysis. Some canopy contacts were explicitly qualified in the source work. No visibility, collision, Havok, LOD, navigation, walking, AI, save compatibility, visual usefulness or full-scene/opening acceptance is claimed. Existing fixed804/A24 views do not establish this batch's presentation. Source fit is not a native certification.

Independent502 source review SHA256: `DBD2AAC38B86F70DBEB298E831D8966CCA027B31B644C7DB22A2E208F965F89A`. Licensed inputs and private source evidence remain local. This two-file packet is only the recipe and explanation; publication, installation and any native observation are separate decisions.
