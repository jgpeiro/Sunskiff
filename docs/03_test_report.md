# Sunskiff - test report

All results below come from simulation. Nothing has run on a real FPGA yet.

## Results

| Test | Command | Result |
|---|---|---|
| Game rules: maths, circuit, physics, three complete races | `make test` | passed |
| Divider (4000 cases), projection (3000 points) | `make test` | passed |
| AXI4-Lite bus, bridge, arbiter, memory under mixed load | `make test` | passed |
| Gamepad registers: every button, unplugged pad | `make test` | passed |
| Video: all 307,200 pixels of a frame, sync lengths | `make test` | passed |
| GPU against the C model: 20 pictures spread over a race | `make gpu` | identical |
| GPU against the C model: 40 pictures of random triangles | `make gpu` | identical |
| Complete console, demo mode, against the C model | `make soc` | identical |
| Complete console, 520 pictures with gamepad signals (17 s) | `soc_bench build/race2 520 20 race` | all 1,037 VGA frames equal the picture in memory |

A full three-lap race was run with the C model only: the button-pressing test
driver (`sw/platform/driver.h`) finishes near the front, a player who never
steers finishes last.

## Speed at 100 MHz (budget 3.33 M clocks per picture for 30 pictures/s)

| | mean | worst |
|---|---|---|
| CPU | 0.63 M | 0.89 M |
| Until the picture is finished | 2.10 M | 2.59 M |

## Size (Yosys estimate for Artix-7, before place and route)

| Resource | Used | XC7A200T |
|---|---|---|
| LUT (logic) | 12,200 | 134,600 |
| Flip-flops | 9,200 | 269,200 |
| DSP48 | 137 | 740 |
| Block RAM (36 kbit) | 187 | 365 |

## What the iterations found

| Found by | Problem | Fix |
|---|---|---|
| First pictures | HUD panels missing: size overflowed the 18-bit matrix | larger base mesh |
| Statistics | City overflowed the triangle store | shorter view distance for low buildings, simpler far road |
| GPU against model | Tiles showed parts of their neighbour | tile bank read port follows the owner of the bank |
| Clock counters | Half of the raster time went into empty blocks | jumps of 4 or 8 blocks, early end of row |
| Looking at the VGA capture | Lower 70 rows wrong: 19-bit line address | 20 bits; the bench now compares the pins too |
| Unit test | Short vectors lost precision when normalised | scale up first |
| Random triangles | Model kept 32 bits where the format has 16 | model follows the documented format |
| Random triangles | Bench compared with an old model object | always link again |

## Not covered

* Timing closure: 100 MHz has not been confirmed by place and route.
* A real memory controller. The model has one shared data bus and 14 clocks of
  latency; `soc_top` expects a 64-bit AXI4 slave such as a DDR3 controller.
* Loading `assets.hex` into external memory at power-up depends on the board.
* There is no sound.
