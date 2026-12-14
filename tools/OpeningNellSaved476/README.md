# Nell's saved-wagon recording and activation setup

This source-only component adds a recording to Nell's first saved-wagon reply and reserves that original actor for her custom dialogue. It preserves the thirty-cap offer, three choices and existing later conversations.

Normal `Begin` calls the road voice setup, which calls `ConfigureNellActivation` before enabling the actors. That method checks the configured recording, private voice type and original living Nell, blocks default activation while retaining the activation prompt and script event, and assigns the private female voice type. Other actors and voice families retain their existing behavior. Nell's busy-state diagnostics are sequential observations, not an atomic cause determination.

The recorded initial answer requires a valid handle and current ownership. If the recording or original-Nell reference is absent, the legacy caption path remains. Reservation additionally requires the private voice type; a missing voice-type binding does not itself select the caption fallback. The later “Who hit you?” and offer sequence is unchanged; this is not a general cancellation repair. It uses actor-emitted FX with the existing message box, not native Say/LIP dialogue.

## Local inputs

The recipe requires caller-supplied files with these exact SHA256 values:

| Input | SHA256 |
| --- | --- |
| Development470 addon | `9072D07BDFF385D81272C0D47C3A8A70C7544391C4E0D89288ABC0BD8D9B72EB` |
| Main plugin | `C715B7C1BD70562A31065E915708CC6B067FC90D7D803806FF4AE3AE4DA008F2` |
| World plugin | `E2D994DE1FACDAB92A1A64BA89296EC24831E19C1FA78BE4D2F7B57F2D357423` |
| Observed SDK482 controller | `253779F63017AA1FD8EF393724C7C87C3231EA0EB75AF5E58A6F75DF8F09AADA` |
| NellSaved472 recording | `F44982AA9AFF625646AEECBABF88DA3F7AFA0804805A8DF4D941779BAFB08731` |

The recording is hash-pinned and technically reviewed; acting and native playback are not approved. A fresh compiler invocation is not assumed to reproduce the observed PEX bytes.

Supply the existing public `tools/OpeningDispatch277/plugin_bytes.py` explicitly. Its bytes are checked before import: only LF `7B8B8AB05E596F3C8108B64A68B0428CDEAA6731EA4BC3FBCE782C627C19E094` or CRLF `85D57F27F0CCBAC73CE1A6F7714BA5A37A8D82C0A71A57DBD335F7702050635C` is accepted.

## Use

Create an empty local output directory and use new filenames:

```text
python -O tools/OpeningNellSaved476/nell476.py forward --parser tools/OpeningDispatch277/plugin_bytes.py --input local/parent470.esp --main local/TheLastMeridian.esp --world local/TLMWorldSlice.esp --pex local/Act1Walk482.pex --wav local/nell_saved472.wav --output local/composite482.esp
python -O tools/OpeningNellSaved476/nell476.py inverse --parser tools/OpeningDispatch277/plugin_bytes.py --input local/composite482.esp --output local/recovered470.esp
```

Forward output is exactly `9112253F12BEE6C2A625609341ABF1E748BF9D4CC5548DED4CA5150B062F28F8`. The recipe adds sound C0, private female voice type C1 with default dialogue disabled, and three controller properties. The next local ID is C2; retired BF remains unused. All unrelated records, the outcome-safe caption and recording remain unchanged.

Inverse restores the entire 9072 development470 parent. It does not restore the intermediate 21A2 addon used by the separate incremental private482 recipe.

Only the addon output is written. PEX and WAV are validated inputs. No audio, binaries, game assets, SDK, private paths or logs are distributed. Nothing is downloaded, generated, installed or launched; this component does not reconstruct the full game stack.

## Validation and remaining limits

Six optimized CLI cases passed: forward, full inverse, wrong parent, wrong controller, wrong WAV and occupied output. Ten portable behavioral tests passed. The seven earlier methods remain unchanged; three test reservation, foreign/dead rejection and absent bindings. Omitting the production setup call caused the intended negative failure. The test runner's registration is unchanged from the prior PR62 head; historical mappings, skips and workflows are untouched. The predicted 1,304-test count requires a new CI result.

The earlier staged native480 test obtained a playback handle, then encountered a native scene/talking/dialogue refusal. No choice or reward receipt was obtained. The specific cause was not individually measured, so default-dialogue competition remains a hypothesis. A follow-up must call the production Nell setup method before activation, rather than manually quieting her in the test.

NellSaved472 retains the original Nell anchor and contains 9.36 seconds of mono 24 kHz PCM16 audio. Its strict blind transcript flag remains false for “30” versus “thirty”; no result was reclassified. Native playback, acting, old-save hydration and the complete opening remain unverified. The earlier green CI165 run does not clear this corrected source or the failed native component.
