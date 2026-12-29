# Find buried via defects and choose three repairs

A two-metal test coupon has a faulty power distribution grid. Reverse-engineer
both layers from surface scans, infer the invisible vertical conductances from
voltage-contrast images, and select exactly three repairs under a power-loss
objective. The model is linear DC. The images are simulated.

## Surface metrology

/workspace/upper.png and /workspace/lower.png are 8-bit greyscale plan views.
Each layer has a 24 by 24 grid of pads. Pad (r,c) is at column 20+40c,
row 20+40r pixels, from the top left, zero based. Its shared ID is 24r+c.
Every horizontally or vertically adjacent pair on a layer is joined by one
trace. Measure the bright metal across the middle of each span. Nominal
widths 5, 9 and 13 px mean conductances 0.5, 1 and 2 siemens respectively.
Use the nearest nominal width. Edge roughness and lighting vary. At the
centre cross-section the contiguous metal above grey level 125 containing
the trace centre has a width within 1 pixel of nominal. No lateral wraps.

There is a buried via at every pad pair connecting like IDs. Its conductance
is 1 S (good), 0.25 S (weak) or 0 S (open). Surface appearance carries no
information about this state. Each upper pad with both r and c divisible
by 3 also connects to the ideal zero-drop source through 4 S.

## Two tests

All upper nodes have zero load. For test t=0 or 1 the lower node load in mA is

    I0 = 1 + ((7*r + 11*c + r*c) mod 9)/8
    I1 = 1 + ((13*r + 5*c + 3*r*c) mod 11)/8 + 2*[r>=14 and c<11]

where the bracket is one if true, zero otherwise. In positive millivolt
drop coordinates D, each node satisfies

    load = sum(g_ij * (D_i - D_j)) + g_source * D_i

over the lateral traces and its via. Source conductance is zero unless
specified above. Use both load cases on the same manufactured grid.

The four single-channel 16-bit images /workspace/u0.png, /workspace/l0.png,
/workspace/u1.png, /workspace/l1.png record upper (u) or lower (l) for
each test. Each uses an independent unknown rotation by a multiple of
90 degrees, without reflection. Before rotation, the signal is

    300 + 800 * sum_i D_i * exp(-(dx_i²+dy_i²)/(2*17²))

where offsets are in pixels from the same pad centres as in the surface
views. Omit a contribution if either absolute offset exceeds 95 pixels.
There is no clipping. A sensor error bounded by 0.20 counts precedes
rounding to nearest integer. Corner marks at (column,row) (5,5), (954,5),
(954,954), (5,954) are 5 by 5 squares centred on those positions with
exact values 60000, 61000, 62000, 63000 respectively before rotation.
They replace those pixels only.

## Redesign and scoring

A repair restores one defective via to 1 S. Keep all other conductances.
Find three distinct defective IDs minimizing total source-plus-grid
dissipation over both tests, equivalently the sum over both tests and
all lower nodes of I*D (microwatts) after solving again. Use the exact
network, without rounding the readings into the final objective. If tied,
use the lexicographically smallest sorted triple. For each repaired-grid
test also locate the lower pad with greatest D, breaking ties by smaller ID.

Return exactly four keys. "open" and "weak" are ascending arrays of all
respective original defective IDs. "repair" is the ascending optimal triple.
"worst" is the two worst lower pad IDs in test order after repair. All entries
are integers in 0..575. Every array and its ordering must be exact.

## Submission
Write just one UTF-8 JSON object to /workspace/answer.json (at most 65536 bytes, no BOM).
Use exactly the named keys at every level. Duplicate keys, extra fields, missing fields,
non-finite numbers and booleans are invalid. Integers must use JSON integer notation
without decimal points or exponents. Missing or malformed submissions score 0.
Reward is 1 only if every condition holds, otherwise 0. Work offline.
