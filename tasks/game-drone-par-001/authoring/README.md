# Beat par from a moving-gate survey

Data contributor: Dixi Yao

D08 Games & Magic, III. Super-Decoding. The hidden state is a time-varying race course. The solver must infer it from a moving camera and return feasible controls under rate limits, coupling visual inversion to planning.

## Solvability Reason

In every 32-frame shot, the three partially visible cyan rims have distinct projected radii and share a calibrated moving camera. Undo camera translation and fit the permitted periodic tracks to the arc centres, then use the resulting gate locations to constrain a flight trajectory. Even at 56 m, half-pixel rounding is only 31.25 mm per axis compared with the 125 mm motion grid, and the pixel solver recovered every crossing centre exactly on the supplied file. Controls can differ, but exact interpolated replay gives one pass or fail result per submission.

## Ground truth and scope

Original controlled simulation by Dixi Yao. The frozen gate parameters precede rendering. The referee interpolates the track and vehicle using integer arithmetic. The 87-second benchmark borrows the reported Leonida RC Raceway par time from GTA VI. Geometry, gates and controls are original.

The challenge is based on the GTA VI Top Fun time trial concept. The 87 s
threshold is the reported Leonida RC Raceway time at Watson Bay, as listed
by [Heist Lounge](https://heistlounge.com/guides/gta-6-drone-races-locations-par-times)
and [TimeSaver](https://timesaver.gg/blog/gta-6-drone-races).
[Gameplay reference](https://www.youtube.com/watch?v=rm4hMPrkiGQ).
This straight course with moving rings, point-mass dynamics, actuator bounds
and clock is independent of the commercial game. Winning here says nothing
about transferring a control file to a console.

The scout's overdetermined two-cycle sweep lets a robust fit discard partially
occluded observations. At full throttle the time budget leaves little slack.
The reference finds the arc centres with circular correlation, takes the
median absolute residual per allowed trajectory, and uses linear programming
to bound acceleration. In a comparison against the simulation record, all
84 coordinate values at the reference crossing times agreed. The largest
radial offset was 268.71 mm or less, below the 500 mm clearance. That
clearance is the physical allowance for a 0.5 m effective rotor radius in
a 1 m opening. The point-mass integrator and linear interpolation are the
defined race physics. The validator uses squared integer distances.

For a blind fixed route, even clearing the first gate has low probability.
Its baseline is uniform on 47 by 31 grid sites before the feasibility filter.
For any phase, at least 43 by 31 baseline pairs remain possible. For each fixed phase
the admissible points within four grid units occupy at most nine integer
rows. If nine rows occur, both outside rows lie exactly at distance four
and contain at most one point each, so the total is at most 65.
If eight or fewer occur, at most one row can contain nine points and
the other seven each contain at most eight, again at most 65.
Thus even the first gate bounds blind success by 65/(43*31) < 5%.
Straight flight without transverse input failed on this instance.

## Reproduction

Run `python authoring/generate.py` from a disposable task checkout with the
Dockerfile dependencies installed. It regenerates assets and ground truth.
The simulation is seeded. Encoded media bytes can vary with library versions.
For a pixel-only solution, use `solution/solve.sh` in the task environment.

Validated with the repository validator and Harbor 0.31.0 on Linux Docker.
The oracle earned 1, nop earned 0 and the strict verifier robustness probes
passed. Eleven additional invalid or blind submissions scored zero.
Input size is 1,888,945 bytes.

## Frontier model self-evaluation

GPT-6.3 Astra (medium) scored 1 in a single-pass code-generation test.
Web search was disabled (`web_search = 0`). The inference client was online.
The generated Python program ran offline in the task Docker image with
`--network none`, 4 CPUs, 8 GiB RAM and a 120 s timeout. The model saw frames 0, 5, 9, 15, 28, 48, 61 and 80. Its code processed the entire MP4.
The model received the full problem statement, filenames and public inputs
only. There was no verifier feedback or repair loop. This is a limited
self-test, not a full Harbor model leaderboard run. The model detected the projected rings and solved the constrained route. Its 84-second control sequence passed replay. This is a constructive demonstration of recoverability under occlusion.
One pass establishes neither a human baseline nor general model saturation.

Model program SHA-256: `37ee2533f77e7c16fabb4a74f74cc1515d94216fb89a5005ca329ed17c13d068`

## AI disclosure

Dixi Yao proposed the task direction. OpenAI Codex assisted with simulation,
implementation, documentation and checks. A separate blind Codex session
produced the evaluated program.
