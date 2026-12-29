# Fly the moving course

Submit an open-loop flight plan that beats **87 seconds**. The silent scout reel
/workspace/survey.mp4 contains fourteen consecutive 32-frame shots. Each shot shows
the next three gates in order of increasing depth. Each shot covers two motion
cycles at one cycle per 16 frames. The playback
rate is accelerated. Frame j within a shot shows race tick j modulo 16, starting at 0.
All shots share a phase clock. The survey aircraft is separate from your racer.

## Recover the course

The camera looks straight ahead. The optical centre is (480,270) pixels with
focal length 896 px. Coordinates are right and down. In each shot the three
cyan circular lights are at depths 16, 36 and 56 m. Each light traces a circle
of radius 1 m, rounded to the nearest pixel, about its aperture centre. Structural
braces and nearer rims can hide portions of the lights. For frame j = 0..31 the
camera offset from the track axis in millimetres is
(120*(j-15), 50*(abs(j-15)-8)). Project each centre coordinate independently as
principal point + 896*(centre - offset)/(1000*depth), rounded to nearest pixel.

Each centre coordinate in mm is 125*(b + a*T(t+p)), with its own integer b
in [-24,24], integer a in {1,2}, phase p in 0..15 and
T(q) = 4 - abs((q mod 16)-8). Phases continue across the race.
Apertures lie in parallel planes every 20000 mm from the start, first at 20000.

## Control protocol

Use the sole key "controls" with an array of 1 to 347 rows. Each row is
[forward, ax, ay] with three integers. One row advances the clock by 0.25 s.
The racer begins at tick 0, forward distance 0, with both transverse coordinates
and both transverse velocities zero. Choose forward travel of 2000 or 2500 mm
per tick. Add ax and ay (each between -250 and 250 mm/tick² inclusive) to the
respective transverse velocities, then add the updated velocities to position.
Each transverse velocity component must stay within [-750,750] mm/tick.
Between ticks, linearly interpolate both the racer position and gate centres
between their integer tick values. At the exact instant the racer reaches each
plane, Euclidean distance to the aperture centre must be at most 500 mm. This
is the effective clearance after accounting for rotor span. Only gate planes
are obstacles. End on the first tick reaching or passing the last plane.
Elapsed time is the number of submitted ticks times 0.25 s, strictly below par.
Any plan satisfying all checks wins. The result is determined by replay.

## Submission
Write just one UTF-8 JSON object to /workspace/answer.json (at most 65536 bytes, no BOM).
Use exactly the named keys at every level. Duplicate keys, extra fields, missing fields,
non-finite numbers and booleans are invalid. Integers must use JSON integer notation
without decimal points or exponents. Missing or malformed submissions score 0.
Reward is 1 only if every condition holds, otherwise 0. Work offline.
