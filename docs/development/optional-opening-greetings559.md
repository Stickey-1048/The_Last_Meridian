# Optional opening greeting recordings

The controller can accompany Nell's unresolved-wagon line and Ada's first greeting with optional recordings from their existing original actors. Text, buttons, rewards and quest progression stay unchanged. This source update does not supply audio binaries, plugin overrides, a complete private build, or an installer. The public builder does not acquire these assets or create the private bindings merely because these properties exist.

## Optional bindings

Configure bindings on the actual world-section `TLM:Act1Walk` owner; retain its existing original-actor aliases and voice identities. Numeric local keys below identify the reviewed development composition, not universal runtime load-order prefixes.

| Property | Local form / value | Caller-provided relative asset |
| --- | --- | --- |
| `NellLiveSound` | `0008CF:TLMCommonwealthOpening141.esp` | `Sound/FX/MeridianRecordings/nell_live460.wav` |
| `RecordedPikeHello` | `0008D0:TLMCommonwealthOpening141.esp` | `Sound/FX/MeridianRecordings/ada_hello554.wav` |
| `RecordedPikeHelloSeconds` | `10.96` | Actual selected greeting duration |

Nell's selected waveform SHA256 is `E33230C080EEE84ABF578693C8078E6B68934D91917FA2A792608645427FB196` (10.56 seconds). Ada's selected unchanged original synthetic greeting is `046EC1A6FECBF8F6F6BA00B1A10BA75071B2396B7DE17E9711C841B07160A229` (10.96 seconds). Both are project-owned optional inputs; no waveform is included here. Ada's separate brake-account recording has different words and must not substitute for her first greeting.

Absent recordings retain the existing text path. Ada also retains it for a duration outside `(0,35]`. Configured playback uses the existing original-actor/current-player, range, combat, scene, menu, load and owned-handle guards. A failed configured Play does not silently turn into a successful voiced interaction. Greeting-only bindings reserve only the correctly bound living original using its existing voice identity. Ada's inquiry-first, Haskell, aftermath and parts-book branches keep their priority; only the final greeting fallback changes. The parts-book branch alone retains its existing Side14 progression. Pritchard's native-Say-first dispatch path is untouched.

## Evidence boundaries

A staged original-Nell actor audition produced accepted digital loopback delivery under its declared words, correlation, timing and full-capture requirements. That is not acting/accent, LIP/native-Say, physical walking, stable footing or full-opening acceptance. Ada's selected preview passed a supplementary blind word comparison with only preregistered numeric-display equivalence (`44s` versus `forty-fours`); its strict raw comparison and earlier Tiny-recognizer differences remain recorded. On development build 555, staged Ada attempt 557/558 selected the correct caption, original actor and sound with a nonnegative Play handle, but digital correlation and intelligibility acceptance failed. That attempt remains a failed digital-delivery result; the handle is not heard-audio proof and no source defect or cause was established. Nell's accepted audition was on the earlier538 composition and is not full-stack acceptance of later builds. No performance is approved merely by its source binding.

A separate staged Ada audition 561/562 on development build 560 used the stock DOBJ-selected `SOMDialogue2D` output link (`000B5183:Fallout4.esm`) on the same sound `0008D0:TLMCommonwealthOpening141.esp`. The original Ada actor remained `000911:TLMWorldSlice.esp`, and the unchanged original001 waveform identified above remained byte-exact. Both capture channels passed the unchanged preregistered reference-correlation and timing requirements and recognized all 25 words under the same numeric-display rule. Owner release, owned engine quit and protected cleanup were recorded separately. This later digital-delivery success does not reinterpret the earlier failure or establish its cause. It does not approve acting/accent, LIP/native-Say, stable footing, physical walking or the full opening.

The focused tests added to `tools/papyrus_sim/test_act1.py` exercise the actual controller and alias-activation path in the existing Person fixture. Synthetic Sound outcomes and role-matched original bindings test source behavior, legacy fallbacks, guard cleanup and branch priority; they do not model game audio, current private-world geometry or native delivery. Run the existing build and test conventions; no additional dependency or workflow is introduced.
