# Sunskiff - architecture

```
 gamepad pmod                                                  VGA
      |                                                         ^
 +----v----+  +-------+  +---------+  +---------+      +--------+-------+
 | gamepad |  | sys   |  | boot RAM|  | PicoRV32|      | video          |
 | regs    |  | timer |  | 128 KB  |  | RV32IM  |      | line buffer,   |
 |         |  | uart  |  | firmware|  |         |      | hvsync_generator
 +----^----+  +---^---+  +----^----+  +----+----+      +---^--------^---+
      |           |           |            | AXI4-Lite     |        |
 =====+===========+===========+============+======+========+=====   |
                 AXI4-Lite interconnect           |                 |
                                             +----v----+  +---------+--+
                                             | GPU     |  | AXI-Lite to|
                                             | regs +  |  | AXI bridge |
                                             | FIFO    |  +---------+--+
                                             +----+----+            |
        mesh fetch (read) / tile write (write)    |                 |
 =================================================+=================+==
                 AXI4 64-bit arbiter -> external memory (DDR)
```

## 1. Memory map

| Address | Block |
|---|---|
| `0x0000_0000` | firmware RAM, 128 KB |
| `0x1000_0000` | GPU: `00` id, `04` status, `08` command FIFO, `10..2C` counters |
| `0x1001_0000` | video: `00` picture address, `04` vsync count |
| `0x1002_0000` | gamepad: `00` {present, 12 buttons} |
| `0x1003_0000` | sys: `00` clock count, `04` console, `08` switches, `40..7C` mailbox |
| `0x8000_0000` | external memory window (assets, trails, pictures) |

## 2. Why a tile-based GPU

Four samples per pixel at 640x480 is 1.2 M samples. With depth and colour in
external memory this costs several hundred MB/s. Sorting triangles into 32x32
pixel tiles keeps depth and colour on chip; external memory only sees meshes
going in and finished pixels going out.

```
 CPU -> FIFO -> command decoder -> mesh fetch -> vertex unit -> primitive unit
                                                 transform      light, clip, cull
                                                 project             |
                                                                setup unit
                                                                edge + plane equations
                                                                     |
     picture <- resolve <- tile buffer <- pixel pipe <- raster <- binner
     (DDR)      2x2 filter  2 banks,      4 samples/     walks     triangle store,
                + dither    ping-pong     clock          tiles     300 tile lists
```

## 3. Number formats (contract between `gpu_model.c` and the Verilog)

| Value | Format |
|---|---|
| mesh vertex | s16 x, y, z; u8 `a` (shade or opacity) |
| matrix element | 18-bit signed, 14 fraction bits |
| translation, view space | 32-bit signed, 12 fraction bits (metres); +x right, +y up, +z forward |
| screen x, y | 16-bit signed, 1/16 sample; the screen is 1280x960 samples |
| depth | 24 bits, `2^34 / z` : larger is nearer |
| plane gradients | 10 fraction bits per sample |

View = `(M*v >>> 10) + T`. Projection: `sx = 640*16 + x*10240/z`,
`sy = 480*16 - y*10240/z`, truncating towards zero. The near plane is at 0.5 m.
Guard band: |x| <= 2z and |y| <= 2z; only triangles that leave it are clipped.

## 4. Mesh format in external memory (64-bit words)

* header: `{32'b0, tri_count[15:0], vertex_count[15:0]}` (up to 256 vertices)
* vertex: `{8'b0, a[7:0], z, y, x}`
* triangle: `{2'b0, nz, ny, nx (10-bit signed, 1.0 = 256), material, i2, i1, i0}`

## 5. Command words

First word = `{opcode[7:0], argument[23:0]}`, then the payload.

| Op | Name | Payload |
|---|---|---|
| 1 | BEGIN | picture address, sky level at (0,0), sky d/dx, sky d/dy (16.16), fog colour, `{fogmin[7:0], 4'b0, fogK[11:0]}` |
| 2 | MATRIX | m00..m02, m10..m12, m20..m22, tx, ty, tz |
| 3 | LIGHT | lx, ly, lz (s1.14, object space), ambient RGB, sun RGB (0x80 = 1.0) |
| 4 | MATERIAL (arg = index) | `{alpha, rgb}`, flags |
| 5 | DRAW (arg[7:0] = material offset, arg[8] = screen space) | mesh address |
| 6 | SKYLUT (arg = index 0..63) | rgb |
| 7 | END | - (draws the tiles) |

Material flags: `[1:0]` 0 opaque, 1 alpha, 2 additive; `[2]` unlit;
`[3]` double sided; `[4]` no fog; `[5]` decal (depth bias); `[6]` no depth test.
Only opaque triangles write depth.

## 6. Software

```
 main.c      power-up, frame loop, state machine (title/countdown/race/results)
 race.c      ship physics, rivals, laps, ranking          (no hardware access)
 track.c     circuit geometry queries                     (no hardware access)
 camera.c    chase camera -> view matrix
 scene.c     visibility, draw list for the world, ships, trails, shadows
 hud.c       vector HUD
 gfx.c       GPU command encoder, matrices
 fixmath.h/c 16.16 arithmetic, sine table
 hal.h       the only door to the hardware: hal_soc.c (FPGA), hal_host.c (PC/web)
```

Because of `hal.h`, the same game code runs on the PicoRV32 and, together with
the GPU reference model, natively on a PC or in a browser.
