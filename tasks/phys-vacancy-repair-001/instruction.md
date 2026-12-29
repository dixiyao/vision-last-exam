# Repair the crystal before simulation

The trial build in /workspace/start.in has misplaced vacancies. Recover the target
from /workspace/view0.png through /workspace/view6.png and supply a minimal patch
for the marked line. Use a single process of LAMMPS (lmp -in start.in). You can
render or project the resulting sites to check your edits. Only the initial
geometry matters. No relaxation or energy minimization is part of this test.

## Specimen and calibration

There are 24³ possible sites with integer x,y,z in 0..23, in reduced length units.
The input creates sites in ascending ID, id = 1+x+24*y+576*z. A type 1 atom is
present and a type 2 placeholder is deleted at the end. Initially all are type
1 before the explicit assignments in start.in. The script writes the surviving
atoms to sites.dump. The input is a proposed build, not a constraint on the
locations or number of target vacancies.

Each monochrome image is a calibrated parallel projection. The seven ray slopes
(a,b) in file order are (0,0), (1,0), (0,1), (-1,0), (0,-1), (1,1), (-1,1).
Site coordinates project to pixel column and row (right, down)

    u = 256 + 10*((x-11.5) - a*(z-11.5))
    v = 256 + 10*((y-11.5) - b*(z-11.5))

On the integer pixel grid start at 12 grey levels. Add 8 per occupied site
at its projected pixel, spread by a Gaussian of unit **peak**, sigma 4 pixels
in each direction, truncated outside the inclusive square of offsets -15..15
in both axes. Contributions add linearly. Independent sensor noise of magnitude
at most 0.8 grey levels is added before nearest-integer quantization to 8 bits.
At projected centres the total measurement error is at most 1.3 grey levels.
Absence of a site subtracts one contribution across all views.

## Patch format and quality standard

Use the sole key "patch" containing an array of strings. Each string must be
one literal LAMMPS command of the form "set atom <id> type <type>" with single
ASCII spaces, an unpadded decimal id from 1 through 13824, and type 1 or 2.
Replace the line "# PATCH" with those commands, one per line, in any order.
No other commands, blank lines, duplicate sites or redundant changes are allowed.
The verifier applies this restricted language directly. Every final site must
match the target occupancy exactly. There is no partial credit or tolerance for
displaced atoms.

## Submission
Write just one UTF-8 JSON object to /workspace/answer.json (at most 65536 bytes, no BOM).
Use exactly the named keys at every level. Duplicate keys, extra fields, missing fields,
non-finite numbers and booleans are invalid. Integers must use JSON integer notation
without decimal points or exponents. Missing or malformed submissions score 0.
Reward is 1 only if every condition holds, otherwise 0. Work offline.
