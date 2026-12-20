/* Custom ARM framebuffer diagnostic for S1 research QEMU.
 * This is an explicit test contract, NOT the S1 camera display ABI.
 * RGB565, 320x180, stride 640 bytes, base 0x01000000.
 * All pixels are written by this firmware. No host-generated frame is used.
 */
.syntax unified
.arch armv7-a
.arm
.section .text
.global _start
.global frame_ready
_start:
    ldr r0, =0x01000000
    mov r2, #0
row_loop:
    mov r3, #0
pixel_loop:
    /* Red increases across x, green across y, blue uses x xor y. */
    lsr r4, r3, #4
    and r4, r4, #31
    lsl r4, r4, #11
    lsr r5, r2, #2
    and r5, r5, #63
    orr r4, r4, r5, lsl #5
    eor r5, r3, r2
    lsr r5, r5, #3
    and r5, r5, #31
    orr r4, r4, r5
    strh r4, [r0], #2
    add r3, r3, #1
    cmp r3, #320
    bne pixel_loop
    add r2, r2, #1
    cmp r2, #180
    bne row_loop
    dsb sy
    ldr r0, =0x70028000
    ldr r1, =0x53314642
    str r1, [r0]
frame_ready:
    b frame_ready
.ltorg
