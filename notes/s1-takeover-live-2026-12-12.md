# S1 takeover, 2026-12-12

The user authorized safe local implementation, tests, QEMU runs, closure and local commits on main. The immediate objective is a complete stock cold boot, followed by the existing ten-run baseline and third-party comparison protocol.

## Graphics discovery checkpoint

The full real LifecycleBridge next_request/run regression reproduced graphics_hle discovery failure against unchanged fix01. The fix02 subclass temporarily exposes the canonical display directory while the inherited guarded factory imports its authenticated modules. It inherits fix01 completion sealing. Generated launcher changes are limited to the bootstrap path and digest.

The successor regression passed 4/4. An independent reviewer also ran 4/4, verified completion method object identity, exact bootstrap replacement, and exception/path restoration. The first successor run exposed a test expectation issue: poisoned cache is correctly rejected at guard entry, before bridge.run. The assertion was corrected and the original failed receipt retained. The tests simulate external install/finalize and interrupt at the timing executor before guest payload execution.

The fresh v15 candidate reuses v14 admission, worker and owner logic in a new output scope. Its fresh-owner finalizer first performs the authenticated historical transformation and then retargets only the controller bootstrap to fix02. The fixed successor SHA is included in source closure. v14's frozen source and consumed case remain historical inputs.

Current stock counts are cold36, storage PASS19 / INCONCLUSIVE17 / FAIL0, complete PASS0. No v15 QEMU has started at this checkpoint. Integration verification, captured identity, final freeze and live gates precede the next fresh run. The case label is case-actual38-next01; labels and proven cold counts are separate.

## v15 terminal result and migration handoff

The final affected integration suite passed 24/24 against 491 unchanged captured source members. The independent v15 delta review accepted the actual worker-to-fresh-owner-to-fix02 route. Freeze exited 0 in 1088.950 seconds and verified 909 archived members and 42 external dependencies. Prepare and preflight passed, with 902 inputs and no mismatches or owner conflicts.

The fresh QEMU instance was independently observed with owner/controller/QEMU PIDs 7284/7372/7377 and matching case media and parentage. It reached APU 0100 and LIVE_READY. Request001 was accepted but did not produce a completion before the host owner deadline. The initial span recorded no transport stops, runs, response events or bindings. No rendered frame or constructor-success receipt was obtained. Thus the new discovery fix has offline regression evidence, but its live success remains unproven.

The unique run returned INCONCLUSIVE. After terminal timeout, quit002 was queued once under the request lock, with no replay of request001. The controller did not consume quit002 during the 120-second cleanup window. Exact boot/PID/start_ticks/argv identities were rechecked before SIGTERM to QEMU and controller. The owner subsequently exited. The close receipt confirms all original processes gone; snapshot_ok=false and quit_accepted=false. This is migration cleanup and does not satisfy the normal successful snapshot/quit acceptance gate.

Updated supplementary counts are cold37, storage PASS19 / INCONCLUSIVE18 / FAIL0 / PENDING0, complete PASS0. The historical case labels differ from proven cold numbering. Existing histories are preserved; v15 adds one separately evidenced attempt.

The user selected storage migration before another run. The external E drive uses exFAT through WSL 9p, and the process samples repeatedly showed p9_client_rpc waits. Project logical file sizes total 230573193410 bytes (214.74 GiB, 81210 files at measurement), while Ubuntu's ext4.vhdx is 18742247424 bytes (17.45 GiB). The current owner timeout cannot be attributed solely to storage without a controlled comparison. After migration, verify the same fix and complete source1 before adding more diagnostic layers. See s1-storage-migration-2026-12-12.md.

## Cold 38 on ext4, v16 case-actual39-next01

Run head 588a727. Freeze dropped from 1088.95 to 104.73 seconds, prepare to 23.64 and preflight to 48.58. All 902 preflight inputs passed. The live controller reached APU 0100, LIVE_READY, eglGetDisplay and vgDrawPath. The graphics import blocker is cleared on this run. No swap or frame was recorded before the owner request 001 deadline. Storage remains inconclusive. Subsequent controller writes through RENDER_API 100 occurred during retention and are not a PASS. Unique quit 002 remained queued after 120 seconds. PID, boot and argv checked SIGTERM closed QEMU and controller. Owner exited. No snapshot was obtained.

The project bind uses ext4, but 144 of 200 sampled controller syscall observations were newfstatat on /mnt/e or /mnt/e/Project, still 9p. In a private mount namespace with ext4 ancestors a 1000-iteration Path.cwd().resolve() control took 0.068 seconds versus 0.652 outside. This isolates a cost, not the whole timeout. Next run retains the same guest and budgets with private ext4 ancestors.

Cumulative cold 38, storage PASS 19, INCONCLUSIVE 19, confirmed failure 0, complete baseline PASS 0. Evidence and frozen source recovery are in tools/s1_baseline/recovery/cold38-v16-ext4.tar.gz.

## Cold 39, private ext4 ancestors, v17 case-actual40-next01

Run head 67a1873. Freeze 66.03 seconds, 902 preflight inputs OK. The real first swap recorded 273 graphics calls and a visually checked Please set the time zone / Set prompt. Commands 1 through 7 returned successfully. The first frame uses the existing model and display sync fixtures. No verified HUD or date save.

Command 8 call 729 took 5.251 seconds. At the ninth check 4.856 seconds remained of the original ten, below the required fixed five. 46 synchronous serializations took 2.140 seconds and file lifecycle 1.820 seconds. Eight actual step calls used under 0.007 seconds. The startup endpoint appeared but the target RPC was not observed. The diagnosis is a host observation timeout, not proof of a guest failure.

Command 9 snapshot reported success. Additional snapshot request 010 was accepted without a completion. Shutdown receipt is incomplete and quit unconfirmed. Later checks on the same Linux boot found none of the original three PIDs. Cause of exit unproven. No further requests issued. Evidence in tools/s1_baseline/recovery/cold39-v17-first-frame.tar.gz.

Cold 39, storage 19 PASS / 20 INCONCLUSIVE / 0 confirmed failures. Complete PASS 0. Continue by reducing synchronous serialization and file overhead while preserving every save and the deadlines.

## Cold 40, v18 case-actual41-next01

Run head ac13933. First frame SHA-256 3af92d84dacbdd1280910d28608a8a7493f61332242bfcb7338dbc58f5e8eead matched cold 39. First six requests returned successfully. Command 7 call 628 stopped with 4.988673 seconds remaining at the ninth step check. Its 46 serializations and file lifecycles used 1.687 and 1.809 seconds. The new command 8 writer therefore only surrounded fallback snapshot 008 and was never exercised by the intended observe workload. No claim of improvement. Extra snapshot request 009 accepted without completion, owner closure not verified. Same Linux boot, original process IDs absent when checked. Source and timing archive in tools/s1_baseline/recovery/cold40-v18-frame.tar.gz. Concurrent file verification was running during part of the diagnostic.

Cumulative cold 40, storage 19 PASS / 21 INCONCLUSIVE / 0 confirmed failures, complete PASS 0. Target both source5 and observe by stage on the successor. Preserve the full save cadence.

## Cold 41, v19 case-actual42-next01

Launch HEAD 0e536f9. First boot after verified E cleanup. Private tmpfs parent paths and the ext4 checkout passed 902 preflight inputs. The first swap image matched cold 39 and 40. Command 7 returned successfully. Command 8 call 729 reached 17 steps, with the 18th refused at 4.729 seconds remaining. Its 91 complete span saves used 1.711 seconds in serialization and 0.953 in file operations. The DFS op52 entry and initialization return were observed. No op29 completion. Command 9 returned, extra 010 accepted without completion. All three original PIDs absent on the same boot; orderly quit unconfirmed. Cold 41, storage PASS 19 / INCONCLUSIVE 22 / confirmed failures 0, full PASS 0. See tools/s1_baseline/recovery/cold41-v19-init52.tar.gz.
