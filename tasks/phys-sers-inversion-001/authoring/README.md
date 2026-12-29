# Invert a coupled SERS array and optimize a held-out readout

Data contributor: Dixi Yao

[AI usage disclosure](AI_DISCLOSURE.md) · [Astra trial](astra63_running_log/README.md)

## Positioning

D01 Physical Sciences, III. Super-Decoding. Spatial deblurring alone leaves two unresolved resonances in every cell. Their optical response has to predict an analyzer setting at an unobserved excitation frequency.

## Solvability Reason

Subtract the dark field and invert the sampled Gaussian in each of the twelve polarization and band combinations. Compare each recovered 12-vector with all 7,200 discrete coupled-mode responses. The worst-case error radius is below 0.00415 in Euclidean norm, while the smallest observed distance to any runner-up exceeds 0.01368. The unique map yields the held-out objective with a best-versus-second margin above 0.0173.

## Ground truth and scope

A seeded fabrication table is fixed before optical simulation. The generator solves complex linear systems for each excitation and Stokes channel and computes the held-out objective from the recorded parameters. The independent pixel solver uses explicit two-by-two determinants.

For the physical motivation see [Le Ru et al., experimental polarization
effects in SERS](https://pubs.acs.org/jpccck/article/112/22/8117/1616145/Experimental-Verification-of-the-SERS).
The two damped, coupled oscillators retain the pump and Stokes response
separately. The optical constants, reporters and blur are controlled model
choices. This is a reduced spectral experiment with no claim of quantitative
agreement with a particular material or full-wave field solver.

At the centre samples let K be the stated 20 by 20 Gaussian matrix.
Each channel has error bounded by 1.9 times the square of the absolute
row-sum norm of inverse K divided by 5200. Multiplication by sqrt(12)
bounds the vector error. The reference prints the largest nearest
distance (0.001154 or less) and smallest second distance. Even the
closest alternative is excluded by the deterministic noise bound.
The 400 independent rows give a uniform blind map probability of
7200 raised to the power -400. The held-out choice is evaluated on
the reconstructed optical model before imaging.

## Reproduction

Use the task image dependencies. Run `python authoring/generate.py`
from a disposable copy of the task tree to regenerate the inputs and
reference record. The generation script overwrites those files. The
published PNGs are the evaluation inputs. Run the oracle and nop agents
using Harbor 0.31.0. The recorded static checks and verifier robustness
tests passed, with oracle 1 and nop 0.

## Frontier model self-evaluation

GPT-6.3 Astra (medium), one blind code-generation response, reward 1. Web search was disabled (web_search = 0). Inference was online. The program ran on the complete inputs in the task container without network access, with 4 CPUs, 8 GiB and 120 seconds. The program fit the image formation operator and compared joint optical responses across bands. It decoded all 400 cells and chose the optimum. Isolated maxima cannot identify the two co-located reporters or the held-out analyzer. This is a limited self-test. Difficulty relative to trained humans and model saturation remain unmeasured.

See [the sanitized CLI transcript](astra63_running_log/transcript.txt)
and [the offline verifier result](astra63_running_log/report.json).
