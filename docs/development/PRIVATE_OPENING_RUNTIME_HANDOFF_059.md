# Current private opening: runtime metadata and bounded native evidence (059)

The cloud source snapshot had property bindings but lacked the actual stored
aliases, quest content and message choices. This handoff supplies those owned
records so engineering can build tests against the current opening instead of
the older cloud builders. It does not install anything or declare a game pass.

`runtime.json` extends frozen 048 without modifying it: 110 alias definitions
cover all 103 aliases referenced across 267 properties. Five quests preserve
stored stages, objectives and flags. The packet includes all 69 directly bound
messages with ordered choices, 11 initial globals, 11 placed actors, seven
owned NPC bases, the actual INFO parent-topic group, and 11 stock link kinds
read from record headers only. All three installed plugin fingerprints are
retained. No stock assets, payloads, vendor SDK, audio or saves are distributed.

Stored aliases do not establish live fills. Current world/legacy wrapper quests
have no stored stages/objectives; prologue has three objectives and no stages.
MQ01 has 20 stages/two objectives; SQ01 has 17/two. Stored stage fragment lists
are empty. All five store flags 1280, without StartGameEnabled. Do not invent
callbacks, runtime state or template inheritance to make a fixture advance.

`native-evidence.json` preserves 17 narrowly bounded observations, source hashes
and primary line anchors. Actual 029 speech-control, tracking and Ada sound
requests remain distinct from historical 017 waveform/ASR results. GetRace is
explicitly unobserved. Historical speech-band presence passed; full-band and
strict exact-word ASR failed. Walking and ordinary reticle pickup were not
verified. The register supplies no invented native return values or audio.

Independent review checked the selected raw owned records and header-only
stock kinds, every evidence row, and the original audio threshold source.
`provenance.json` pins the canonical LF files, preserving original raw export
hashes and lengths separately. Conversion changes line endings only. The Git
attributes keep canonical bytes stable in Windows checkouts.

Next engineering step: validate and join this packet to the existing graph by
quest FormKey plus full script identity, preserve legacy/current distinctions,
then implement only evidence-supported fixture behavior in a separately
reviewed change. This metadata publication does not itself change the stand-in,
CI, current gameplay, recordings, profiles, mods or saves. Native unknowns must
remain explicit, including unobserved race and live alias state.


## Separate new native state observation061

`native-state061.json` records one new read-only original-Dunmore query at
22:56:38 on December4,2026 (raw local log time). Actual returned Race is the
official Human identifier, sit state is0, unconscious isfalse, and the running
world quest's alias12 matches the same original actor. The sequential reads
span .964001seconds. Source log hash and exact three selected TLM-owned lines
are retained. Probe/package and native result were independently reviewed.

This fills a new context-specific evidence gap without editing historical
029/055's unobserved race value. It does not establish arbitrary actor race
inheritance, engine timing, player input or audible speech. The disposable game
was closed without saving, private profile restored exactly and QA/hook
disabled; 69 product files and555 regular files remained unchanged.
