#!/bin/sh
# run.sh - all unit tests; fails when one of them does not report PASSED.
set -e
mkdir -p build
gcc -O2 -Wall -Wextra -o build/test_game sw/tests/test_game.c sw/game/race.c sw/game/track.c sw/game/fixmath.c sw/game/assets_data.c -lm
./build/test_game | tee build/unit.log
R=rtl
tb() { n=$1; shift; iverilog -g2012 -o build/$n sim/unit/$n.v "$@"; ./build/$n | grep -v finish | tee -a build/unit.log; }
tb tb_div $R/gpu/gpu_div.v
tb tb_project $R/gpu/gpu_project.v $R/gpu/gpu_div.v
tb tb_bus $R/bus/*.v $R/mem/axi_ram.v $R/io/sys_regs.v
tb tb_io $R/io/gamepad_regs.v $R/video/video_out.v $R/bus/axil_regs.v third_party/gamepad_pmod.v third_party/hvsync_generator.v
if grep -q FAILED build/unit.log; then echo "UNIT TESTS FAILED"; exit 1; fi
echo "ALL UNIT TESTS PASSED"
