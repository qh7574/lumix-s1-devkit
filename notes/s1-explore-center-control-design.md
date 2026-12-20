# 探索控制器将 Enter 映射到 CENTER：设计草案

## 目标

让现有 `key` 请求中的 `enter` 作用于固定 QEMU 的 `s1-center-key-released` QOM 输入，使探索控制器使用与 S1 原厂按键扫描器相同的物理输入路径，同时保留结果不明时不重放的既有请求语义。

## 方案

- 请求格式不变。`enter/down=true` 是一次有界 CENTER 脉冲：先要求最近两次不同 tick 的原厂完成扫描证明 CENTER 已释放，再验证 UI route index/handler 已就绪；通过 QOM 将 CENTER 拉低；只沿原厂扫描/router 停点推进，最多 16 个扫描 tick；检测到原厂 dispatcher 的 CENTER 调用后，在 `finally` 通过 QOM 释放。
- `enter/down=false` 只执行释放并等待/验证两次完成扫描，不触发按压。
- 返回收据包含起止 tick、GPIO/raw/logical、已观察的原厂边界、是否到达 dispatcher、以及释放后的扫描证据。dispatcher 到达不等价于页面接受或画面变化。
- 任一 QOM、RSP、扫描、收据或边界验证异常均标记 outcome unknown 并终止该 case；不重试按下、不重复 request id。即使按下后异常，释放动作仍必须尽力执行；如果释放状态无法确认，停止 guest 并将其视为未知输入状态。
- 除 `enter` 外的允许键保持现有通用 QMP qcode 行为，且不把它们作为 S1 原厂 GPIO 消费证明。

## 边界与验证

不改 frozen launcher 输入或历史 case。适配器只接固定 QEMU 的 QOM 与原厂扫描/路由证据；不清 filter mask、不写事件队列、不借 CLI 注入。先为 Enter 映射、成功 pulse 收据、dispatch 超界、异常后 release 与 unknown/不重放编写离线测试，观察测试按预期失败后再实现。测试通过后再做源码审阅与限定文件提交；不启动 QEMU，因此运行时真实消费仍须未来新 case 验证。

## 待确认

请批准此设计后再进入实现。