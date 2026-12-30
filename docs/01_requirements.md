# Sunskiff - requirements

Sunskiff is an original anti-gravity racing game. The two reference pictures
were used only as a list of *features*; ships, teams, logos, track, colours and
screen layout are our own.

## 1. What the pictures show, and what we require

| # | Feature seen | Requirement for Sunskiff |
|---|---|---|
| G1 | Everything is built from flat-coloured facets | Triangles with one material colour each; no bitmap textures |
| G2 | Smooth edges | At least 4 samples per pixel |
| G3 | Facets change brightness with direction | One coloured sun + coloured ambient light, evaluated per triangle |
| G4 | Sky with gradient, clouds and a celestial body | Gradient sky that follows camera pitch and roll; clouds, sun, ringed moon |
| G5 | City fades into the distance | Per-pixel fog to the horizon colour |
| G6 | Light strips, engine jets, long light trails | Unlit materials, additive blending, opacity fading along a polygon |
| G7 | Dark shadows below the ships, bands across the road | Projected ship shadow; baked shadows from the scenery |
| G8 | Speed feeling: streaks, low camera, wide view | Speed streaks, camera lag, field of view that widens with speed |
| W1 | Wide banked road, patches, dashes, barriers | Closed circuit with hills, banking, barriers with light strips |
| W2 | Overpass and big arch above the road | Track crosses over itself; arches |
| W3 | Towers, spires, floating structures | City on both sides plus a distant skyline |
| W4 | Billboards, banners, grandstand with crowd | All present, with invented brands |
| W5 | Boost markings on the road | Boost plates that work |
| S1 | Ships with multi-coloured facets | One original hull, six liveries |
| H1 | Lap, position, time, best, speed, power bar, map | All present, in our own layout |

## 2. Game play

| # | Requirement |
|---|---|
| P1 | 3 laps, 6 ships, start countdown, results |
| P2 | Thrust, steering with inertia, air brakes, drift in bends, wall contact that costs speed |
| P3 | Turbo from a charge that fills on boost plates |
| P4 | Rivals that follow a racing line, overtake and can be beaten |
| P5 | Without a gamepad the game plays itself (attract mode) |

## 3. Hardware

| # | Requirement |
|---|---|
| HW1 | PicoRV32 runs the game; accelerators are AXI4-Lite slaves |
| HW2 | The GPU does transform, light, clip, setup, visibility, blending |
| HW3 | 640x480 at 60 Hz using `hvsync_generator`; input with `gamepad_pmod_driver` |
| HW4 | 30 new pictures per second at 100 MHz (3.33 M clocks per picture) |
| HW5 | Fits a mid-size Artix-7 (XC7A200T) with one external memory |

## 4. Verification

| # | Requirement |
|---|---|
| V1 | Arithmetic, bus, input and video blocks have self-checking testbenches |
| V2 | The GPU stages are checked together: the picture equals a C reference model bit for bit, for game scenes and for random triangles |
| V3 | The game rules have unit tests that run on a PC |
| V4 | The complete SoC runs the real firmware; pictures are captured at the VGA pins |
