# Sunskiff, by Opus 5.6

**An original anti-gravity racing game and the FPGA console that draws it.** A PicoRV32 runs the
game in C, a tile-based 3D GPU written in Verilog draws it, and Python builds every ship, building
and metre of road.

![A race picture drawn by the GPU](docs/design/images/final.png)

| | |
|---|---|
| **Picture** | 640 x 480, 30 pictures per second, 4 samples per pixel, up to 8,192 triangles |
| **Game** | 3 laps of the Cala Sorrel circuit, 5 rivals, drift, air brakes, turbo |
| **Hardware** | PicoRV32, own GPU, VGA, gamepad; AXI4-Lite control bus, 64-bit AXI4 memory |
| **Status** | verified in simulation, bit for bit; not yet run on a real FPGA |

**The full story is in the [Detailed Design Document (PDF)](docs/Sunskiff_Detailed_Design.pdf)**:
48 pages with 80 figures.

Contents: [The system](#the-system) · [The GPU](#the-gpu) · [World and assets](#world-and-assets) ·
[The game](#the-game) · [Browser version](#pc-and-browser) · [Verification](#verification) ·
[FPGA](#fpga) · [Build](#build) · [Folders](#folders)

---

## The system

![System diagram](docs/design/figures/system.svg)

The processor keeps its program in 128 KB of tightly coupled memory and controls everything else
through one AXI4-Lite bus with five slaves. It writes drawing commands into the FIFO of the GPU. The
GPU reads meshes from the external memory and writes finished pixels back; the video output reads
the picture on display one line ahead of the beam.

While the GPU draws one picture, the processor already computes the next step of the game:

![Timeline of the first pictures](docs/design/figures/lifecycle.svg)

## The GPU

![Graphics pipeline](docs/design/figures/pipeline.svg)

The GPU has two halves. The **geometry half** transforms, lights and clips the triangles and sorts
them into 300 screen tiles. The **tile half** draws one tile after the other with depth and colour
in on-chip memory, so the external memory only sees finished pixels.

| Triangles sent to the GPU | Depth memory |
|---|---|
| ![Triangle outlines](docs/design/images/edges.png) | ![Depth](docs/design/images/depth.png) |

A picture builds up in this order: sky, road, city, ships with their effects, display.

| Sky | Road | City | Ships |
|---|---|---|---|
| ![Sky](docs/design/images/build0.png) | ![Road](docs/design/images/build1.png) | ![City](docs/design/images/build2.png) | ![Ships](docs/design/images/build3.png) |

The raster unit tests four samples per clock and jumps over empty blocks:

![Walking order in a tile](docs/design/figures/walker.svg)

The pixel pipeline does depth test, fog and blending for four samples per clock:

![Pixel pipeline](docs/design/figures/pixel.svg)

Four samples per pixel make the difference between left and right:

![One sample and four samples per pixel](docs/design/images/antialias.png)

## World and assets

There are no image files. Python scripts model everything from flat-coloured triangles and export
253 meshes for the hardware, tables for the firmware and `assets/world.obj` for any 3D program.

![Asset pipeline](docs/design/figures/asset_flow.svg)

**The skiff.** Two floats, an arched wing, a pod and three equal engines; one mesh with six
liveries.

| | |
|---|---|
| ![Skiff from behind](docs/design/images/skiff0.png) | ![Skiff from the front](docs/design/images/skiff2.png) |
| ![Engines](docs/design/images/jets.png) | ![Six liveries](docs/design/images/liveries.png) |

**The circuit.** 2.9 km with banked bends, six boost plates and a crossing over the start straight.

![Plan of the circuit](docs/design/figures/circuit.svg)

**The city.** Six kinds of buildings, gates, flags, billboards of invented brands, grandstands.

| | |
|---|---|
| ![Buildings](docs/design/images/towers.png) | ![Trackside](docs/design/images/props.png) |
| ![Grandstand](docs/design/images/stand.png) | ![The world from above](docs/design/images/world.png) |

## The game

| Title | Results |
|---|---|
| ![Title](docs/design/images/title.png) | ![Results](docs/design/images/results.png) |

| Pad | Keyboard (browser) | Action |
|---|---|---|
| left / right | left / right | steer |
| A or up | up | thrust |
| B | space | turbo; charge it on the mint boost plates |
| L / R | Q / E | air brakes, turn tighter |
| Start | Enter | begin, race again |

Without a gamepad the console plays by itself. Ships live in road coordinates; drift comes from a
hull that turns before the path does:

![Ship physics](docs/design/figures/physics.svg)

The firmware is divided into small modules. `hal.h` is the only door to the hardware, so the same
code runs on the console, on a PC and in a browser.

![Software layers](docs/design/figures/layers.svg)

## PC and browser

The GPU also exists as a C model that produces the same pixels. Compiled to WebAssembly together
with the game it makes the browser version: `make web`, then open `web/dist/index.html`.

![Browser version](docs/design/images/browser.png)

## Verification

![Verification](docs/design/figures/verification.svg)

| Test | Result |
|---|---|
| Verilog GPU against the C model, 20 race and 40 random pictures | identical, every pixel |
| Complete console with real firmware and gamepad signals, 520 pictures | all 1,037 VGA frames correct |
| Unit tests: game rules, divider, projection, buses, gamepad, video | passed |

These frames were captured at the VGA pins of the simulated console:

| | |
|---|---|
| ![VGA frame](docs/design/images/vga1.png) | ![VGA frame](docs/design/images/vga2.png) |
| ![VGA frame](docs/design/images/vga3.png) | ![VGA frame](docs/design/images/vga4.png) |

Clocks per picture at 100 MHz, compared with the budget:

![Clocks per picture](docs/design/figures/clocks_chart.svg)

## FPGA

![Area by unit](docs/design/figures/area.svg)

The console needs about 12,200 LUTs, 9,200 flip-flops, 137 DSP blocks and 187 block RAMs (Yosys
estimate), which fits an Artix-7 XC7A200T.

Still to do for a board: place and route at 100 MHz, a clock manager, the DDR memory controller, a
loader for `assets/assets.hex`, and pin constraints. There is no sound.

## Build

Needs Python 3 with NumPy, SciPy and Pillow, `gcc`, `gcc-riscv64-unknown-elf`, Verilator 5, Icarus
Verilog and Yosys; `clang` and `lld` for the browser version.

```
make assets firmware   # 3D models and firmware image
make test              # unit tests
make gpu               # Verilog GPU against the C model
make soc               # complete console, pictures in build/vga
make web               # browser version in web/dist
make synth             # size estimate for Artix-7
```

To change a ship, the circuit or the colours, edit `tools/models.py`, `tools/circuit.py` or
`tools/palette.py` and run `make assets firmware`.

## Folders

| Folder | Content |
|---|---|
| `rtl/` | Verilog: `gpu`, `cpu`, `bus`, `video`, `io`, `mem`, `top` |
| `sw/` | `game` (C code), `platform` (hardware layers), `model` (C model of the GPU), `tests` |
| `tools/` | 3D modelling library, models, circuit, colours, exporter |
| `sim/` | test benches |
| `web/` | browser version |
| `assets/` | memory image and `world.obj` |
| `docs/` | [design document](docs/Sunskiff_Detailed_Design.pdf), [requirements](docs/01_requirements.md), [architecture](docs/02_architecture.md), [test report](docs/03_test_report.md) |
| `third_party/` | PicoRV32, `hvsync_generator`, gamepad driver |
