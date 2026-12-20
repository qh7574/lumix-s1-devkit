# GPU080 service phase readiness and completion contract

更新时间：2026-12-20。本文只使用已保存的 stock ELF、DFS trace 和 controller log；没有启动 VM、增加 probe 或写入 Guest。

## Evidence identity

- The stock `stock-dfs.elf` used by case-005 has SHA256 `bd9ac46a70ac37f8e77ef4472cc752a5c6e6c298a5a1fff869a254c33cc2a4d1`.
- The machine readable producer audit is `_scratch/s1-baseline-gpu080/case-005/guest/status5-producer-analysis.json`, SHA256 `7b6677cf8a8e7d75f783a52963d640505ed331f91ea5d349065cec7348cd7d98`.
- Cases 002, 003, 004 and 005 preserve the same response sequence: command 41 returns `0`, command 3 returns `A00A`, command 4 returns `A002`, and a later command 41 returns `A007`. Case 004 and case 005 passive op29 entry records read service status 1 and then 5.

## Dispatcher and completion path

At `0x1c3bc`, the ARM computed jump uses PC `0x1c3c4`. For command `0x29` (decimal 41), the `value - 1` index selects the table word at `0x1c464`, whose target is `0x1c9e8`. The adjacent word at `0x1c460` targets `0x1ca04`; that earlier address in the audit was an off by one table word. The raw audit is retained unchanged.

The command 41 handler at `0x1c9e8` reads the request fields, calls op29 at `0x16cf8`, receives the result at `0x1c9fc`, and returns through the common dispatcher path at `0x1c540`. The saved trace records this chain for the first request: op29 entry, lower operation, `0x1660c` lower-operation return, `0x1c9fc` return with zero, and the controller `PAIRED_RESPONSE` with status zero.

That zero is the completion of this op29/RPC invocation. The dispatcher return and the outer paired response do not prove that the service record remains ready for another command 41. The later command 3 and command 4 responses, followed by the second command 41 response, are part of the same observed service lifetime and remain in the strict ledger.

## Service readiness path

Op29 computes the service record from the request index and reads `record + 0xb4` at `0x16d98`. A status greater than 2 branches at `0x16d9c–0x16da0` to `0x16e88`, which returns `0xA007`. The saved second entry reads status 5 and returns `0xA007` without entering the lower device operation again.

The first entry reads status 1 and reaches `0x16e34 BL 0x16534`. Inside `0x16534`, the `0x16c18–0x16c58` path can write status 5 to the same record (`strb #5` at `0x16c58`) before the outer op29 return. The trace does not stop at `0x16c18` or `0x16c58`, so this is a statically identified path consistent with the repeated transaction order. It is not a dynamic instruction level write capture and does not uniquely identify the earliest runtime writer.

Command 3 and command 4 have separate stock handlers. Their handlers first inspect the service state and return `A00A` when the state 5 phase gate is not satisfied. Their state 5 recovery paths can continue into a lower operation; the observed `A002` is the mapped recovery result for that phase. This explains why `A00A/A002` must be treated as later service phase responses rather than folded into the preceding command 41 zero.

## Contract conclusion

The established contract is:

1. Command 41 status `0` completes the invoked op29/RPC request.
2. Service readiness for the following service phase is represented by the service record state and the command specific state gates.
3. A later command 41 entered with state 5 is a real service rejection and returns `A007` through the stock op29 path.
4. The later `A007` is retained as a matching nonzero transaction. Filtering it, clearing state 5, or reordering requests would change the Guest protocol and invalidate the evidence.

The existing adapter only observes and records the stock path. The existing disassembly and trace prove no unfrozen startup order or adapter runtime fix that changes the Guest result. The formal state remains G2 `INCOMPLETE/matching_transaction_nonzero_status`, QMP quit ACK `unknown`, formal PASS `0`.
