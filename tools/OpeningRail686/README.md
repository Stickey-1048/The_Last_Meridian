# Pritchard’s directions at Mercy Crossing

Two clipboards share a crate. The rail hint now names **Road to Iron Junction** so the player can distinguish it from Greenwater.

## Reproduce the change

Use Python 3.11 or later in a scratch directory with a copy of the private build 678 opening addon.

```text
python rail_directions.py copy678.esp preview686.esp
python rail_directions.py --reverse preview686.esp recovered678.esp
```

The script checks the exact input and output hashes and refuses existing destinations. There is no installation step. Only the 51-byte footer of MESG 010008A1 changes. The spoken line, Continue button, travel references and scripts stay intact.

## Private game test

All 15 staged checkpoints passed. The operator chose 12 dialogue responses in Fallout 4. Four Cutters withdrew alive. Pritchard accepted the dispatch, acknowledged Nell’s rescue and took Ada’s report on the first try. After the operator selected the rail, Pritchard’s full reply, both lines of guidance and Continue fit on screen. Independent review confirmed the visible text and all 83 installed files matched the tested copy.

The test helper handled pickup, transit and starting conversations. The next checks are ordinary movement, activation of the correct clipboard, arrival at Iron Junction and audible in-game dialogue. No game assets or saves are included.
