# Repair a LAMMPS crystal from noisy projections

Data contributor: Dixi Yao

D01 Physical Sciences, III. Super-Decoding. This is a discrete tomography and model-repair task. Overlapping intensities across seven projections must produce a minimal executable LAMMPS patch, with each of 13,824 sites checked.

## Solvability Reason

Sample each image at the calibrated projected site centres and invert the separable three-tap blur along rows and columns. Even worst-case noise plus quantization gives less than 0.20 atoms of error per recovered line sum, so nearest-integer counts are unique. Whenever a ray has zero residual or all remaining positions occupied, its unsolved sites are forced, and propagation resolves every site on these images. Comparing this unique volume with the starter produces one minimal edit set up to line order.

## Ground truth and scope

Original controlled scientific simulation by Dixi Yao. Ground truth comes from two serial LAMMPS dumps of an ideal simple-cubic specimen before and after defect placement. Images are generated from the target dump. A separate replay compares all patched IDs and coordinates.

This is an idealized parallel-beam occupancy experiment at fixed lattice
positions. It models linear projected mass with a separable spot response,
without claiming an experimental microscope recording. The initial geometry
comes from the serial LAMMPS simple-cubic lattice. A second population sets
the reference vacancies, and each column integrates the retained sites only.
The type changes take effect before the script deletes placeholders.
No submitted script is executed by the scoring process.

At ten-pixel spacing the adjacent coefficient is h = exp(-100/32).
The truncation excludes farther neighbours at sampled centres. Each
one-dimensional inverse has infinity norm at most 1/(1-2h) by strict
diagonal dominance. Thus the two-dimensional error is bounded by
1.3/(8*(1-2h)^2) < 0.20 atoms. No intensity clips in generation.
The oracle asserts every unresolved-site pass makes progress until the
volume is complete, and reprojects all rays to verify the recovered counts.
Each forced move holds for every feasible volume, certifying uniqueness.
The target mask is uniformly drawn without replacement. Even given the
starter, guessing the set of its 215 restored sites among 525 holes has
probability 1/binom(525,215) before considering new holes. An empty patch fails.

To verify the repaired geometry independently, run the oracle and then
`python authoring/verify_lmp.py /workspace/answer.json` from the task folder
with serial lmp on PATH. Both the unchanged starter and the patched structure
were replayed in the task image. Every surviving site and its coordinate
matched the reference. Generation used LAMMPS 22 Jul 2025 Update 4.

## Reproduction

Run `python authoring/generate.py` from a disposable task checkout with the
Dockerfile dependencies installed. It regenerates assets and ground truth.
The simulation is seeded. Encoded media bytes can vary with library versions.
For a pixel-only solution, use `solution/solve.sh` in the task environment.

Validated with the repository validator and Harbor 0.31.0 on Linux Docker.
The oracle earned 1, nop earned 0 and the strict verifier robustness probes
passed. Eleven additional invalid or blind submissions scored zero.
Input size is 685,543 bytes.

## Frontier model self-evaluation

GPT-6.3 Astra (medium) scored 1 in a single-pass code-generation test.
Web search was disabled (`web_search = 0`). The inference client was online.
The generated Python program ran offline in the task Docker image with
`--network none`, 4 CPUs, 8 GiB RAM and a 120 s timeout. The model received all seven PNGs and the starter.
The model received the full problem statement, filenames and public inputs
only. There was no verifier feedback or repair loop. This is a limited
self-test, not a full Harbor model leaderboard run. The model inverted the projection blur and reconstructed a binary volume. All 500 edits matched. The important constraint is consistency across entire rays, which a single projection cannot supply.
One pass establishes neither a human baseline nor general model saturation.

Model program SHA-256: `e83bdef2ec5d154ef203c943894bd34131622c817f9c79f5ccb0af58264b5c8e`

## AI disclosure

Dixi Yao proposed the task direction. OpenAI Codex assisted with simulation,
implementation, documentation and checks. A separate blind Codex session
produced the evaluated program.
