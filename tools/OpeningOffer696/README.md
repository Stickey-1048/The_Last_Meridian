# Dunmore’s offer at the wagon

In the opening at Mercy Crossing the player can ask “What if I help you?” and hear the terms. **No deal** is the default. Robbing the wagon requires the second, explicitly labeled answer. A refusal leaves the hold-up unresolved. Calling the sheriff directly is a separate choice.

## Packaging contract

Keep the original 084A message in place. Its first answer accepts the deal, so reordering it in place could invert an earlier script’s meaning. The new Act1Walk only accepts answer 1 from TLM_MSG_A1_DunmoreOffer693 at local 0x8DD in TLMCommonwealthOpening141.esp. A missing or invalid message, a failed display or an unexpected answer leaves the deal unaccepted. Without the new addon, the player cannot take this deal. The script cannot validate a later plugin’s button text or order at runtime.

Ship the changed WorldSlice question, the opening addon and the matching compiled Act1Walk together. The general WorldSlice builder is not a replacement for the private build. This recipe works on copies of the exact 686 plugins. It adds one 246-byte message to the addon, updates the group size and two header counts, and edits one same-length question in WorldSlice. The original offer and its script property stay intact.

## Offline reproduction

Use Python 3.11 or newer. Place the two 686 plugin copies together in a scratch directory named parent. Leave both destination directories absent.

~~~text
python offer.py parent --out preview
python offer.py preview --reverse --out recovered
python offer.py packaged-copy
~~~

The third command checks the exact private 696 baseline plugin, two revised plugins and compiled Scripts/TLM/Act1Walk.pex. A fresh compiler output can differ in bytes and requires separate review. The checker reads a package directory only. Confirm the actual active load order separately. TheLastMeridian.esp must precede TLMWorldSlice.esp, then TLMCommonwealthOpening141.esp. Reject additional overrides that change 0849, 084A or the new offer, or replace Act1Walk. No game assets, compiled scripts, save files or installation step are included.

## Evidence and limits

The private preview showed the highlighted refusal in Fallout. Clicking it left the dispatch in hand, caps unchanged and the wagon unresolved without starting combat. A separate staged run on 696 verified the direct call for help, four living withdrawals, the sheriff’s dispatch, Ada’s account and the rail directions. Movement and activation were scripted. The player-facing answers were selected through the game menus. Acceptance of the robbery was checked in simulation. Returning to Dunmore after refusal needs a separate in-game test.

The paired script compiled locally. The three focused simulator suites passed 140 tests. The two plugin previews matched the installed 696 bytes and the inverse recovered both original files. A separate record scan confirmed the winning button order and preserved legacy records. Twenty-six mixed-version and tampered inputs were rejected. This draft still needs packaging review and broader integration checks.
