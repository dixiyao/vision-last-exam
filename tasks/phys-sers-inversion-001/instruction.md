# Decode a coupled SERS array and select a readout

Recover a fabrication map from twelve polarization-resolved surface-enhanced
Raman scattering (SERS) scans, then choose a readout at a different laser
frequency. Each cell has two unresolved, coupled gap modes. Each carries
one of two reporter species, A and B, in unknown order. Both contribute
to both bands. This is a reduced, synthetic optical model. All frequency
variables are dimensionless offsets in linewidth units.

## Microscope

/workspace/dark.png and /workspace/map00.png through /workspace/map11.png
are single-channel 16-bit PNGs. Use the native integer values. Cells form
20 rows by 20 columns. Cell (r,c) has centre at column 35+30c and row
35+30r in pixels from the top left (zero based). Each map has the exact
static background recorded by dark.png plus the sum of all cell intensities
multiplied by 5200 and blurred by a unit-peak Gaussian with sigma 17.4 px
in both axes, zero outside the inclusive square of offsets -75..75.
Detector error is at most 1.4 counts before rounding to the nearest integer.
There is no clipping. The two modes of one cell have identical centres.
Cells interact optically only through the stated image blur.

Image number 4*p+2*q+b uses input angle alpha=60*p degrees for p in 0..2,
analyzer beta=alpha+90*q degrees for q in 0..1 and band b in 0..1.
The laser offset L is zero for every recorded map.

## Cell model

Let i denote the imaginary unit. The discrete fabrication row is
[t1,t2,d1,d2,s] with integer angular indices t1 and t2 in 0..11, detuning
indices d1 and d2 in 0..4 and reporter swap bit s in {0,1}. Set theta_j
to 15*tj degrees. Resonances are w1=0.38*(d1-2) and w2=0.38*(d2-2)+0.13.
Coupling J=0.27*cos(theta1-theta2)+0.08*i. At frequency f and polarization h
the complex mode amplitudes F(f,h) solve

    [ w1-f-1.00*i     J          ] F = [ cos(h-theta1)      ]
    [ J              w2-f-0.86*i ]     [ 0.88*cos(h-theta2) ]

All angle arguments use degrees. For s=0 the mode order is A,B and for
s=1 it is B,A. The band weights are (1,0.19) for A and (0.24,0.91)
for B. The Stokes shifts are D=(0.43,0.94). Each mode j contributes

    weight(species_j,b) * |F_j(L,alpha)|² * |F_j(L-D[b],beta)|²

to the cell intensity. Add both intensities, with no interference between
reporters. The coupling inside F remains complex.

## Held-out readout and output

Retune to L=0.62 and alpha=37 degrees. For each analyzer index k in 0..35
set beta=5*k degrees. Let A0 be the sum of all A contributions to band 0
over the entire array, and B0 the corresponding sum for B, before imaging.
Choose the k maximizing A0/sqrt(1+A0+B0). Use the lower index for an exact tie.

Supply exactly "cells", a list of 400 fabrication rows in row-major order
(left to right, top to bottom), and "analyzer", the integer index k.
Each fabrication row must contain the five integers above in that order.
The full map and analyzer must both be exact.

## Submission
Write just one UTF-8 JSON object to /workspace/answer.json (at most 65536 bytes, no BOM).
Use exactly the named keys at every level. Duplicate keys, extra fields, missing fields,
non-finite numbers and booleans are invalid. Integers must use JSON integer notation
without decimal points or exponents. Missing or malformed submissions score 0.
Reward is 1 only if every condition holds, otherwise 0. Work offline.
