# Two runs through the interchange

/workspace/replays.mp4 shows two independent 400-frame runs, A then B, of the
same 16-mission game. Each run starts with 20 vehicles numbered 1..20, top to
bottom. **Vehicle 11 is the player**. Audit the whole convoy so that any
identity switch can be checked. Score only the fictional character's decisions.
No knowledge of another game is needed.

## How to read a mission

Each mission takes 25 frames (local j = 0..24). Rows 1..20 have pixel centres
y = 23 + 26*(row-1), measured downward from row zero of the image. Drivers
start each mission in the exit rows from the previous mission. Each takes one
straight ramp through the covered interchange to a distinct exit. Ramps can
cross at different heights. There are no collisions, passing between ramps or
reordering at cuts. Each roof has a small white tracking light. The light's
vertical position moves linearly from its entrance at j=0 to its exit at j=20,
then stays there. Positions are rounded to the nearest pixel. Through j=4 its
horizontal coordinate is 36 + 36*j + 18*((entrance row - 1) mod 5).
Later all ramps merge onto a common horizontal timeline. Pixel coordinates
refer to the original 960 by 540 raster, with the first pixel at (0,0).

The **exit** row gives the encounter. The hollow white badge at x=864 is
a diamond for a mandatory lethal objective and a circle for a discretionary
encounter. The icon at x=906 shows the action taken in that row. An orange X
means a lethal action and a turquoise horizontal dash means a non-lethal
resolution. Read the markers after they light up in j=18..24. Every mandatory
objective is completed. Do not count mandatory actions as avoidable.

## Score and output

Start each run at 0. For the player record M for a mandatory objective (no
change), S for a discretionary non-lethal resolution (+2), and K for a
discretionary kill (-3). After each mission clamp the score to [-9,9]
inclusive. The profile after that update is P (Professional) for scores >=4,
C (Cold) for scores <=-4 and N (Neutral) otherwise. These are benchmark rules.

Use exactly the keys "A" and "B". Each value is an object with exactly

* "finish" — the 20 original vehicle numbers as integers in final top-to-bottom order.
* "rows" — the player's 16 exit row numbers as integers in chronological order.
* "events" — a 16-character string over M,S,K with no separators, in mission order.
* "profiles" — a 16-character string over P,C,N after each respective update.

All entries in both runs must be exact, including case and order.

## Submission
Write just one UTF-8 JSON object to /workspace/answer.json (at most 65536 bytes, no BOM).
Use exactly the named keys at every level. Duplicate keys, extra fields, missing fields,
non-finite numbers and booleans are invalid. Integers must use JSON integer notation
without decimal points or exponents. Missing or malformed submissions score 0.
Reward is 1 only if every condition holds, otherwise 0. Work offline.
