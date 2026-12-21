#!/usr/bin/env python3
"""DC-S1 (MC892) V2.40 服务模式 0x9C 半字写 / 0x5C 读 RAM 工具。

协议（USB 04DA:2370，EP_OUT 0x01 / EP_IN 0x82，控制门铃 wIndex 0 -> 1）：
  - 读 1 KiB：opcode 0x5C，帧长 1030 字节
  - 写半字  ：opcode 0x9C，帧长 16 字节（仅写易失性 RAM，绝不发 0x9406/0x9606 Flash 命令）
       p[0]=0x08  p[1]=0x00  p[2]=0xFF  p[3]=0x9C
       p[4:8]=addr(LE)  p[8:10]=value(LE)  p[10:14]=0
       p[14]=sum(p[1:14])&0xFF  p[15]=0
       回复先读 1B 类型 0x08，再读 16B 响应帧：
       要求 rx[3]==0x01 且 rx[4]==0x00 且 rx[14]==sum(rx[1:14])&0xFF 且 rx[15]==0x00。

DC-S1 V2.40 首次跳签开关：
  *(u16*)0x001C801A == 0x0001 时，更新器（0x005916B8）跳过整包 ECDSA 验签失败分支。
"""
from __future__ import annotations

import argparse
from pathlib import Path
import struct
import sys
import time

REVERSE_UTILS_DIR = Path(__file__).resolve().parents[1] / "reverse-utils"
if str(REVERSE_UTILS_DIR) not in sys.path:
    sys.path.insert(0, str(REVERSE_UTILS_DIR))

from lumix_ram_dump import ServiceUSB  # noqa: E402

SWITCH_ADDR = 0x001C801A
SWITCH_OFF = 0x0000
SWITCH_ON = 0x0001


def build_read_frame(addr: int, blk: int = 1024) -> bytes:
    p = bytearray(1030)
    p[0] = 0x01
    p[1] = 0x00
    p[2] = 0xFF
    p[3] = 0x5C
    p[4:8] = struct.pack("<I", addr & 0xFFFFFFFF)
    p[8:12] = struct.pack("<I", (addr + blk) & 0xFFFFFFFF)
    p[1028] = sum(p[1:1028]) & 0xFF
    p[1029] = 0x00
    return bytes(p)


def build_write_frame(addr: int, value: int) -> bytes:
    if addr & 1:
        raise ValueError(f"0x9C 半字写地址必须 2 字节对齐：0x{addr:08X}")
    p = bytearray(16)
    p[0] = 0x08
    p[1] = 0x00
    p[2] = 0xFF
    p[3] = 0x9C
    p[4:8] = struct.pack("<I", addr & 0xFFFFFFFF)
    p[8:10] = struct.pack("<H", value & 0xFFFF)
    p[10:14] = b"\x00" * 4
    p[14] = sum(p[1:14]) & 0xFF
    p[15] = 0x00
    return bytes(p)


class S1Writer(ServiceUSB):
    """在 ServiceUSB（读）基础上扩展 0x9C 半字写 RAM 与回读校验。"""

    def write_u16(self, addr: int, value: int, verify: bool = True, delay: float = 0.002) -> int | None:
        p = build_write_frame(addr, value)
        self._ctrl(0)
        time.sleep(0.02)
        self.dev.write(self.ep_out, p, timeout=self.timeout_ms)
        if delay:
            time.sleep(delay)
        self._ctrl(1)
        t = bytes(self.dev.read(self.ep_in, 1, timeout=self.timeout_ms))
        if t != b"\x08":
            raise RuntimeError(f"0x9C 类型字节异常：{t.hex()}（请立刻停止操作）")
        self._ctrl(1)
        rx = bytes(self.dev.read(self.ep_in, 16, timeout=self.timeout_ms))
        if len(rx) != 16:
            raise RuntimeError(f"0x9C 回复长度异常：{len(rx)}")
        chk = sum(rx[1:14]) & 0xFF
        if rx[3] != 0x01 or rx[4] != 0x00 or rx[14] != chk or rx[15] != 0x00:
            raise RuntimeError(f"0x9C 写入被拒绝：rx={rx.hex()}")
        try:
            self.dev.read(self.ep_in, 64, timeout=50)
        except Exception:
            pass
        if verify:
            got = int.from_bytes(self.read_mem(addr, 2), "little")
            if got != (value & 0xFFFF):
                raise RuntimeError(
                    f"0x9C 校验失败 @0x{addr:08X}：写入 {value:#06x}，读回 {got:#06x}"
                )
            return got
        return None

    def read_u16(self, addr: int) -> int:
        return int.from_bytes(self.read_mem(addr, 2), "little")


def main() -> None:
    ap = argparse.ArgumentParser(description="DC-S1 V2.40 服务模式 0x9C 写 / 0x5C 读 RAM 工具")
    ap.add_argument("--dry-run", action="store_true", help="仅打印协议帧字节，不连接设备")
    ap.add_argument("--addr", type=lambda s: int(s, 0), default=SWITCH_ADDR, help="目标 RAM 地址（默认 0x001C801A）")
    ap.add_argument("--write", type=lambda s: int(s, 0), default=None, help="要写入的 u16 值；省略则只读")
    ap.add_argument("--no-verify", action="store_true", help="写入后不回读校验")
    ap.add_argument("--noop-test", action="store_true", help="将当前值原样写回以验证写通道（不改变 RAM）")
    ap.add_argument("--prepare", action="store_true", help="读当前值 -> noop 回写自检 -> 写 0x0001 -> 回读确认")
    args = ap.parse_args()

    if args.dry_run:
        r = build_read_frame(args.addr)
        w = build_write_frame(args.addr, args.write if args.write is not None else SWITCH_ON)
        print(f"read  0x5C len={len(r)} chk={r[1028]:02x} addr={args.addr:#010x}")
        print(f"write 0x9C len={len(w)} {w.hex(' ')}")
        print(f"  addr={args.addr:#010x} value={(args.write if args.write is not None else SWITCH_ON):#06x} chk={w[14]:02x}")
        return

    usb = S1Writer()
    try:
        cur = usb.read_u16(args.addr)
        print(f"当前 @0x{args.addr:08X} = 0x{cur:04X}")
        if args.prepare:
            print("[1/3] noop 回写，验证写通道 ...")
            usb.write_u16(args.addr, cur, verify=True)
            got = usb.read_u16(args.addr)
            assert got == cur, f"noop 后值发生变化：0x{got:04X}"
            print("      写通道 OK（值未改变）")
            print("[2/3] 写入 0x0001 ...")
            usb.write_u16(args.addr, SWITCH_ON, verify=True)
            print("[3/3] 回读确认 ...")
            got = usb.read_u16(args.addr)
            print(
                f"      现在 @0x{args.addr:08X} = 0x{got:04X} "
                f"({'开关已打开' if got == SWITCH_ON else '开关未生效'})"
            )
            print("\n提示：若菜单中的「固件更新」呈灰色，请直接运行 s1_menu_unlock.py 同时放开 0x0041CBFE。")
            print("      解锁后【不要关机/重启】，保持通电直接拔掉 USB 线，再进菜单触发固件更新。")
            return
        if args.noop_test:
            usb.write_u16(args.addr, cur, verify=True)
            print("noop 写入成功（写通道 OK，值未改变）")
            return
        if args.write is None:
            return
        usb.write_u16(args.addr, args.write, verify=not args.no_verify)
        print(f"写入 0x{args.write:04X} 成功" + ("，已回读确认" if not args.no_verify else ""))
    finally:
        usb.close()


if __name__ == "__main__":
    main()
