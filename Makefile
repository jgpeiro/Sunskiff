# Sunskiff - build and test everything.
#
#   make assets    3D models -> memory image, C tables, world.obj
#   make firmware  C code for the PicoRV32
#   make host      the same game on a PC, drawn by the reference model
#   make test      unit tests (C and Verilog)
#   make gpu       RTL GPU against the reference model
#   make soc       complete console, first pictures at the VGA pins
#   make web       playable browser version in web/dist
#   make doc       design document (PDF) with all figures; needs Chrome and Playwright
#   make synth     resource estimate for an Artix-7 (Yosys)

ROOT    := $(CURDIR)
B       := build
GAME    := $(wildcard sw/game/*.c)
HDRS    := $(wildcard sw/*/*.h)
MODEL   := sw/model/gpu_model.c
GPU_RTL := $(wildcard rtl/gpu/*.v) rtl/bus/axil_regs.v
SOC_RTL := $(wildcard rtl/*/*.v) $(wildcard third_party/*.v)
CROSS   := riscv64-unknown-elf-
RVFLAGS := -march=rv32im -mabi=ilp32 -O2 -ffreestanding -fno-builtin -nostdlib -Wall -Wextra -ffunction-sections -Wl,--gc-sections
VERI    := verilator --cc --exe --build --no-skip-identical -j 2 -O3 --x-assign fast --x-initial fast --noassert -Wno-fatal -Wno-lint -Wno-style \
           -CFLAGS "-O3 -march=native -I$(ROOT)/sim"

.PHONY: all assets firmware host test gpu soc web synth doc clean
all: assets firmware host

assets: assets/assets.hex
assets/assets.hex: $(wildcard tools/*.py)
	python3 tools/build_assets.py

firmware: $(B)/firmware.hex
$(B)/firmware.hex: $(GAME) $(HDRS) sw/platform/hal_soc.c sw/platform/start.S sw/platform/firmware.ld tools/bin2hex.py | $(B)
	$(CROSS)gcc $(RVFLAGS) -T sw/platform/firmware.ld -o $(B)/firmware.elf sw/platform/start.S $(GAME) sw/platform/hal_soc.c -lgcc
	$(CROSS)objcopy -O binary $(B)/firmware.elf $(B)/firmware.bin
	python3 tools/bin2hex.py $(B)/firmware.bin $@

host: $(B)/sunskiff_host
$(B)/sunskiff_host: $(GAME) $(HDRS) $(MODEL) sw/platform/hal_host.c sw/platform/host_main.c | $(B)
	gcc -O3 -march=native -Wall -Wextra -o $@ $(GAME) $(MODEL) sw/platform/hal_host.c sw/platform/host_main.c

$(B)/gpu_model.o: $(MODEL) $(HDRS) | $(B)
	gcc -O3 -march=native -c -o $@ $(MODEL)
$(B)/game_host.o: $(GAME) $(HDRS) sw/platform/hal_host.c | $(B)
	gcc -O2 -r -nostdlib -o $@ $(GAME) sw/platform/hal_host.c

$(B)/gpu_bench/gpu_bench: $(GPU_RTL) rtl/mem/axi_ram.v sim/gpu_bench_top.v sim/gpu_bench.cpp $(B)/gpu_model.o
	@rm -f $@        # Verilator does not notice a changed model object: always link again
	$(VERI) --Mdir $(B)/gpu_bench --top-module gpu_bench_top sim/gpu_bench_top.v $(ROOT)/sim/gpu_bench.cpp $(GPU_RTL) rtl/mem/axi_ram.v $(ROOT)/$(B)/gpu_model.o -o gpu_bench > $(B)/gpu_bench.log
gpu: $(B)/gpu_bench/gpu_bench $(B)/sunskiff_host
	./$(B)/sunskiff_host assets/assets.bin $(B) 99999 1900 1 race $(B)/full.log
	python3 tools/slice_log.py $(B)/full.log $(B)/slice.log 97 25
	./$(B)/gpu_bench/gpu_bench assets/assets.bin $(B)/slice.log
	python3 tools/random_log.py $(B)/random.log 40
	./$(B)/gpu_bench/gpu_bench assets/assets.bin $(B)/random.log

$(B)/soc_bench/soc_bench: $(SOC_RTL) sim/soc_bench_top.v sim/soc_bench.cpp $(B)/gpu_model.o $(B)/game_host.o
	@rm -f $@
	$(VERI) --Mdir $(B)/soc_bench --top-module soc_bench_top sim/soc_bench_top.v $(ROOT)/sim/soc_bench.cpp $(SOC_RTL) $(ROOT)/$(B)/gpu_model.o $(ROOT)/$(B)/game_host.o -o soc_bench > $(B)/soc_bench.log
soc: $(B)/soc_bench/soc_bench $(B)/firmware.hex
	mkdir -p $(B)/vga
	./$(B)/soc_bench/soc_bench $(B)/vga 40 10 check assets/assets.bin

web: assets
	sh tools/build_web.sh

test:
	sh sim/unit/run.sh

# Traces, area table, race data and part pictures feed the figures; see docs/design/README.md.
doc: assets
	python3 docs/design/make_images.py
	python3 docs/design/make_figs.py
	python3 docs/design/build_doc.py

synth:
	yosys -q -l $(B)/synth.log sim/synth.ys && tail -60 $(B)/synth.log

$(B):
	mkdir -p $(B)
clean:
	rm -rf $(B)
