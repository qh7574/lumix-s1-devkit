# S1 Graphics Discovery Successor — Short Design

## Intent
Repair the verified production-entry discovery gap so the accepted source1 lifecycle factory can import the canonical `graphics_hle` module under the real StartupGuard when the guest launcher starts with its production-like search path. The purpose is to clear the currently reproduced pre-payload blocker without changing historical evidence or guest behavior.

## Goals
- Add a new immutable lifecycle successor wrapper; leave v14, the accepted lifecycle core, guard, bridge, launcher history, and consumed case byte-identical.
- Before delegating to the exact inherited `_source1_factory`, establish the canonical display directory as an explicit workspace-contained `sys.path` entry.
- Preserve the real guard's origin checks, module identities, execution receipts, exception identity, and teardown semantics.
- Add an offline regression that first fails against the unchanged factory and then passes against the successor using the actual StartupGuard and actual lifecycle factory.
- Keep all diagnostics under workspace `_scratch`; bind any future freeze/admission to the then-current Git HEAD and a new case.

## Non-goals / anti-goals
- Do not construct the mirror or invoke guest/native graphics operations in the import-path regression.
- Do not modify guest business state, use a real camera, reuse the consumed v14 case, or claim boot acceptance from offline tests.
- Do not patch frozen v14, refresh historical hashes, alter guard policy, add broad finder behavior, clean/reset/stage inherited changes, or weaken any acceptance criterion.

## Approaches Considered
- **A — Immutable lifecycle wrapper (selected by user):** subclass the existing lifecycle bridge, establish the pinned canonical display path at the source1 factory boundary, then delegate unchanged. Narrowest scope; adds one successor source and its hash binding.
- **B — Graphics bridge successor:** change path setup inside the graphics bridge/guard scope. More centralized, but broadens the guard integration surface and risks changing import-hook semantics.
- **C — No implementation:** retain RED evidence only. Safest but leaves the user's boot objective blocked at the known import failure.

## Constraints and Design
The wrapper must authenticate and load the exact existing lifecycle source by fixed path and SHA, and its generated launcher bootstrap must bind to the wrapper's own exact source bytes. The wrapper may only append/insert the canonical display directory after verifying it is the expected workspace path and not a symlink; it must preserve existing search-path entries and restore any temporary path change on both success and exception. The implementation must confirm through tests that authenticated HLE and mirror receipts are emitted in order and that hooks, path and module cache are restored after scope exit. No launcher or QEMU execution occurs until successor regression, source checkpoint, fresh freeze and live admission gates are complete.

## Remaining Work
Implement only after this design is approved: write the clean-path test first and observe expected failure, create the immutable wrapper, verify RED→GREEN and relevant inherited tests, perform a new safe-point audit, then design/freeze/admit a single fresh successor case. Runtime acceptance remains the complete stock PASS contract, not import success.
