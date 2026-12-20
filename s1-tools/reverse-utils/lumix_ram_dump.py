#!/usr/bin/env python3
"""Lumix 服务模式 RAM 转储 / 密钥定位工具（S5 已实证，S1 待验证）

背景
====
松下 Lumix 的服务模式（开机时按住 PLAY + AF-ON）会把相机枚举成一个 USB 设备
VID 0x04DA / PID 0x2370，它上面有一套厂商自定义的批量协议，可以按 1 KiB 粒度
读内存。这个结论不是猜的：开源工具 LumiMod/s5-update-bypass 的
s5_unlock/s5_unlock_core.py 就是这么读写的（写 RAM 关掉验签开关）。

读帧（0x5C，1030 字节）:
    p[0]=0x01 p[1]=0x00 p[2]=0xFF p[3]=0x5C
    p[4:8]  = addr        (LE)
    p[8:12] = addr+1024   (LE)
    p[1028] = sum(p[1:1028]) & 0xFF
    p[1029] = 0
    控制传输 0x40/0x00/wIndex=0 -> 批量写 EP 0x01 -> 控制传输 wIndex=1
    -> 读 1 字节(期望 0x01) -> 再控制传输 wIndex=1 -> 读 1030 字节回复
    回复校验: rx[3]==0x05, rx[1028]==sum(rx[1:1028])&0xFF, rx[1029]==0
    数据 = rx[4:1028]

为什么要转储
============
包的组件密文是 5 轮 AES-128-CBC，密钥是**明文常量写在 program 里**的：
在 S5 V2.9 的已解密 program 里，16 字节主固件密钥位于文件偏移
0xE55840（装载基址 0x06280000 → VA 0x070D5840），AES 的 S 盒表在偏移
0xCD0454（VA 0x06F50454）。所以只要拿到 S1 的 program（实机 RAM 转储即可），
按同样的结构就能把 S1 那把 key 读出来，再用 S1 官方包的组件 SHA 当判定器。

用法
====
    pip install pyusb libusb-package        # Windows 上还需要用 Zadig 给 04DA:2370 装 WinUSB

    # 1) 粗扫：每 1 MB 读 32 字节，看哪些窗口有代码/数据
    python lumix_ram_dump.py probe --start 0x80000000 --end 0xA0000000 --step 0x100000

    # 2) 细转储（可断点续传；16 MiB 大约 1.5–3 分钟）
    python lumix_ram_dump.py dump --start 0x86280000 --size 0x1000000 --out s1_program.bin --resume

    # 3) 在转储里找 S 盒，并顺着常量池把候选 key 挖出来
    python lumix_ram_dump.py findkey --file s1_program.bin --base 0x86280000

    # 4) 用官方包当判定器：解 loader1，比表内 SHA-256
    python lumix_ram_dump.py verify --key <32hex> --pkg S1___V24.bin

安全
====
只读工具，不含任何写操作。仍然建议：先在已知良性的地址上试读，看清楚回复再扩大范围；
不要在工程模式里乱写内存地址（写错会挂，且工程模式下没有正常关机路径）。
"""

from __future__ import annotations

import argparse
import hashlib
import os
import struct
import sys
import time

VID = 0x04DA
PID = 0x2370
EP_OUT = 0x01
EP_IN = 0x82
BLOCK = 1024
FRAME = 1030
CHK = 0xFF


# ----------------------------------------------------------------------------
# libusb 后端定位（Windows 上最容易踩的坑：pyusb 装了但找不到 libusb-1.0.dll）
# ----------------------------------------------------------------------------
def _find_libusb():
    # 1) libusb-package（pip install libusb-package）自带平台正确的 DLL
    try:
        import libusb_package  # type: ignore

        p = libusb_package.get_library_path()
        p = os.fsdecode(p) if p else None
        if p and os.path.exists(p):
            return p
    except Exception:
        pass

    # 2) pip 的 `libusb` 包（1.0.30+）自带按平台分目录的 DLL，但没有 get_library_path()
    try:
        import importlib.util
        import platform

        spec = importlib.util.find_spec("libusb")
        if spec and spec.submodule_search_locations:
            pkg = list(spec.submodule_search_locations)[0]
            arch = {"AMD64": "x86_64", "X86": "x86", "ARM64": "arm64"}.get(
                platform.machine().upper(), "x86_64"
            )
            p = os.path.join(pkg, "_platform", "windows", arch, "libusb-1.0.dll")
            if os.path.exists(p):
                return p
    except Exception:
        pass

    here = os.path.dirname(os.path.abspath(__file__))
    if sys.platform == "win32":
        names = ("libusb-1.0.dll", "libusb-1.0-0.dll")
        extra = [os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32")]
    elif sys.platform == "darwin":
        names = ("libusb-1.0.dylib", "libusb-1.0.0.dylib")
        extra = ["/opt/homebrew/lib", "/usr/local/lib", "/usr/lib"]
    else:
        names = ("libusb-1.0.so.0", "libusb-1.0.so")
        extra = ["/usr/lib/x86_64-linux-gnu", "/usr/lib/aarch64-linux-gnu", "/usr/lib"]

    for d in (here, os.path.join(here, "lib"), *extra):
        for n in names:
            p = os.path.join(d, n)
            if os.path.exists(p):
                return p
    return None


def _get_backend():
    import usb.backend.libusb1

    lib = _find_libusb()
    if lib:
        return usb.backend.libusb1.get_backend(find_library=lambda _p: lib)
    return usb.backend.libusb1.get_backend()


def list_devices():
    import usb.core

    backend = _get_backend()
    if backend is None:
        print("libusb 后端不可用。先执行：pip install libusb-package")
        return
    devs = list(usb.core.find(find_all=True, backend=backend) or [])
    if not devs:
        print("系统上看不到任何 USB 设备（这通常意味着后端仍未真正加载成功）。")
        return
    print(f"共 {len(devs)} 个 USB 设备：")
    for d in devs:
        try:
            print(f"  {d.idVendor:04X}:{d.idProduct:04X}  bus={getattr(d,'bus',0)} addr={getattr(d,'address',0)}")
        except Exception:
            pass
    hits = [d for d in devs if d.idVendor == VID]
    if hits:
        print("\n松下设备：")
        for d in hits:
            print(f"  {d.idVendor:04X}:{d.idProduct:04X}  "
                  f"{'← 服务模式（可用）' if d.idProduct == PID else '← 普通 USB 模式，不是服务模式'}")
    else:
        print("\n没看到 VID 04DA 的设备：相机没连、或没进服务模式。")


# ----------------------------------------------------------------------------
# USB 传输层（与 s5_unlock_core.py 的 0x5C 读一致）
# ----------------------------------------------------------------------------
class ServiceUSB:
    def __init__(self, vid=VID, pid=PID, timeout_ms=3000, ep_in=None, ep_out=None):
        import usb.core
        import usb.util

        self.usb_core = usb.core
        self.usb_util = usb.util
        backend = _get_backend()
        if backend is None:
            raise SystemExit(
                "pyusb 找不到 libusb 后端。执行其一：\n"
                "  pip install libusb-package\n"
                "  或把 libusb-1.0.dll 放到本脚本同目录 / lib 子目录\n"
                "  或用 --libusb <path> 指定"
            )
        self.dev = usb.core.find(idVendor=vid, idProduct=pid, backend=backend)
        if self.dev is None:
            print(f"未找到相机 {vid:04X}:{pid:04X}。当前可见设备：")
            list_devices()
            raise SystemExit(
                "\n排查顺序：\n"
                "  1) 相机要处于服务模式（S5 的进入方式：驱动模式拨盘拨到单拍，"
                "按住 PLAY + AF-ON 再开机）\n"
                "  2) USB 线已连接，且没有同时插着普通 USB 模式的相机\n"
                "  3) Windows 上若设备有黄色感叹号，用 Zadig 给该接口装 WinUSB\n"
                "  4) 如果设备 ID 不是 04DA:2370，用 --vid/--pid 指定你看到的那个"
            )
        self.timeout_ms = timeout_ms
        self._claimed = False
        self.ep_in = ep_in
        self.ep_out = ep_out
        try:
            self.dev.set_configuration()
        except usb.core.USBError:
            pass
        try:
            self.dev.detach_kernel_driver(0)
        except (usb.core.USBError, NotImplementedError):
            pass
        try:
            usb.util.claim_interface(self.dev, 0)
            self._claimed = True
        except usb.core.USBError as e:
            raise SystemExit(f"无法占用 USB 接口：{e}")
        self._discover_endpoints()

    def _discover_endpoints(self):
        """S5 的 0x82 是大块数据口；S1 上 0x82 是 64B 中断口、0x81 才是 bulk IN，必须自动发现。"""
        import usb.util
        cfg = self.dev[0]
        intf = cfg[(0, 0)]
        bulk_in, bulk_out, int_in = [], [], []
        for ep in intf:
            addr = ep.bEndpointAddress
            if usb.util.endpoint_direction(addr) == usb.util.ENDPOINT_IN:
                if usb.util.endpoint_type(ep.bmAttributes) == usb.util.ENDPOINT_TYPE_BULK:
                    bulk_in.append((addr, ep.wMaxPacketSize))
                elif usb.util.endpoint_type(ep.bmAttributes) == usb.util.ENDPOINT_TYPE_INTR:
                    int_in.append((addr, ep.wMaxPacketSize))
            else:
                if usb.util.endpoint_type(ep.bmAttributes) == usb.util.ENDPOINT_TYPE_BULK:
                    bulk_out.append((addr, ep.wMaxPacketSize))
        print(f"端点：bulk IN={[hex(a) for a, _ in bulk_in]} "
              f"bulk OUT={[hex(a) for a, _ in bulk_out]} int IN={[hex(a) for a, _ in int_in]}")
        if self.ep_in is None:
            # 优先 1024 字节的 bulk IN；没有再退回中断口
            self.ep_in = max(bulk_in, key=lambda x: x[1])[0] if bulk_in else (int_in[0][0] if int_in else EP_IN)
        if self.ep_out is None:
            self.ep_out = bulk_out[0][0] if bulk_out else EP_OUT
        print(f"使用：out=0x{self.ep_out:02X} in=0x{self.ep_in:02X}")

    def close(self):
        try:
            if self._claimed:
                self.usb_util.release_interface(self.dev, 0)
                self._claimed = False
            self.usb_util.dispose_resources(self.dev)
        except Exception:
            pass

    def _ctrl(self, w_index):
        self.dev.ctrl_transfer(0x40, 0x00, 0, w_index, 0, timeout=self.timeout_ms)

    def read_block(self, addr, retries=4):
        last = None
        for attempt in range(retries):
            try:
                return self._read_block_once(addr)
            except Exception as e:  # noqa: BLE001
                last = e
                time.sleep(0.05 * (attempt + 1))
        raise RuntimeError(f"读 0x{addr:08X} 失败（重试 {retries} 次）：{last}")

    def _read_block_once(self, addr):
        p = bytearray(FRAME)
        p[0] = 0x01
        p[1] = 0x00
        p[2] = CHK
        p[3] = 0x5C
        p[4:8] = struct.pack("<I", addr & 0xFFFFFFFF)
        p[8:12] = struct.pack("<I", (addr + BLOCK) & 0xFFFFFFFF)
        p[FRAME - 2] = sum(p[1:FRAME - 2]) & 0xFF
        p[FRAME - 1] = 0x00

        self._ctrl(0)
        time.sleep(0.02)
        self.dev.write(self.ep_out, bytes(p), timeout=self.timeout_ms)
        time.sleep(0.05)
        self._ctrl(1)
        t = bytes(self.dev.read(self.ep_in, 1, timeout=self.timeout_ms))
        if t != b"\x01":
            raise RuntimeError(f"类型字节异常：{t.hex()}")
        self._ctrl(1)
        rx = bytes(self.dev.read(self.ep_in, FRAME, timeout=self.timeout_ms))
        if len(rx) != FRAME:
            raise RuntimeError(f"回复长度异常：{len(rx)}")
        try:  # 清掉可能的残留，避免下一次写被设备堵住
            self.dev.read(self.ep_in, 64, timeout=50)
        except Exception:
            pass
        if rx[3] != 0x05:
            raise RuntimeError(f"回复 opcode 异常：0x{rx[3]:02X}")
        if rx[FRAME - 2] != (sum(rx[1:FRAME - 2]) & 0xFF) or rx[FRAME - 1] != 0:
            raise RuntimeError("回复校验和异常")
        return rx[4:4 + BLOCK]

    def read_mem(self, addr, size):
        start = addr & ~(BLOCK - 1)
        end = addr + size
        buf = bytearray()
        for b in range(start, end, BLOCK):
            buf += self.read_block(b)
        off = addr - start
        return bytes(buf[off:off + size])


# ----------------------------------------------------------------------------
# 命令：probe / dump / findkey / verify
# ----------------------------------------------------------------------------
def cmd_probe(args):
    usb = ServiceUSB(args.vid, args.pid, ep_in=args.ep_in, ep_out=args.ep_out)
    try:
        print(f"粗扫 0x{args.start:08X} – 0x{args.end:08X}，步长 0x{args.step:X}，每点 {args.span} 字节")
        t0 = time.time()
        hot = []
        for a in range(args.start, args.end, args.step):
            try:
                d = usb.read_mem(a, args.span)
            except Exception as e:  # noqa: BLE001
                print(f"0x{a:08X} 读取失败：{e}")
                continue
            nz = sum(1 for b in d if b not in (0x00, 0xFF))
            tag = "code/rw" if nz > args.span * 0.2 else ("empty" if nz == 0 else "sparse")
            if nz:
                hot.append(a)
            print(f"0x{a:08X}  nz={nz:3d}/{args.span:3d}  {tag}  {d[:16].hex()}")
        print(f"\n有内容窗口 {len(hot)} 个，用时 {time.time()-t0:.1f}s")
        print("建议对 code/rw 的窗口做 dump。")
    finally:
        usb.close()


def cmd_dump(args):
    usb = ServiceUSB(args.vid, args.pid, ep_in=args.ep_in, ep_out=args.ep_out)
    out = os.path.abspath(args.out)
    done = 0
    mode = "wb"
    if args.resume and os.path.exists(out):
        done = os.path.getsize(out)
        mode = "ab"
        print(f"续传：已有 {done} 字节")
    total = args.size
    if done >= total:
        print("已经完整，不用再读")
        usb.close()
        return
    t0 = time.time()
    try:
        with open(out, mode) as f:
            for off in range(done, total, BLOCK):
                a = args.start + off
                n = min(BLOCK, total - off)
                d = usb.read_block(a & ~(BLOCK - 1))
                if (a & (BLOCK - 1)) or n != BLOCK:
                    d = d[(a & (BLOCK - 1)):(a & (BLOCK - 1)) + n]
                f.write(d)
                off += n
                if off % (256 * BLOCK) == 0 or off >= total:
                    el = time.time() - t0
                    rate = (off - done) / el if el > 0 else 0
                    print(f"\r{off}/{total}  {rate/1024:.0f} KiB/s  {el:.0f}s", end="", flush=True)
        print(f"\n完成 → {out}（{total} 字节）")
    finally:
        usb.close()


SBOX_HEAD = bytes([0x63, 0x7C, 0x77, 0x7B, 0xF2, 0x6B, 0x6F, 0xC5,
                   0x30, 0x01, 0x67, 0x2B, 0xFE, 0xD7, 0xAB, 0x76])

# 密钥表里的"锚点"：这几个 ASCII 串是同代平台共用的镜头密钥材料，
# 在 S5 V2.9 的 program 里紧跟在正文 AES key 之后 0x20 字节处。
#   0x070D5840  <16B body AES-128 key>            <- 正文 AES-128 key
#   0x070D5850  <16B accessory key material>      <- 16 字节别的材料
#   0x070D5860  "WZdHXAXgu7Cn691V"                <- 镜头 key #1
#   0x070D5870  "ML/k5tjaCr9zKjRfR"                <- 镜头 key #2
#   0x070D5880  "15/eP1oxdZEG/0sB"
#   0x070D5890  "U+Mch1C0DcrPnGk6"
KEY_ANCHORS = (
    b"WZdHXAXgu7Cn691V",
    b"ML/k5tjaCr9zKjRfR",
    b"15/eP1oxdZEG/0sB",
    b"U+Mch1C0DcrPnGk6",
)


def _entropy(blob):
    return -sum((blob.count(bytes([v])) / len(blob)) *
                __import__("math").log2(blob.count(bytes([v])) / len(blob))
                for v in set(blob)) if blob else 0.0


def _looks_like_key(blob):
    return (len(blob) == 16 and len(set(blob)) >= 10
            and blob not in (b"\x00" * 16, b"\xff" * 16))


def _try_key(pkg_path, index, key):
    """用官方包表内的 SHA-256 当判定器：解出来对得上才算真 key。"""
    pkg = open(pkg_path, "rb").read()
    o = 0x2EC + index * 0x5C
    rel, size, _unk, enc = struct.unpack_from("<IIII", pkg, o + 0x0C)
    sha = pkg[o + 0x1C:o + 0x3C].hex()
    iv = pkg[o + 0x3C:o + 0x4C]
    blob = pkg[0x200 + rel:0x200 + rel + size]
    for rounds in range(1, 11):
        pt = aes5_cbc_decrypt(blob, key, iv, rounds) if enc == 3 else blob
        if hashlib.sha256(pt).hexdigest() == sha:
            return True
    return False


def cmd_findkey(args):
    data = open(args.file, "rb").read()
    base = args.base
    print(f"文件 {args.file}  {len(data)} 字节  base=0x{base:08X}")
    cands = []

    def add(off, why):
        if 0 <= off <= len(data) - 16:
            cands.append((off, data[off:off + 16], why))

    # 1) 镜头 key 锚点 —— 最强信号：正文 key 就在锚点前 0x20
    for anchor in KEY_ANCHORS:
        i = data.find(anchor)
        while i >= 0:
            for delta, why in ((-0x20, "anchor-0x20"), (-0x10, "anchor-0x10"),
                               (-0x30, "anchor-0x30"), (-0x40, "anchor-0x40"),
                               (0x10, "anchor+0x10"), (0x20, "anchor+0x20")):
                add(i + delta, f"{why} [{anchor.decode(errors='replace')}]")
            i = data.find(anchor, i + 1)

    # 2) AES S 盒表 —— 找到加密代码；附近常量池里指向数据区的指针也算候选
    sbox_hits = []
    j = data.find(SBOX_HEAD)
    while j >= 0:
        sbox_hits.append(j)
        j = data.find(SBOX_HEAD, j + 1)
    print(f"S 盒表头命中 {len(sbox_hits)} 处：{[hex(h) for h in sbox_hits[:6]]}")
    for h in sbox_hits:
        lo, hi = max(0, h - args.window), min(len(data) - 4, h + args.window)
        for p in range(lo, hi, 4):
            v = struct.unpack_from("<I", data, p)[0]
            for tgt in (v, v & ~0x80000000):
                if base <= tgt < base + len(data):
                    add(tgt - base, f"sbox-ref@0x{base+p:08X}")

    # 去重并按"像不像 key"打分
    seen, rows = set(), []
    for off, blob, why in cands:
        if off in seen:
            continue
        seen.add(off)
        if not _looks_like_key(blob):
            continue
        score = _entropy(blob) + (3.0 if "anchor" in why else 0.0)
        rows.append((score, off, blob, why))
    rows.sort(key=lambda r: -r[0])

    print(f"\n候选 {len(rows)} 个（前 24）：")
    for score, off, blob, why in rows[:24]:
        print(f"  0x{base+off:08X}  {blob.hex()}  H={score:4.1f}  {why}")

    if args.pkg:
        print(f"\n用 {args.pkg} 的组件 #{args.index} 当判定器…")
        for score, off, blob, why in rows:
            if _try_key(args.pkg, args.index, blob):
                print(f"\n命中！key={blob.hex()} 位于 0x{base+off:08X}（{why}）")
                return
        print("候选里没有一个能让表内 SHA 对上。")
        print("下一步：把整个 program 转储齐全（尤其数据段），或换组件多做一次判定。")
    else:
        print("\n加上 --pkg S1___V24.bin 可以直接自动判定哪个是正文 key。")


# ----------------------------------------------------------------------------
# 5 轮 AES-128-CBC（自带实现，不依赖外部包）
# ----------------------------------------------------------------------------
_SBOX = [
    0x63,0x7c,0x77,0x7b,0xf2,0x6b,0x6f,0xc5,0x30,0x01,0x67,0x2b,0xfe,0xd7,0xab,0x76,
    0xca,0x82,0xc9,0x7d,0xfa,0x59,0x47,0xf0,0xad,0xd4,0xa2,0xaf,0x9c,0xa4,0x72,0xc0,
    0xb7,0xfd,0x93,0x26,0x36,0x3f,0xf7,0xcc,0x34,0xa5,0xe5,0xf1,0x71,0xd8,0x31,0x15,
    0x04,0xc7,0x23,0xc3,0x18,0x96,0x05,0x9a,0x07,0x12,0x80,0xe2,0xeb,0x27,0xb2,0x75,
    0x09,0x83,0x2c,0x1a,0x1b,0x6e,0x5a,0xa0,0x52,0x3b,0xd6,0xb3,0x29,0xe3,0x2f,0x84,
    0x53,0xd1,0x00,0xed,0x20,0xfc,0xb1,0x5b,0x6a,0xcb,0xbe,0x39,0x4a,0x4c,0x58,0xcf,
    0xd0,0xef,0xaa,0xfb,0x43,0x4d,0x33,0x85,0x45,0xf9,0x02,0x7f,0x50,0x3c,0x9f,0xa8,
    0x51,0xa3,0x40,0x8f,0x92,0x9d,0x38,0xf5,0xbc,0xb6,0xda,0x21,0x10,0xff,0xf3,0xd2,
    0xcd,0x0c,0x13,0xec,0x5f,0x97,0x44,0x17,0xc4,0xa7,0x7e,0x3d,0x64,0x5d,0x19,0x73,
    0x60,0x81,0x4f,0xdc,0x22,0x2a,0x90,0x88,0x46,0xee,0xb8,0x14,0xde,0x5e,0x0b,0xdb,
    0xe0,0x32,0x3a,0x0a,0x49,0x06,0x24,0x5c,0xc2,0xd3,0xac,0x62,0x91,0x95,0xe4,0x79,
    0xe7,0xc8,0x37,0x6d,0x8d,0xd5,0x4e,0xa9,0x6c,0x56,0xf4,0xea,0x65,0x7a,0xae,0x08,
    0xba,0x78,0x25,0x2e,0x1c,0xa6,0xb4,0xc6,0xe8,0xdd,0x74,0x1f,0x4b,0xbd,0x8b,0x8a,
    0x70,0x3e,0xb5,0x66,0x48,0x03,0xf6,0x0e,0x61,0x35,0x57,0xb9,0x86,0xc1,0x1d,0x9e,
    0xe1,0xf8,0x98,0x11,0x69,0xd9,0x8e,0x94,0x9b,0x1e,0x87,0xe9,0xce,0x55,0x28,0xdf,
    0x8c,0xa1,0x89,0x0d,0xbf,0xe6,0x42,0x68,0x41,0x99,0x2d,0x0f,0xb0,0x54,0xbb,0x16]
_INV = [0] * 256
for _i, _v in enumerate(_SBOX):
    _INV[_v] = _i
_RCON = [0x01,0x02,0x04,0x08,0x10,0x20,0x40,0x80,0x1b,0x36]


def _xt(a):
    a <<= 1
    return (a ^ 0x1B) & 0xFF if a & 0x100 else a


def _mul(a, b):
    r = 0
    for _ in range(8):
        if b & 1:
            r ^= a
        b >>= 1
        a = _xt(a)
    return r


def _expand(key, rounds):
    nk = len(key) // 4
    w = [list(key[4 * i:4 * i + 4]) for i in range(nk)]
    for i in range(nk, 4 * (rounds + 1)):
        t = list(w[i - 1])
        if i % nk == 0:
            t = t[1:] + t[:1]
            t = [_SBOX[b] for b in t]
            t[0] ^= _RCON[i // nk - 1]
        w.append([a ^ b for a, b in zip(w[i - nk], t)])
    return [sum(w[4 * r:4 * r + 4], []) for r in range(rounds + 1)]


def _add(a, b):
    return [x ^ y for x, y in zip(a, b)]


def _sr(s):
    return [s[0],s[5],s[10],s[15], s[4],s[9],s[14],s[3], s[8],s[13],s[2],s[7], s[12],s[1],s[6],s[11]]


def _isr(s):
    return [s[0],s[13],s[10],s[7], s[4],s[1],s[14],s[11], s[8],s[5],s[2],s[15], s[12],s[9],s[6],s[3]]


def _mc(s):
    o = []
    for c in range(4):
        a = s[4 * c:4 * c + 4]
        o += [_mul(a[0],2)^_mul(a[1],3)^a[2]^a[3],
              a[0]^_mul(a[1],2)^_mul(a[2],3)^a[3],
              a[0]^a[1]^_mul(a[2],2)^_mul(a[3],3),
              _mul(a[0],3)^a[1]^a[2]^_mul(a[3],2)]
    return o


def _imc(s):
    o = []
    for c in range(4):
        a = s[4 * c:4 * c + 4]
        o += [_mul(a[0],14)^_mul(a[1],11)^_mul(a[2],13)^_mul(a[3],9),
              _mul(a[0],9)^_mul(a[1],14)^_mul(a[2],11)^_mul(a[3],13),
              _mul(a[0],13)^_mul(a[1],9)^_mul(a[2],14)^_mul(a[3],11),
              _mul(a[0],11)^_mul(a[1],13)^_mul(a[2],9)^_mul(a[3],14)]
    return o


def aes5_cbc_decrypt(data, key, iv, rounds=5):
    rk = _expand(key, rounds)
    out = bytearray()
    prev = bytes(iv)
    for i in range(0, len(data) - len(data) % 16, 16):
        blk = data[i:i + 16]
        s = _add(list(blk), rk[rounds])
        for r in range(rounds - 1, 0, -1):
            s = [_INV[b] for b in _isr(s)]
            s = _add(s, rk[r])
            s = _imc(s)
        s = [_INV[b] for b in _isr(s)]
        s = _add(s, rk[0])
        out += bytes(a ^ b for a, b in zip(s, prev))
        prev = blk
    return bytes(out)


def cmd_verify(args):
    pkg = open(args.pkg, "rb").read()
    key = bytes.fromhex(args.key)
    if len(key) != 16:
        raise SystemExit("key 必须是 16 字节（32 个 hex 字符）")
    o = 0x2EC + args.index * 0x5C
    name = pkg[o:o + 12].split(b"\x00")[0].decode(errors="replace")
    rel, size, _unk, enc = struct.unpack_from("<IIII", pkg, o + 0x0C)
    sha = pkg[o + 0x1C:o + 0x3C].hex()
    iv = pkg[o + 0x3C:o + 0x4C]
    blob = pkg[0x200 + rel:0x200 + rel + size]
    for rounds in range(1, 11):
        pt = aes5_cbc_decrypt(blob, key, iv, rounds) if enc == 3 else blob
        h = hashlib.sha256(pt).hexdigest()
        ok = h == sha
        print(f"rounds={rounds:2d} {h} {'<== MATCH' if ok else ''}")
        if ok:
            print(f"\n命中：组件 {name}（index {args.index}），key={key.hex()}，rounds={rounds}")
            return
    print("都不匹配。这个 key 不对，或 S1 的容器算法不是 5 轮 AES-128-CBC。")



def cmd_info(args):
    """打印完整 USB 描述符，确认接口/端点/类，不发送任何读请求。"""
    import usb.core
    import usb.util
    lib = _find_libusb()
    print(f"libusb: {lib}")
    backend = _get_backend()
    if backend is None:
        print("没有可用的 libusb 后端"); return
    dev = usb.core.find(idVendor=args.vid, idProduct=args.pid, backend=backend)
    if dev is None:
        print(f"未找到 {args.vid:04x}:{args.pid:04x}"); return
    try:
        s = dev.serial_number
    except Exception:
        s = "?"
    print(f"设备 {args.vid:04x}:{args.pid:04x} bcdUSB={dev.bcdUSB:#06x} bcdDevice={dev.bcdDevice:#06x} serial={s}")
    for cfg in dev:
        print(f"配置 {cfg.bConfigurationValue}: bNumInterfaces={cfg.bNumInterfaces} bmAttributes={cfg.bmAttributes:#04x} bMaxPower={cfg.bMaxPower*2}mA")
        for intf in cfg:
            try:
                alt = intf.alternate_setting
            except Exception:
                alt = 0
            print(f"  接口 {intf.bInterfaceNumber}.{alt}: class={intf.bInterfaceClass:#04x} sub={intf.bInterfaceSubClass:#04x} proto={intf.bInterfaceProtocol:#04x} eps={intf.bNumEndpoints}")
            for ep in intf:
                print(f"    端点 {ep.bEndpointAddress:#04x} {usb.util.endpoint_direction(ep.bEndpointAddress)==usb.util.ENDPOINT_IN and 'IN' or 'OUT'} "
                      f"type={usb.util.endpoint_type(ep.bmAttributes)} maxpkt={ep.wMaxPacketSize} interval={ep.bInterval}")
    try:
        dev.set_configuration()
        print("set_configuration: ok")
    except Exception as e:
        print(f"set_configuration: {e}")
    for idx in (0, 1):
        try:
            r = dev.ctrl_transfer(0x40, 0, 0, idx, b"", timeout=args.timeout)
            print(f"ctrl_transfer(0x40,0,0,wIndex={idx}): ok ({r})")
        except Exception as e:
            print(f"ctrl_transfer(0x40,0,0,wIndex={idx}): {e}")


SAFE_ADDRS = [0x80000000, 0x40000000, 0x00000000, 0x06280000, 0x06318000,
              0x86280000, 0x86318000, 0xC0000000, 0xA0000000]



def _read_frame(addr, window):
    p = bytearray(FRAME)
    p[0], p[1], p[2], p[3] = 0x01, 0x00, 0xFF, 0x5C
    p[4:8] = struct.pack("<I", addr & 0xFFFFFFFF)
    p[8:12] = struct.pack("<I", (addr + window) & 0xFFFFFFFF)
    p[FRAME - 2] = sum(p[1:FRAME - 2]) & 0xFF
    p[FRAME - 1] = 0x00
    return bytes(p)


def cmd_raw(args):
    """诊断：对一组地址发 0x5C 读，逐段收集并打印长度/头尾，不假设帧长、不假设时序。"""
    addrs = [int(x, 0) for x in str(args.addr).split(",")]
    usb = ServiceUSB(VID, PID, timeout_ms=args.timeout, ep_in=args.ep_in, ep_out=args.ep_out)
    dev, ep_out, ep_in = usb.dev, usb.ep_out, usb.ep_in
    print(f"ep_out=0x{ep_out:02X} ep_in=0x{ep_in:02X} window={args.window:#x} mode={args.mode}")
    for addr in addrs:
        print(f"--- {addr:#010x} ---", flush=True)
        try:
            dev.ctrl_transfer(0x40, 0, 0, 0, 0, timeout=args.timeout)
            dev.write(ep_out, _read_frame(addr, args.window), timeout=args.timeout)
        except Exception as e:  # noqa: BLE001
            print(f"  写失败: {e}", flush=True)
            break
        data = b""
        if args.mode == "status":
            try:
                st = bytes(dev.read(ep_in, 1, timeout=args.timeout))
                print(f"  status={st.hex()}", flush=True)
            except Exception as e:  # noqa: BLE001
                print(f"  status 读失败: {e}", flush=True)
            try:
                dev.ctrl_transfer(0x40, 0, 0, 1, 0, timeout=args.timeout)
            except Exception as e:  # noqa: BLE001
                print(f"  doorbell 失败: {e}", flush=True)
        elif args.mode == "auto":
            try:
                b = bytes(dev.read(ep_in, args.max_read, timeout=args.spontaneous_ms))
                data += b
                print(f"  自发到达 {len(b)} 字节: {b[:32].hex()}", flush=True)
            except Exception:  # noqa: BLE001
                print("  自发无数据", flush=True)
            try:
                dev.ctrl_transfer(0x40, 0, 0, 1, 0, timeout=args.timeout)
            except Exception as e:  # noqa: BLE001
                print(f"  doorbell 失败: {e}", flush=True)
        total_rounds = args.max_chunks
        for i in range(total_rounds):
            try:
                b = bytes(dev.read(ep_in, args.max_read, timeout=args.chunk_ms))
            except Exception as e:  # noqa: BLE001
                if i == 0:
                    print(f"  chunk0 读失败: {e}", flush=True)
                break
            if not b:
                break
            data += b
            print(f"  chunk{i}: {len(b)} 字节", flush=True)
            if len(data) >= args.window + 8:
                break
        try:
            dev.read(ep_in, args.max_read, timeout=80)
        except Exception:
            pass
        print(f"  共 {len(data)} 字节 head={data[:16].hex()} tail={data[-8:].hex() if len(data) >= 8 else data.hex()}", flush=True)
        for off in range(0, min(len(data), 0x40), 16):
            print(f"   {off:04x}: {data[off:off+16].hex(' ')}", flush=True)
        time.sleep(args.pause_ms / 1000.0)
    usb.close()


def cmd_try(args):
    """用 0x5C 读帧试一组地址，判断协议是否通、映射在哪。"""
    addrs = [int(x, 0) for x in args.addr.split(",")] if args.addr else SAFE_ADDRS
    usb = ServiceUSB(args.vid, args.pid, timeout_ms=args.timeout, ep_in=args.ep_in, ep_out=args.ep_out)
    try:
        for a in addrs:
            try:
                r = usb.read_block(a, retries=args.retries)
            except Exception as e:  # noqa: BLE001
                print(f"{a:#010x}: 失败 {e}")
                if args.reset:
                    print("尝试 USB reset 恢复…")
                    try:
                        usb.dev.reset()
                        usb.dev.set_configuration()
                        usb.usb_util.claim_interface(usb.dev, 0)
                        usb._discover_endpoints()
                        print("reset 完成")
                    except Exception as e2:  # noqa: BLE001
                        print(f"reset 失败：{e2}")
                        break
                continue
            print(f"{a:#010x}: {len(r)} 字节 {r[:16].hex()}")
            if args.out:
                import pathlib
                pathlib.Path(args.out).mkdir(parents=True, exist_ok=True)
                pathlib.Path(args.out, f"{a:08x}.bin").write_bytes(r)
    finally:
        usb.close()


def cmd_list(args):
    print(f"libusb: {_find_libusb()}")
    list_devices()


def main():
    ap = argparse.ArgumentParser(description="Lumix 服务模式 RAM 转储与密钥定位")
    sub = ap.add_subparsers(dest="cmd", required=True)

    inf = sub.add_parser("info", help="打印完整 USB 描述符（不读内存）")
    inf.add_argument("--vid", type=lambda x: int(x, 0), default=VID)
    inf.add_argument("--pid", type=lambda x: int(x, 0), default=PID)
    inf.add_argument("--timeout", type=int, default=1000)
    inf.set_defaults(func=cmd_info)

    rw = sub.add_parser("raw", help="诊断：读一组地址并打印原始回复")
    rw.add_argument("--addr", default="0x80000000", help="逗号分隔")
    rw.add_argument("--window", type=lambda v: int(v, 0), default=1024)
    rw.add_argument("--mode", choices=["status", "auto", "plain"], default="auto")
    rw.add_argument("--spontaneous-ms", type=int, default=400)
    rw.add_argument("--chunk-ms", type=int, default=250)
    rw.add_argument("--max-chunks", type=int, default=8)
    rw.add_argument("--max-read", type=int, default=8192)
    rw.add_argument("--pause-ms", type=int, default=150)
    rw.add_argument("--timeout", type=int, default=1500)
    rw.add_argument("--ep-in", type=lambda x: int(x, 0), default=None)
    rw.add_argument("--ep-out", type=lambda x: int(x, 0), default=None)
    rw.set_defaults(func=cmd_raw)

    tr = sub.add_parser("try", help="用 0x5C 读帧试一组地址")
    tr.add_argument("--addr", help="逗号分隔地址，缺省用内置安全地址表")
    tr.add_argument("--timeout", type=int, default=1500)
    tr.add_argument("--retries", type=int, default=1)
    tr.add_argument("--reset", action="store_true", help="失败时尝试 USB reset 恢复")
    tr.add_argument("--out", help="把读到的块存到这个目录")
    tr.add_argument("--ep-in", type=lambda x: int(x, 0), default=None)
    tr.add_argument("--ep-out", type=lambda x: int(x, 0), default=None)
    tr.add_argument("--vid", type=lambda x: int(x, 0), default=VID)
    tr.add_argument("--pid", type=lambda x: int(x, 0), default=PID)
    tr.set_defaults(func=cmd_try)

    ls = sub.add_parser("list", help="列出 USB 设备，确认相机是否处于服务模式")
    ls.set_defaults(func=cmd_list)

    p = sub.add_parser("probe", help="粗扫内存窗口")
    p.add_argument("--start", type=lambda x: int(x, 0), default=0x80000000)
    p.add_argument("--end", type=lambda x: int(x, 0), default=0xA0000000)
    p.add_argument("--step", type=lambda x: int(x, 0), default=0x100000)
    p.add_argument("--span", type=int, default=32)
    p.add_argument("--ep-in", type=lambda x: int(x, 0), default=None)
    p.add_argument("--ep-out", type=lambda x: int(x, 0), default=None)
    p.add_argument("--vid", type=lambda x: int(x, 0), default=VID)
    p.add_argument("--pid", type=lambda x: int(x, 0), default=PID)
    p.set_defaults(func=cmd_probe)

    d = sub.add_parser("dump", help="按 1 KiB 粒度转储到文件")
    d.add_argument("--start", type=lambda x: int(x, 0), required=True)
    d.add_argument("--size", type=lambda x: int(x, 0), required=True)
    d.add_argument("--out", required=True)
    d.add_argument("--resume", action="store_true")
    d.add_argument("--ep-in", type=lambda x: int(x, 0), default=None)
    d.add_argument("--ep-out", type=lambda x: int(x, 0), default=None)
    d.add_argument("--vid", type=lambda x: int(x, 0), default=VID)
    d.add_argument("--pid", type=lambda x: int(x, 0), default=PID)
    d.set_defaults(func=cmd_dump)

    f = sub.add_parser("findkey", help="在转储里找 S 盒/密钥表与候选 key，可直接用官方包判定")
    f.add_argument("--file", required=True)
    f.add_argument("--base", type=lambda x: int(x, 0), default=0)
    f.add_argument("--window", type=lambda x: int(x, 0), default=0x2000)
    f.add_argument("--pkg", help="官方包；给了就会自动逐个候选去判定")
    f.add_argument("--index", type=int, default=0, help="用哪个组件做判定（默认 loader1）")
    f.set_defaults(func=cmd_findkey)

    v = sub.add_parser("verify", help="用官方包当判定器验证候选 key")
    v.add_argument("--key", required=True)
    v.add_argument("--pkg", required=True)
    v.add_argument("--index", type=int, default=0)
    v.set_defaults(func=cmd_verify)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
