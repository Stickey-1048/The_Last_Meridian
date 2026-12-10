# Owen Pritchard voice auditions - batch 649

**Preview only: uninstalled, not heard, not native approved. This is not a playable demo, game-test pass or integration approval.** These are two original synthetic recordings for existing first-opening captions. They do not change the story, current voice routes or quest stages.

| Preview | Exact spoken text | Source MESG | Technical lexical result |
|---|---|---|---|
| [No-dispatch greeting](pritchard_nocase649.wav), 7.36s | Gantt's train never reached us. I need his dispatch, not another guess about the wreck. Did you find his case? | TheLastMeridian.esp:00085A; identical caption 00085B | **HOLD:** one strict spelling mismatch, Gant's versus Gantt's; no name waiver |
| [Ledger report](pritchard_ledger_report649.wav), 5.04s | Show me. I'll take copies and send word up the line. | TheLastMeridian.esp:00085F | All 11 normalized words match; not a prosody/acting approval |

The source captions were audited in private Development636. Their inspected form IDs and complete captions are recorded in [manifest.json](manifest.json) as provenance, not portable runtime bindings. Only the speaker prefix and outer quotation markup were removed for speech; no words were rewritten.

The two WAVs are byte-identical copies of batch 649: mono 24kHz, 16-bit PCM, with one take per line and fixed seeds 64901/64902. They use the same project-owned original synthetic Owen reference and the existing local Qwen/Qwen3-TTS-12Hz-0.6B-Base revision 5d83992436eae1d760afd27aff78a71d676296fc. No real-person voice reference was used. The manifest records the anchor/prompt hashes, generation parameters, PCM hashes and independent technical-review hash. It contains no reference audio or model weights.

Independent source/PCM checks passed. One unprompted local Whisper-tiny.en pass per clip produced mixed lexical evidence: the greeting differs only in the name's spelling, which does not establish a spoken pronunciation defect; the ledger words match despite a question mark in its transcript. No reroll, name normalization or threshold change was made. Same-anchor provenance and automated text matching do not certify perceived voice consistency, Appalachian accent, grizzled acting, intelligibility, lips or native playback. Pritchard test 568's earlier audio-quality HOLD is unchanged.

These files are for audition through the links above, **not installation**. No FUZ/LIP, game plugin, compiled script, Bethesda asset, machine inventory, secret, model or engine code is included. Conversion, speaker routing and native testing remain separate future work; no game/Papyrus test was run for this publication.

Publication checklist: preserve the two WAV hashes; keep the strict greeting HOLD visible; change no narrative or gameplay files. To roll back this documentation-only publication, remove this folder and its scoped attributes entries. This does not install or uninstall anything in a game.
