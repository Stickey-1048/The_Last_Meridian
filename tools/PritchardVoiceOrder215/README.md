# Pritchard voice assignment before actor exposure

The opening previously called the existing PreservePritchardVoice function after SwitchOn, WaitForPeople and SettleMarshal. SwitchOn enables actors without waiting, so an interaction could reach Pritchard while his intended voice override was still pending. This change moves that same call immediately before SwitchOn, after actor binding and activation configuration.

The assignment function, optional binding behavior, native readback and every interaction/playback safety guard remain unchanged. No new voice, audio clip, forced choice, quest outcome or waiting loop is added. An absent binding keeps the previous behavior; this change does not fabricate a replacement.

## Focused verification

Run `python tools/PritchardVoiceOrder215/test_before_enable.py -v` from any working directory. It extracts the actual Begin, PreservePritchardVoice and SwitchOn functions into the existing interpreter, stubs unrelated startup helpers and intercepts native enable/override calls to record order.

Four cases verify assignment while the original actor is still disabled and before its first modeled enable, the exact old-order counterfactual exposing the previous voice, unchanged absent-binding behavior and second-Begin idempotence. The counterfactual is reconstructed from the one-call source change; no external checkout or private artifact is needed. The four tests passed with no skips. These are source/interpreter checks, not complete startup, real engine timing or audio-quality proof.

## Native gate

Native run 216 received independent acceptance for narrow development retention. Two sequential helper-visible samples identified original Pritchard 910/base 83A, with the intended private B88 voice bound and read back, enabled and loaded. The first native request and talking trace occurred before the opening setup-complete trace. Actual dispatch handover, accepted Ada inquiry, account acknowledgement and completed return report were observed through the reduced staged route. The final B73 acknowledgement was visible; neither button was selected and no new road was requested.

The trial closed and restored baseline 205 exactly: 72 product files, six profile files and 555 regular protected files. Root retained only the reviewed product PEX in development installation 218: all 72 product files were verified, the other 71 files and all six profile files stayed unchanged, and all 555 regular protected files stayed unchanged. QA/startup remained off and the game was closed. This is not physical walking, a full prologue, the rescue route or a complete Act One pass. Added observer reads and startup-order changes mean the result cannot identify the earlier 211 refusal predicate or establish a cure for the unrelated 204 hang. The samples are not atomic engine first-Enable measurements. No output capture, ASR, new hearing/intelligibility, accent or lip-sync approval occurred.

The source is ordinary UTF-8 with LF endings. No compiled script, game plugin, licensed asset, SDK body, private log or machine-specific path is included.

Actual216 final acknowledgment after the earned report (scripted actor staging, not a walking test):

![Completed inquiry acknowledgment](completed-inquiry216.jpg)
