<callout emoji="🌉">
**状态：运行中。** 验证跨镜头首帧不能只写在 Prompt 里，而应由上一镜已验收末帧硬锁。
</callout>

# 假设

EXP-0006 的 S02A 第一帧人物已经在室内，证明 R2V 的 `continuity_in` 是软约束。对于“门外 → 跨门槛 → 门内”这类物理过渡，导演调度层需要把上一镜已通过的真实末帧送入 FL2VA 的 `first_frame`，让模型从那一帧严格开始。

# 单变量设计

- 上一镜来源：EXP-0005 已通过的 S01，精确抽取第 123 帧。
- 模型：`minimax_h3_fl2va_pruned_int8_convrot.safetensors`。
- 时长：3.75 秒 / 90 帧。
- 摄影机改为延续 S01 的室外人行道机位，摄影机不穿门；人物从门外进入，下一镜再切室内。
- Prompt Compiler 继续使用 Action Beats、Camera、Continuity 和 Pass/Fail，但不再挂角色/室内参考图，身份与起始构图由硬首帧承担。
- seed、25 steps、采样器和输出尺寸不变。

# 硬门槛

1. 第 0 帧必须与 S01 已验收末帧一致：人物在门外、右手触门把、红伞打开。
2. 门只能绕固定铰链向内开启。
3. 人物用两个自然步伐跨过门槛，红伞不能穿过门框。
4. 末帧从室外看见人物已经在室内，门仍部分开启。
5. 人物脸、发型、炭灰外套和红伞不得改变。

# 产物

- 首帧：`S01_take001_last.png`
- 工作流：`workflows/api/exp0007_s02a_i2v_bridge.json`
- 构建器：`tools/build_i2v_bridge_workflow.py`
