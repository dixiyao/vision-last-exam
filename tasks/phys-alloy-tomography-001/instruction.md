# Reconstruct a two-metal nanocrystal

A proposed configuration of a faceted FePt-like particle was built with a wrong
defect map. Use the twelve simultaneous two-element scans in /workspace/scan00.png
through /workspace/scan11.png to repair /workspace/start.in and audit the resulting
3D network. This is a synthetic, calibrated elemental tomography problem.
Use /workspace/seed.data for the exact candidate sites and their trial states.
No diffusion or relaxation occurs. The particle is isolated.

## Projection model

The Atoms section gives ID, type and x,y,z in angstroms. Divide each coordinate
by 1.925 and round to the nearest integer to obtain X,Y,Z on the half-cell grid.
The positions are exact multiples up to decimal formatting. Type 1 is Fe,
2 is Pt and 3 is a placeholder removed before the dump. Any site can change
type. All candidate positions are present in seed.data, including every hole.

For scans in numerical order the ray slopes (a,b) are

    (0,0) (1,0) (0,1) (1,1) (-1,1) (2,1)
    (1,-2) (-2,-1) (2,-2) (3,1) (-1,3) (-3,2)

These are sheared detector coordinates. Before readout drift a site projects
to column 512 + 9*(X-a*Z), row 512 + 9*(Y-b*Z), counted right and down from
zero. Use all overlapping sites. Red records Fe and blue records Pt. In each
channel start at 9 and add G grey levels per corresponding atom, spread
by a Gaussian of unit peak with sigma 4 pixels in each axis, truncated
to offsets -16..16 inclusive in each axis. Gain G is 10 for scans 00..04,
20 for 05..08, 29 for 09..11. Green is an auxiliary contrast
channel that can be ignored. Independent bounded errors up to 0.85 levels
precede rounding to the nearest integer. There is no clipping in red or blue
on this specimen.

Each row is then shifted horizontally as a whole by an unknown integer from
-12 through 12 with wraparound. The calibration line, set to white at column
24 immediately before shifting, measures that displacement per row. Scans
have independent drift. All images are RGB, eight bits per channel.

## Required model and checks

Return exactly these three keys. For the patch, replace the single line
"# PATCH" in start.in with the proposed commands and use lmp -in start.in
from /workspace to inspect the surviving atoms. Do not alter seed.data.

* "patch" is the minimal list of commands, in any order. Each string is
  literally "set atom <id> type <type>", with single ASCII spaces, a positive
  unpadded decimal ID from seed.data and one digit 1, 2 or 3. No duplicate
  sites, unchanged assignments or other syntax. The verifier interprets
  these commands without executing submitted text.
* "pairs" is an array of three integers giving the counts of unordered
  Fe-Fe, Fe-Pt and Pt-Pt nearest-neighbour pairs, in that order. Neighbours
  differ by a permutation of (±1,±1,0) on the half-cell grid. No wrapping.
* "shells" is an array of 13 integers. Entry k, starting at zero, counts
  vacant sites in the candidate set with exactly k occupied nearest
  neighbours of either species. Exterior points are never counted.

Every site and every audit count must match exactly.

## Submission
Write just one UTF-8 JSON object to /workspace/answer.json (at most 65536 bytes, no BOM).
Use exactly the named keys at every level. Duplicate keys, extra fields, missing fields,
non-finite numbers and booleans are invalid. Integers must use JSON integer notation
without decimal points or exponents. Missing or malformed submissions score 0.
Reward is 1 only if every condition holds, otherwise 0. Work offline.
