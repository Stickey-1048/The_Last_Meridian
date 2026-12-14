# Opening road shoulder detail

This fixed-parent recipe adds one weathered fallen trunk beside the existing north-road stump and outcrop on the approach to the sheriff. It reproduces the privately retained development492 addon. It is a small woodland detail; it does not expand the terrain or certify the opening.

Supply the existing public `tools/OpeningDispatch277/plugin_bytes.py` and your own exact development483 addon. The recipe validates parser bytes before importing them. It accepts only the recorded LF or CRLF representations, not arbitrary normalization.

```text
python -O tools/OpeningRoadShoulder490/road490.py forward --parser tools/OpeningDispatch277/plugin_bytes.py --input local/parent483.esp --output local/road492.esp
python -O tools/OpeningRoadShoulder490/road490.py inverse --parser tools/OpeningDispatch277/plugin_bytes.py --input local/road492.esp --output local/restored483.esp
```

Use new output filenames. Parent SHA256 is `9112253F12BEE6C2A625609341ABF1E748BF9D4CC5548DED4CA5150B062F28F8`; candidate is `5D4F403EDB227495BC872568C30C7A9D097E48476736613C295314A9A6823C25`. Inverse restores the entire parent byte for byte. Other generations and occupied outputs refuse. Only the new addon output is written; nothing is installed, launched, downloaded or configured.

The new passive reference is local ID C2, using the existing official TreeLog01 static. All 192 prior nonheader records and complete paths remain literal. Header count208 becomes209 and next ID becomes C3; reserved B1 and retired BF remain unused. No actor, quest, control, voice, evidence, landscape or precombine record changes. The official game supplies its own mesh and textures; none are distributed here. This recipe does not reconstruct the full development stack or independently inspect an arbitrary user's installed assets.

Private source review checked the selected mesh, nine finite underside sections, four overlapping native render components and authored route/object margins. The conservative distance from the trunk bounds to the route centerline is151.859 units, beyond the96-unit half-width. These are source proxies, not engine collision or walking results. A narrow tip may stand15.45 units above terrain and could look raised. Native appearance, usefulness, Havok support, navigation and the full opening remain unverified. Existing fixed views did not establish a reliable visual test, so no screenshot or native scene pass is claimed.

Independent source and installation readback accepted the development iteration while retaining these limits. The private installation changed only the addon, preserved the other76 product files and all primary configurations/saves, and preserved the regular Fallout setup. No game was launched for this installation. Earlier CI166 covered Nell's source change; it is not claimed as this recipe's CI or game evidence.
