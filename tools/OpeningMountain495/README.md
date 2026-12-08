# Three-boulder mountain shoulder495

This source-only recipe adds three passive weathered boulder references beside the retained roadside outcrop, forming a descending rocky toe. It changes no old placed object, actor, journal, quest, audio, terrain, precombine or controls. It does not install or launch the game.

## Exact versioned inputs

Supply your own matching local project addon, plus the already-published `tools/OpeningDispatch277/plugin_bytes.py` parser. Python standard library only. The parser is verified before import against exactly these representations:

- LF SHA256: `7B8B8AB05E596F3C8108B64A68B0428CDEAA6731EA4BC3FBCE782C627C19E094`
- CRLF SHA256: `85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C`

Parent addon SHA256: `5D4F403EDB227495BC872568C30C7A9D097E48476736613C295314A9A6823C25`.

Result addon SHA256: `48D948672C0F4A354F162095898EC95FC20B9B2BF1387A2E583D435C29A6C937`.

These are fixed historical project generations, not arbitrary versions or a full game-stack rebuild. An addon from a later step is not this input. No plugin, native record, mesh, texture, WAV, PEX, raw game log or save is included. The existing game supplies the original RockBoulder03 model; the recipe copies no asset bytes and adds no dependency.

## Run in a workspace

Create an empty output directory. Both output filenames must be new; occupied files or links refuse.

```text
python -O mountain495.py forward --parser plugin_bytes.py --input parent.esp --output output/mountain495.esp
python -O mountain495.py inverse --parser plugin_bytes.py --input output/mountain495.esp --output output/parent-restored.esp
```

Forward adds exactly owned REFR030008C3/C4/C5 in the existing Commonwealth cell's temporary-reference group. Each references native scriptless STAT0002F79B, Landscape/Rocks/RockBoulder03.nif. It preserves all193 old nonheader records and complete paths, plus group metadata. Header count209 becomes212; next local8C3 becomes8C6. Reserved bench8B1 and retired8BF are not reused. Full inverse removes only the three references and restores the entire exact parent byte for byte. The recipe verifies both output hash and inverse before exclusive output creation.

## Checks and limits

Six optimized CLI cases were exercised once with the exact LF parser: exact forward output, whole inverse, wrong-parent refusal, wrong-candidate refusal, occupied-output refusal without changing it, and bad-parser refusal before import. The forward bytes equal the separately source-reviewed495 candidate. This is binary/source validation, not a native game test.

The underlying source design used finite local mesh/terrain, old-object, route/actor/marker envelope and rock-to-rock contact screens. The group has intentional rock joins and natural ground embedding. Those checks are not certified collision or navigation, continuous support, screen visibility or Havok behavior; the portable recipe reproduces the accepted layout and does not rerun that geometry analysis. Native appearance, visibility, usefulness, Havok, walking, AI traversal and save behavior remain unverified. No full-opening or performance claim follows.

This two-file packet contains only the recipe and this explanation. Independent source review495 is pinned by `19B68A88A3A241D674BB69385271B2F059BB51D0A3098637F084AA676B286E76`; its private evidence and licensed inputs are not redistributed. Retention, testing and publishing remain separate decisions.
