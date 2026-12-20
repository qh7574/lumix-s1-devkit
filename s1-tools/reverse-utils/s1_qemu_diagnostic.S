/* Minimal custom S1 QEMU reset firmware for testing the GUI loader path.
 * It writes a marker to native SRAM and then remains at diagnostic_park.
 * This verifies guest execution only; it does not initialize S1 hardware.
 * Build/run outputs belong in _scratch/s1-qemu-gui/diagnostic/.
 */
.syntax unified
.arch armv7-a
.arm
.section .text
.global _start
.global diagnostic_park
.type _start, %function
_start:
    ldr r0, marker_address
    ldr r1, marker_value
    str r1, [r0]
diagnostic_park:
    b diagnostic_park
.balign 4
marker_address:
    .word 0x70028000
marker_value:
    .word 0x53315145
.size _start, . - _start
