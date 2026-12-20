# GPU-031–038 源码固定清单

S0 提交前检查：工作区 `/home/qh7574/projects/S1`，分支 `main`，HEAD `84a8c5b`；暂存区为空。以下是本次固定的 GPU-031 至 GPU-038 有效源码、runner 依赖、必要测试及实测记录的 SHA256。未提交构建输出或 VM 生成物。

explore-123 实际入口使用的设备版本是 GPU-035，GPU-038 为 runner 编号。冻结二进制 `device-build-001/gpu-035/qemu-system-arm` SHA256=`a0c5e116877e233a20d23e62e4eeb4be30a2650f63a52fdea1c0bd171ccd0aff`；对应 `build.json` SHA256=`fc14291d43834aed6c867b10256020a1ddc3937691238651a11911256c983654`；explore-123 的 `native-manifest.json` SHA256=`bea06f45144c20f185b3b33c8a9c486fd0ff143b1183de331266dd856c817738`。该 case 的 `vm/qemu-trace.log` SHA256=`0bb570d552269d7e13a291b33bafa7286e1cc2be778b860ec6d6a93fdb1d5166`。

| 路径 | SHA256 |
| --- | --- |
| `tools/s1_explore/s1_gpu.c` | `48bce81899cb686f77fefb69b42654c3e2de3dce7e75f457be9f7c5aaff25943` |
| `tools/s1_explore/build_gpu031.py` | `bda542a01355931afa471d1827348fac4176a543f570ad74cc5c8ba065f3da8c` |
| `tools/s1_explore/build_gpu035.py` | `11bc639b3b15d2eb2adbb00937279d2b469015972537556c6a51aeedafc66837` |
| `tools/s1_explore/gpu031_flow.py` | `70a22178a6bdf866ba637fffcd708a25f7baf6626b52bf2fcdb48c5c16442619` |
| `tools/s1_explore/gpu031_menu.py` | `fbc29c7d852b11a899b7d59a75a0a55b8ef8686208b90add27d78916ee311d2c` |
| `tools/s1_explore/gpu031_probe.py` | `dd10695b6e5469e528ec503d565c1687de9f344cfe7a7a546bd3d98d7673db8a` |
| `tools/s1_explore/gpu031_surface.py` | `cccbc54ff8a4a9f2785cfe1ac83726c3350c69a3ac8faa8592b4f27d76f34978` |
| `tools/s1_explore/gpu032_flow.py` | `3a03262a198a8737208dd4daaadc3edf3002d57e86b9b51cd8a404e4b5cdba18` |
| `tools/s1_explore/gpu032_probe.py` | `b70737762839b664ffe6c37ae04f08ec9d12d217d6df621e052d403965393a45` |
| `tools/s1_explore/gpu033_flow.py` | `766ffc7f7a951e5992128a7c9bb52c3bd4f26fcc7b160a63008a92e9759c7559` |
| `tools/s1_explore/gpu033_probe.py` | `285a79282ceb75de07b6ec42d923b448bc62300c7cda7cd574a1f8c1717d4739` |
| `tools/s1_explore/gpu034_flow.py` | `b9fdcdc5dd13e63c00900d69063d33671629635733c060e4fef15b2bfe943710` |
| `tools/s1_explore/gpu034_probe.py` | `d7e8d4ce806d458daf881a341222489d8a10d4cb14be7b88a82fcdd5b456a0d5` |
| `tools/s1_explore/gpu035_probe.py` | `d6f17dba4228000c9abe8e1ab6b3db15ed781402ae2800d831cd13676796035b` |
| `tools/s1_explore/gpu035_surface_probe.py` | `6831c31c58840914876b2c2fe89e8fa11065e539ff5b9dfb54898c8fe03bebbb` |
| `tools/s1_explore/gpu036_probe.py` | `1768ea034853ea187b4f844ce41832264271733478ff0b38d3d53ca638d5695f` |
| `tools/s1_explore/gpu036_region.py` | `e28d6f6656699826774ef5897d3b2eddb2f9c74bb9f8a452d6e5461ff2a66c0b` |
| `tools/s1_explore/gpu036_surface.py` | `a7f2ba8a2df6c93abf6f6fdaf91711f56b1d89729e89dc21b27ac8573dd09960` |
| `tools/s1_explore/gpu037_flow.py` | `25372991868cba16eec009fe4c1e388140de0a440d280faa0a36e2bbb310d7f7` |
| `tools/s1_explore/gpu037_probe.py` | `2462a885687e2d55dc0dac18afcc38898e2a68e0610be56b8e9695ac3423c5a2` |
| `tools/s1_explore/gpu038_probe.py` | `637861ec8cd485a45e04e62c1a51639e73b40f7b66b51a64d1b29b8f049b174f` |
| `tools/s1_explore/gpu038_storage.py` | `1c62b31a0310903e2139efce77e8e8f39c94f6720ad22e8fe36ca0965f79b3af` |
| `tools/s1_explore/gpu038_task293.py` | `74cfec3ddc523a2bfed7e202a415e5a9527669dffb707c864a878855090ab540` |
| `tools/s1_explore/test_gpu031_flow.py` | `d9e99f93777e570437f7f54e4e457746458b4add5fa57e16901bc83249535302` |
| `tools/s1_explore/test_gpu031_menu.py` | `8357529fd8f5e8e1a8942db8e354350fa78d67851ccb4932899b38bc857ae425` |
| `tools/s1_explore/test_gpu031_surface.py` | `3e27aecc3437fe0403e953174c206c0946a4bf4ebe37d7a4fbeb10546d26c868` |
| `tools/s1_explore/test_gpu032_flow.py` | `dd2e637e82bfbbf3cf908a762e895243fc5093c2998a0351aea4725e08018b4e` |
| `tools/s1_explore/test_gpu033_flow.py` | `9d0f2f7c0188dccb3e69cab13a517913f7529f7ecd11e7d19d67e9246c9d56ba` |
| `tools/s1_explore/test_gpu033_probe.py` | `cebeec875916f7e95352b403f98e9eccbb6c38195dd57e253ca1c4487bce1bb2` |
| `tools/s1_explore/test_gpu034_flow.py` | `3f69301eefc70666a7ff2f2bec7a7542ef377a2a235a47069571f37a65d7a681` |
| `tools/s1_explore/test_gpu034_probe.py` | `a25d2b498ad2b09f6c90d02d412f2880b40bd796bfa1c95f60150dace971086e` |
| `tools/s1_explore/test_gpu035_tiles.py` | `6137bd0bec7ec6922367fa62853533049e623c95f591910ba58593d84a8a6b98` |
| `tools/s1_explore/test_gpu036_observers.py` | `c2e093e82d2832d56a755ca90d844d3c13f1b0fa5660e7e4727d86b81a47de04` |
| `tools/s1_explore/test_gpu037_flow.py` | `9c48abbb31eba0dd97cb5acf6346f17846f5cede73dc6f2d943120b14312e196` |
| `tools/s1_explore/test_gpu038_probe.py` | `e3c8e03bc46ff84829ca42dfb269877c044e7818ceaaa1601e37d350fded945c` |
| `tools/s1_explore/test_menu_adc.py` | `ab8665e75d8c99b3251bcdbb2399021be2308bb1ceee297f2c24f51b9e04bf3d` |
| `notes/s1-gpu031-execution.md` | `23df8304c0cb75e32f0093d064b47833d5c232149a59ff305648274e262089b6` |
| `notes/s1-gpu032-execution.md` | `9afb7272cf4032e0eb697fff86f96e3cf91d085c1d7fd869307cc655ea933926` |
| `notes/s1-exploration-progress.md` | `ead03f4f6f78d0ddf9d357423372dde38df66ea58c2507038721f183850726d8` |

114–123 的逐 case 证据仍以 `_scratch/s1-explore/explore-NNN/` 的冻结原件和两份执行记录为准。本清单只固定提交候选源码，不修改历史运行证据。
