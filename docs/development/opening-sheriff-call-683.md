# The sheriff’s call at the wagon

Dunmore’s encounter gives the player a peaceful way to ask for help. Previously the notification announced Pritchard’s arrival before the game tried to move him. If his approach failed, the player was told that he had arrived and that he could not get there.

The call now says “You call toward Mercy for Sheriff Pritchard.” The arrival check, warning, withdrawal, recovery path and dispatch handover keep their existing conditions. Directions still tells the player when the visit is unfinished.

## Verification

- The failed-approach test now checks the notification alongside the existing position, stage, inventory and repeatable directions checks. It reproduced the defect before the change. The two local suites for Act I and the guide passed all 97 tests afterward.
- Private run 670 on build 667 deliberately interrupted the approach. The player retained the dispatch. Directions told the player to speak to Pritchard again when the road was clear and to hand over the dispatch at his cabin. A failed return has simulation coverage only.
- Private run 679 on build 678 retained the same two guidance scripts. All four Cutters withdrew alive. Pritchard accepted the dispatch, acknowledged Nell’s rescue, received Ada’s account on the first report and offered three roads. The rail response named Gussie Lockridge at Iron Junction. All 15 staged checkpoints passed. The operator chose the 12 dialogue responses in Fallout. Test scripts handled pickup, transit and conversation starts.

The private build has additional local changes. These results describe the tested branch of the story. They do not certify a fresh build of this repository, uninterrupted traversal, ordinary player input, audible speech or travel to Iron Junction.

## Next check

Verify normal activation of the sheriff at the doorway and distinguish the two travel clipboards on the same crate by their displayed names. Keep the player’s dispatch until the handover at Mercy. Collect separate evidence of movement and in-game speech before closing those checks.
