# Reconstruct and repair a chemically disordered alloy

Data contributor: Dixi Yao

[AI usage disclosure](AI_DISCLOSURE.md) · [Astra trial](astra63_running_log/README.md)

## Positioning

D01 Physical Sciences, III. Super-Decoding. Distorted elemental projections of differently ordered grains require ternary atomic reconstruction, a LAMMPS edit script and a nearest-neighbour audit. The earlier vacancy prototype used a single on-grid binary occupancy field. Treat these as alternative contributions for review.

## Solvability Reason

In each of 12 RGB scans the white calibration rail recovers line drift and the red and blue samples at projected lattice centres encode Fe and Pt counts. Undo the tridiagonal blur on both axes, round only after inversion, and subtract both counts from the candidate ray size to obtain vacancies. Worst-case recovered count error is below 0.20 atoms, and repeated zero-or-full quota deductions resolve every site without branching. Comparing with the input fixes the minimal LAMMPS patch, and the half-cell displacement rule fixes the bond and coordination counts.

## Ground truth and scope

Two serial LAMMPS dumps record the starter and target species on 7,911 possible FCC sites. The generator projects the verified target and counts bonds by explicit neighbour offsets. The reference reads only the scans and candidate data and uses an independent spatial tree to audit the result.

The physical motivation is atomic tomography of chemically ordered
nanoparticles, as in [Yang et al., Nature (2017)](https://www.nature.com/articles/nature21042).
This benchmark uses a synthetic FCC support and a calibrated two-channel
parallel projection. LAMMPS implements the geometry and species changes.
No empirical interatomic potential, thermal relaxation or experimental
microscope data are claimed. The grain directions set local ordering.
The model permits antisite substitutions and surface as well as interior
vacancies. The hidden error locations are a uniform subset of 1,350 sites,
so even guessing only that subset has probability 1/binom(7911,1350).

The detector kernel sampled at 9-pixel pitch has off-diagonal weight
h = exp(-81/32). Its finite support removes all farther terms. The
two-axis inverse error is bounded by 1.35/(10*(1-2h)^2), below 0.20.
The oracle checks each integer ray total after propagation. Every quota
deduction is forced under the current feasible labels. No undetermined
site remains. The ordering of non-redundant commands is irrelevant.

For an independent physical replay run
`python authoring/replay_lammps.py` with serial lmp on PATH from the
task directory. It validates the logged patch against the simulator
record before building a fresh LAMMPS input.

## Reproduction

Use the task image dependencies. Run `python authoring/generate.py`
from a disposable copy of the task tree to regenerate the inputs and
reference record. The generation script overwrites those files. The
published PNGs are the evaluation inputs. Run the oracle and nop agents
using Harbor 0.31.0. The recorded static checks and verifier robustness
tests passed, with oracle 1 and nop 0.

## Frontier model self-evaluation

GPT-6.3 Astra (medium), one blind code-generation response, reward 1. Web search was disabled (web_search = 0). Inference was online. The program ran on the complete inputs in the task container without network access, with 4 CPUs, 8 GiB and 120 seconds. The program extracted the drift rail and used banded inversion and species constraints. All 1,350 edits and both structural audits matched. This is evidence of an end-to-end reconstruction. A single isolated view still merges many incompatible chemical configurations. This is a limited self-test. Difficulty relative to trained humans and model saturation remain unmeasured.

See [the sanitized CLI transcript](astra63_running_log/transcript.txt)
and [the offline verifier result](astra63_running_log/report.json).
