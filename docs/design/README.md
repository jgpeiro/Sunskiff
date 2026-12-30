# Sources of the design document

`make doc` builds `docs/Sunskiff_Detailed_Design.pdf`.

| File | Purpose |
|---|---|
| `text/*.txt` | the text, one file per chapter (format: head of `build_doc.py`) |
| `svglib.py`, `vcd.py` | drawing library; reader for waveforms |
| `fig_system.py`, `fig_gpu.py`, `fig_game.py`, `make_figs.py` | the figures, written to `figures/*.svg` |
| `collect.c`, `make_images.py` | race statistics; crops of the pictures |
| `build_doc.py` | numbers figures and tables, makes the pages with Paged.js |

The figures use measured data from `build/`. To make it again:

```
gcc -O3 -march=native -o build/collect docs/design/collect.c sw/game/*.c sw/model/gpu_model.c sw/platform/hal_host.c
./build/collect assets/assets.bin > build/race_data.txt
gcc -O2 -w -o build/render_parts tools/render_parts.c sw/game/*.c -lm && mkdir -p build/parts && ./build/render_parts assets/assets.bin build/parts
```

The waveforms come from `sim/trace_bench.cpp` (clock ranges: Appendix A), the area table from Yosys
with the hierarchy kept, and the clocks per picture from `soc_bench ... race`.
