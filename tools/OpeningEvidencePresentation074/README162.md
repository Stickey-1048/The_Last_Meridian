# Current Mercy briefing fixture membership

The current authored build contains 18 quests. An older briefing test still expected 15 and failed after its seven actual interaction/model checks had passed. The explicit expected list now adds only the three already authored Black Ledger and Blackstone quests; it is not generated from the fixture under test.

Every original visit, model/world comparison, stage guard and forbidden-source check is retained. New read-only snapshots verify five state dimensions of each added quest after each visit. Fifteen seeded counterfactuals must fail the existing external-world oracle, proving that changing later quest state is still rejected.

The original failing case and the new mutation case passed in the stand-in simulator. No production script, model, generated fixture, game file or validator changed. This is a test-only correction, not a game pass or an aggregate suite pass. Other failures remain unresolved.
