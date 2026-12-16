# A second chance to save the wagon

The player can ask what Dunmore is offering and turn down the deal. The wagon is still in danger. While the encounter is live, speaking to Reese Dunmore again and choosing **[Call for help]** brings Sheriff Pritchard over. Walking away remains a choice. Refusing the deal earns no money.

This change adds a brief prompt after the separate **No deal** answer.

> Talk to Dunmore now for [Call for help].

The prompt requires an active encounter, the original available speaker and a safe interaction. It does not open a menu, start another conversation, retarget the quest, change the timer or resolve the hold-up. If the engine returns the same zero value on menu dismissal, the prompt can also appear then. The original walk-away answer and the deal remain distinct.

## Findings from the private game

- On build 696 the question, refusal, second conversation, call for help and sheriff warning passed 21 checks. The encounter stayed unresolved and peaceful on refusal. After the warning all four living Cutters withdrew and the sheriff returned home. All four dialogue choices were clicked in the game. Movement, pickup and both activations were scripted.
- A disposable preview with the same logic and a longer prompt passed the same 21 checks. The 80-character message fit but disappeared between samples at 1.733 and 2.250 seconds after sampling began. The crosshair pointed at a different Cutter. Shortening the copy makes the next action easier to scan but cannot fix a sightline problem.
- These two runs closed with all 558 protected files and the private profile and saves unchanged. Neither run establishes ordinary walking, player activation or voice playback.

## Build and verify

Apply this source on top of the paired offer in #81. Keep its exact plugin pair and order. Compile TLM/Act1Walk from this revision separately. The historical tool in tools/OpeningOffer696 checks the compiled 696 baseline and should continue to reject a different script. Keep the candidate and the baseline in separate packages. No game assets, build products, profiles or saves are supplied here.

The 40-character revision compiled successfully in the local Papyrus SDK. Simulation passed 144 checks with the repository guide and 136 plus four guide scenarios in the private fixture. The two suites overlap. They cover successful re-entry, refusal without a reward, stale state, unavailable speakers and interrupted menus. The shorter text has yet to be seen in the game.

## Next acceptance check

Maya and Sam should use an empty disposable profile, confirm the shortened message fits, and face the original **Reese Dunmore**. Require the visible name and an activation by the player. Stop if the prompt says **Tellico Cutter**. Check that calling the sheriff still saves the wagon without combat. Verify the original files and saves again after closing. Keep voice and walking checks separate.
