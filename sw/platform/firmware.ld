/* firmware.ld - everything lives in the 128 KB firmware memory at address 0. */
ENTRY(_start)
MEMORY { RAM (rwx) : ORIGIN = 0, LENGTH = 128K }
SECTIONS {
    .text : { KEEP(*(.init)) *(.text*) *(.rodata*) *(.srodata*) . = ALIGN(4); } > RAM
    .data : { *(.data*) *(.sdata*) . = ALIGN(4); } > RAM
    .bss  : { __bss_start = .; *(.bss*) *(.sbss*) *(COMMON) . = ALIGN(4); __bss_end = .; } > RAM
    __stack_top = ORIGIN(RAM) + LENGTH(RAM);
    /DISCARD/ : { *(.comment) *(.riscv.attributes) *(.eh_frame*) }
}
