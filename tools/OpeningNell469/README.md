# Outcome-safe Nell saved-wagon caption

This versioned, source-only recipe changes one existing message caption. Nell's saved-wagon message formerly said "You kept the Cutters off my wagon". Its branch checks the Saved outcome, not a player-contribution ledger. The replacement is "The wagon got through". Thirty caps, her aversion to debt, the rest of the sentence and all three choices remain unchanged. This preserves the outcome without awarding unsupported personal credit.

The actual message is MESG01000850, owned by the main plugin. The recipe appends that existing form's override to the project addon, changing only DESC. All its non-DESC fields, buttons and order are literal. All existing addon records and group metadata are preserved, except the necessary header record count increment. The next local ID remains unchanged. No scripts, voice files, rewards, quest behavior, new form IDs or canon facts are introduced.

## Local inputs and use

Use Python's standard library and the separately published `tools/OpeningDispatch277/plugin_bytes.py`, supplied explicitly with `--parser`. Its bytes must match exactly one of the two approved representations before import:

- LF: `7B8B8AB05E596F3C8108B64A68B0428CDEAA6731EA4BC3FBCE782C627C19E094`
- CRLF: `85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C`

Provide your own matching local project files. No plugin bytes or game assets are included. The fixed parent is the development455 addon `61B6E1A223668EB4BF9C8A330054F94CEFFC14E9293D956A44AD8ED20A2F60E7`; the main and world pins are in `evidence.json`. A later installed addon is not this input.

Create an empty workspace output directory, then use new output filenames:

```text
python -O nell469.py forward --parser plugin_bytes.py --input parent.esp --main TheLastMeridian.esp --world TLMWorldSlice.esp --output output/nell469.esp
python -O nell469.py inverse --parser plugin_bytes.py --input output/nell469.esp --output output/restored-parent.esp
```

Forward output is exactly `9072D07BDFF385D81272C0D47C3A8A70C7544391C4E0D89288ABC0BD8D9B72EB`. Inverse requires that exact result and restores the entire parent byte for byte. Wrong generations and occupied output paths refuse. The recipe neither installs nor launches anything and does not reconstruct the full game stack.

## Evidence and limits

One optimized CLI forward/inverse run used the exact LF parser on workspace copies; wrong-parent, wrong-main and occupied-output checks refused. These are source/binary checks, not native interaction tests.

Historical development retention470 applied this exact addon to a 76-file stack, preserving the other75 files, all ten primary profile configuration files and saves, and the protected regular-state inventory. No game was launched. Native caption display and full opening remain unverified. Prior NellSaved audio previews contain the old words and remain historical and uninstalled; they do not match this new caption. No new audio was generated here.
