# Measuring a building from photos

`solver.py` works out the sizes of a building from several photos and a satellite picture in one calculation.

- Every photo gets its own camera: place, direction, tilt, roll, lens and the bending of the lens.
- The satellite picture is a camera too. High things lean in it, so it says something about heights as well, and its reading errors are counted.
- A size seen in several photos is one unknown, so the photos have to agree.
- A reading that does not fit cannot pull hard, and is listed as "far off".
- Every size gets a 95 % range. A size that comes mostly from the first guess is marked "NOT MEASURED".

`python test_solver.py` checks it on a made-up building with known sizes (about a minute). The ranges must hold the truth about 95 % of the time.

The photos and the readings are not in this repository.
