# Roads in the same conversation

After the completed Ada inquiry, the explicit “Tell me about the roads” choice previously played Pritchard's recorded handoff and stopped. The player then had to activate him again to see the existing road-information menu. This candidate keeps the existing inquiry owner through the handoff; a genuine Continue and fresh ownership/actor checks delegate once to the existing Mercy briefing.

The old inquiry and recorded-media cleanup functions remain unchanged. The existing load subscription is borrowed even when the optional sound binding is absent; cancellation, invalid answers, stale ownership and changed strict context do not authorize the continuation. The briefing keeps its own existing main-quest/delivery and busy gates. No new wait, retry, automatic answer, travel, later-road stage or evidence grant is added.

The shared handoff's unvoiced footer becomes “You can ask about the roads before deciding where to travel.” The approved spoken prefix, recorded audio and Continue button remain unchanged. The neutral footer also fits the earlier debrief caller, which does not immediately open the hub.

## Reproduce the owned footer

This folder uses the repository's existing OpeningEvidencePresentation074 parser/rewrite pattern. In a repository containing that tool, run:

    python tools/RoadsContinuation221/apply_footer221.py --input ORIGINAL_MASTER --output NEW_MASTER

The only accepted forward input is SHA256 37D8C5651E42B45C153FB5B6E0DDEA1710A27007E01CCD9030230B06BB84E00E. It must produce exact F52B7AB214FFAF81A889FB63F08F7A1273BA05C9106494EB48796E0F3F3B4923. `--inverse` accepts only that result and recovers the exact original. Both modes prove full inverse before exclusive NEW output. Wrong input, altered manifest, duplicate/malformed record boundaries, unexpected target/button data and existing output fail closed. There is no default game path, installation command or overwrite mode.

Only owned message 010008A8 DESC's footer changes. All other records/paths, the spoken prefix, button order, VMAD and targets stay literal; group sizes are adjusted mechanically. No plugin binary, compiled PEX, licensed SDK/assets, voice files or raw native logs are shipped. The source PSC is canonical UTF-8/LF and matches the independently reviewed compiler input after line-ending normalization.

## Composed player-facing hub footer227

The successor227 changes only the existing hub message's unvoiced technical footer to “Ask about a road. You can decide where to travel afterward.” Its spoken question and all four choices are unchanged; no source PEX, audio, quest or artwork changes are added.

Apply the two finite producers in order:

    python tools/RoadsContinuation221/apply_footer221.py --input ORIGINAL_MASTER --output NEW_221_MASTER
    python tools/RoadsHub227/apply_footer227.py --input NEW_221_MASTER --output NEW_COMPOSED_MASTER

The second step accepts only exact F52B7AB214FFAF81A889FB63F08F7A1273BA05C9106494EB48796E0F3F3B4923 and produces exact C715B7C1BD70562A31065E915708CC6B067FC90D7D803806FF4AE3AE4DA008F2. Inverse 227 then inverse 221 recovers the original 37D8 master exactly. Both producers use existing parser, explicit input/manifest/target checks, full inverse proof and exclusive NEW output. No game plugin or compiled script binary is shipped. A local memory-only composition reproduced the reviewed227 candidate byte-for-byte and the complete inverse; the unchanged eight source tests were not rerun for this text/producer composition.

Native run 228 passed the bounded same-conversation menu and settled-footer check. After the real earned report, explicit roads choice and handoff Continue, the four-choice hub and new player-facing footer were readable in the actual capture taken 14.364 seconds after the first visible hub capture. This clears the specific technical-footer presentation hold. It does not identify an encoding/font cause or certify every frame, a leaf/travel choice, walking or new audio quality. The trial closed and restored exact baseline 224. Root subsequently retained the exact two reviewed components in development installation 226; the accepted station addon and all other 70 files stayed unchanged. All 72 product files, six profile files and 555 regular protected files were verified, with QA/startup off and the game closed. The historical 225 first-frame finding below remains unchanged.

## Focused tests and limits

Run `python tools/RoadsContinuation221/test_roads221.py -v` directly. These candidate-specific tests are outside broad papyrus_sim discovery. They execute actual inquiry/voice ownership and cleanup functions with the unchanged MercyBriefing; sound native output and strict eligibility are explicit stubs. Eight tests passed with no skips, including optional sound, actual load-event cleanup, stale/new owners, invalid/deferred answers, briefing refusal and one informational leaf without later-road changes. The exact old source is recovered from the finite inverse edits and pinned as the counterfactual.

Selecting a briefing topic provides information only; it does not accept or start a journey. The existing explicit review-copy Take behavior is unchanged. This does not certify physical walking, audio quality, a universal save/load system or a complete Act One.

Earlier run 225 proved the handoff behavior but was held for final presentation and retention at that point. Its inherited technical footer and garbled ending were captured only in the first fresh menu frame; persistence after text animation was not observed. That historical finding is not proof of a persistent encoding defect. Successor 227's player-facing footer was then verified in the settled 228 frame and retained in 226. This remains a bounded development increment, not a complete finished opening.

## Actual development evidence

![Settled four-choice road-information menu](evidence/road-menu-settled-228.jpg)

Actual game frame from run 228 after earned staged delivery, Ada's account and the report, followed by the real roads and Continue choices in the same conversation. The four-choice information menu and player-facing footer are readable. No information leaf, travel, physical walking or new audio-quality result is certified by this image. The file is copied byte-for-byte from the accepted capture; no rerendering or image manipulation.
