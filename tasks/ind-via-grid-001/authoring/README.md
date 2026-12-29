# Find buried via defects and minimize DC power loss

Data contributor: Dixi Yao

[AI usage disclosure](AI_DISCLOSURE.md) · [Astra trial](astra63_running_log/README.md)

## Positioning

D04 Industrial Engineering, III. Super-Decoding. Width metrology determines lateral conductance, while buried failures require voltage inversion and a power-grid solve. The task ends with a constrained circuit redesign across two load cases.

## Solvability Reason

Measure each trace at the span midpoint and use the four corner marks to undo independent image rotations. Invert the separable voltage blur and compare lower-node current balance across both tests for each of the three possible via conductances. The smallest observed separation between the best and next residual exceeds 0.45 mA, far beyond the sensor error bound. Exhaustive three-repair scoring gives a unique winner by over 5.61 microwatts, and both worst-pad voltage margins exceed 0.27 mV.

## Ground truth and scope

The generator records the fabricated trace widths and buried conductance classes before the images exist. It solves both DC systems and checks the top two three-via designs by independent full refactorization. The solver receives images alone.

The circuit model follows the static nodal analysis used in [OpenROAD
power-grid analysis](https://openroad.readthedocs.io/en/latest/main/openroad/psm/README.html).
The coupon, imaging model and load cases are synthetic. The test focuses
on identifying buried faults from two fields and repairing a single grid
for both conditions. It is not a foundry sign-off simulation.

At a trace midpoint the three width intervals are disjoint. At node
centres the voltage blur K has off-diagonal absolute row sum below 0.126.
Noise and rounding give a voltage error at most
0.70/(800*(1-0.126)^2) < 0.00115 mV. With at most four 2 S traces
and a 1 S via the two-test residual perturbation is bounded by
sqrt(2)*18*0.00115 < 0.030 mA. The inverse therefore classifies every via
unambiguously. The solver applies a rank-three update over 24,804 triples
and checks worst nodes on the repaired grid. Even knowing the defect
set, selecting which 24 of 54 are open has blind chance 1/binom(54,24).

## Reproduction

Use the task image dependencies. Run `python authoring/generate.py`
from a disposable copy of the task tree to regenerate the inputs and
reference record. The generation script overwrites those files. The
published PNGs are the evaluation inputs. Run the oracle and nop agents
using Harbor 0.31.0. The recorded static checks and verifier robustness
tests passed, with oracle 1 and nop 0.

## Frontier model self-evaluation

GPT-6.3 Astra (medium), one blind code-generation response, reward 1. Web search was disabled (web_search = 0). Inference was online. The program ran on the complete inputs in the task container without network access, with 4 CPUs, 8 GiB and 120 seconds. The program inferred the lateral mesh and vertical conductances and used low-rank circuit updates. Both defect classes, the global repair choice and the two worst pads matched. Trace segmentation on its own gives no buried via state. This is a limited self-test. Difficulty relative to trained humans and model saturation remain unmeasured.

See [the sanitized CLI transcript](astra63_running_log/transcript.txt)
and [the offline verifier result](astra63_running_log/report.json).
