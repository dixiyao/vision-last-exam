# Audit two occluded convoy playthroughs

Data contributor: Dixi Yao

D08 Games & Magic, II. Hyper-Capacity. Two runs of the same missions separate required objectives from discretionary actions. A correct audit needs 640 vehicle transitions through covered junctions as well as the two player histories.

## Solvability Reason

At local frame 4 the staggered light columns identify entrances and each candidate exit shifts the light by 5.2 pixels vertically. Same-column entrances are separated by at least five rows, so even opposing extremes leave a minimum 5.2-pixel centre separation before rounding. This fixes each bijection through the blind span, and composing the bijections identifies the player at the exit badges in frames 18–24. The badge and action jointly determine the event and the clamped score fixes the entire profile history.

## Ground truth and scope

Original controlled simulation by Dixi Yao. The generator logs vehicle identities, routing and encounter outcomes before rendering. The two fictional play styles are based on GTA VI gameplay concepts. The event weights and thresholds are explicit benchmark conventions.

The two contrasting policies are based on GTA VI's criminal-profile concept.
[Background](https://www.powerpyx.com/gta-6-criminal-profile-explained/).
Reference material for human review includes
[a pacifist challenge edit](https://www.youtube.com/watch?v=Bq_J5gnyNe8&t=103s),
[an aggressive Lab Fees episode](https://www.youtube.com/watch?v=RvyYXPqRNws)
and [a longer story walkthrough](https://www.youtube.com/watch?v=idcMokCM7ng).
These sources do not establish a verified pair of complete opposite-policy
runs. No source frames or labels were copied. Only the simulated avatar is
scored. No conclusions about a human player or proprietary scoring are implied.

The overlay represents a game replay with independent grade-separated ramps.
Each round draws a uniform permutation. Both players share the mandatory
mission schedule. The generator swaps a token of the chosen class into the
player's exit, preserving identical action histograms in every mission.
This prevents classification from counting symbols. Swapping the complete
runs, guessing identity order and submitting only one style all fail.
Without pixels even one final order is a uniform permutation of 20 vehicles,
giving at most 1/20! chance before the event audit.

The 4-frame displacement resolves a ramp without seeing the crossover.
For two different entrances in the same light column the minimum separation
in row units is 0.8*5 - 0.2*19 = 0.2. Adjacent candidate exits for a given
entrance are likewise 0.2 rows apart. Rounding of at most half a pixel leaves
the three-pixel light distinguishable. The reference checks every recovered
permutation and both event histories against the logged run.

## Reproduction

Run `python authoring/generate.py` from a disposable task checkout with the
Dockerfile dependencies installed. It regenerates assets and ground truth.
The simulation is seeded. Encoded media bytes can vary with library versions.
For a pixel-only solution, use `solution/solve.sh` in the task environment.

Validated with the repository validator and Harbor 0.31.0 on Linux Docker.
The oracle earned 1, nop earned 0 and the strict verifier robustness probes
passed. Eleven additional invalid or blind submissions scored zero.
Input size is 1,279,924 bytes.

## Frontier model self-evaluation

GPT-6.3 Astra (medium) scored 1 in a single-pass code-generation test.
Web search was disabled (`web_search = 0`). The inference client was online.
The generated Python program ran offline in the task Docker image with
`--network none`, 4 CPUs, 8 GiB RAM and a 120 s timeout. The model saw frames 0, 5, 9, 15, 28, 48, 61 and 80. Its code processed the entire MP4.
The model received the full problem statement, filenames and public inputs
only. There was no verifier feedback or repair loop. This is a limited
self-test, not a full Harbor model leaderboard run. The model matched light observations to candidate ramps with a linear assignment solver, clustered the two symbol types and composed the permutations. It recovered both complete audits.
One pass establishes neither a human baseline nor general model saturation.

Model program SHA-256: `f47bdc0358868e8589363c061b10395fb3ec529394622a1df7d22b6e7fb422cc`

## AI disclosure

Dixi Yao proposed the task direction. OpenAI Codex assisted with simulation,
implementation, documentation and checks. A separate blind Codex session
produced the evaluated program.
