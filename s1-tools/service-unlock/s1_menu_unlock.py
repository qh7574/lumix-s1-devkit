#!/usr/bin/env python3
"""DC-S1 (MC892) V2.40 服务模式首次跳签 + 菜单解锁一键工具（仅写易失性 RAM，断电即复原）。

实机验证结论（Panasonic Lumix DC-S1 V2.40，program 基址 0x00130000）：
  1. 0x001C801A (u16): 0x0000 -> 0x0001
     打开原厂更新器（0x005916B8）读取的 ECDSA 跳签开关；逐组件 SHA-256 校验仍保留。
  2. 0x0041CBFE (u16): 0x2102 -> 0x2104
     函数 0x0041CBF8 默认执行 `movs r1, #2`（菜单项置灰），服务/USB 状态下 gate4 (0x02900808)
     非零会导致「固件更新」灰显；改为 `movs r1, #4`（可用）即可在不断电拔 USB 后直接从菜单刷机。

重要：写入完成后【切勿关机或重启】，保持相机通电直接拔掉 USB 线，再进菜单触发固件更新。
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from s1_svc_write import S1Writer, build_write_frame  # noqa: E402

SIG_SKIP_ADDR = 0x001C801A      # *(u16*) == 1 -> 更新器跳过 ECDSA
SIG_SKIP_VAL = 0x0001

MENU_INSN_ADDR = 0x0041CBFE     # movs r1,#2 (0x2102) -> movs r1,#4 (0x2104)
MENU_INSN_STOCK = 0x2102
MENU_INSN_UNLOCK = 0x2104

GATES_U8 = [0x028FF97B, 0x028FF97C]
GATES_U32 = [0x02900804, 0x02900808, 0x02900944]


def rd16(u: S1Writer, addr: int) -> int:
    return int.from_bytes(u.read_mem(addr, 2), "little")


def rd32(u: S1Writer, addr: int) -> int:
    return int.from_bytes(u.read_mem(addr, 4), "little")


def main() -> None:
    ap = argparse.ArgumentParser(description="DC-S1 V2.40 服务模式首次跳签 + 菜单置灰解锁（易失性 RAM）")
    ap.add_argument("--dry-run", action="store_true", help="离线打印将发送的两笔 0x9C 写帧，不连接设备")
    ap.add_argument("--check-only", action="store_true", help="仅只读查看当前开关、指令与 5 道菜单门状态，不写入")
    ap.add_argument(
        "--force",
        action="store_true",
        help="忽略 0x0041CBFE 必须为 0x2102/0x2104 的 V2.40 指纹检查（极度危险，仅限明确确认时使用）",
    )
    args = ap.parse_args()

    if args.dry_run:
        f1 = build_write_frame(SIG_SKIP_ADDR, SIG_SKIP_VAL)
        f2 = build_write_frame(MENU_INSN_ADDR, MENU_INSN_UNLOCK)
        print("[DRY-RUN] 将按顺序发送两笔易失性 RAM 半字写（0x9C）：")
        print(f"  1) 0x{SIG_SKIP_ADDR:08X} <- 0x{SIG_SKIP_VAL:04X} : {f1.hex(' ')}")
        print(f"  2) 0x{MENU_INSN_ADDR:08X} <- 0x{MENU_INSN_UNLOCK:04X} : {f2.hex(' ')}")
        return

    u = S1Writer()
    try:
        sig_cur = rd16(u, SIG_SKIP_ADDR)
        menu_cur = rd16(u, MENU_INSN_ADDR)
        print("=== 当前 RAM 状态 ===")
        print(f"  0x{SIG_SKIP_ADDR:08X} u16 = 0x{sig_cur:04X} (跳签开关，解锁目标 0x{SIG_SKIP_VAL:04X})")
        print(f"  0x{MENU_INSN_ADDR:08X} u16 = 0x{menu_cur:04X} (菜单默认指令，V2.40 原厂应为 0x{MENU_INSN_STOCK:04X})")
        for a in GATES_U8:
            print(f"  gate u8  0x{a:08X} = 0x{u.read_mem(a, 1)[0]:02X}")
        for a in GATES_U32:
            print(f"  gate u32 0x{a:08X} = 0x{rd32(u, a):08X}")

        if args.check_only:
            return

        if menu_cur not in (MENU_INSN_STOCK, MENU_INSN_UNLOCK) and not args.force:
            raise RuntimeError(
                f"固件指纹不匹配：0x{MENU_INSN_ADDR:08X} 读得 0x{menu_cur:04X}，"
                f"预期 DC-S1 V2.40 的 0x{MENU_INSN_STOCK:04X}（或已解锁 0x{MENU_INSN_UNLOCK:04X}）。"
                "已中止写入以保护设备！"
            )

        print("\n=== 写入易失性 RAM ===")
        u.write_u16(SIG_SKIP_ADDR, SIG_SKIP_VAL, verify=True)
        print(f"  0x{SIG_SKIP_ADDR:08X} <- 0x{SIG_SKIP_VAL:04X}  OK")
        u.write_u16(MENU_INSN_ADDR, MENU_INSN_UNLOCK, verify=True)
        print(f"  0x{MENU_INSN_ADDR:08X} <- 0x{MENU_INSN_UNLOCK:04X}  OK（菜单更新项强制可用）")

        print("\n=== 写入后复核 ===")
        print(f"  0x{SIG_SKIP_ADDR:08X} u16 = 0x{rd16(u, SIG_SKIP_ADDR):04X}")
        print(f"  0x{MENU_INSN_ADDR:08X} u16 = 0x{rd16(u, MENU_INSN_ADDR):04X}")
        print("\n下一步（重要：绝对不要关机或重启！）：")
        print("  1. 保持相机通电，直接拔掉 USB 数据线")
        print("  2. 确认装有目标固件包（如 S1___V25.bin / S1___V24.bin）的存储卡已插入")
        print("  3. MENU -> 设置（扳手）-> 其他 -> 版本显示 -> 固件更新")
    finally:
        u.close()


if __name__ == "__main__":
    main()
