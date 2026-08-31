# H3 Director v4 性能架构

目标是缩短“得到可用一分钟成片”的墙钟时间，而不是单纯缩短一次采样。最终画质参数保持 864×480、25 steps；速度来自模型常驻、低成本语义预演、精确缓存和单镜重试边界。

## 双通道执行

```text
剧本 / 角色库 / 场景库
          ↓
原子镜头合同 + 确定性指纹
          ↓
Draft：640×352 / 12 steps / 模型常驻
          ↓ 只检查人物、场景、轴线、动作、剧情状态
不通过 → 只修改并重跑该镜头
          ↓ 通过
Final：864×480 / 25 steps / 模型常驻
          ↓ 最终细节与物理验收
accepted_takes.json → 精确复用 → 增量总装
```

FL2V 首尾帧物理转场不走低清预演，直接在最终档验证。被合同质量门阻断的镜头不会进入 GPU 队列。

## 5090 默认策略

- `clear_vram_between_segments=false`：让 ComfyUI 自己按压力管理模型；EXP-0015 在 RTX 5090 32GB、864×480、四镜头连续执行下稳定。
- `liveTaePreview=false`：生产时不执行逐 step TAE，也不把完整镜头编码为逐帧 JPEG 回传。需要诊断时可临时开启。
- 最终档固定 25 steps。20 steps 在同 seed A/B 中改变了雨伞初态和人物姿态，不能作为全局默认；18 steps 仍待更多高风险镜头验证。
- 若更高分辨率、Refine 或超长上下文出现 OOM，单次任务可回退 `clear_vram_between_segments=true`，不改变 Prompt 和质量参数。

## 增量缓存

`tools/build_speed_plan.py` 为 Draft 和 Final 分别计算 SHA-256 指纹。Final 指纹覆盖模型、Prompt、参考图绑定、seed、采样器、分辨率、帧数与 steps；输出文件名不参与指纹。只有指纹一致且选定 clip 存在时才标记 `REUSE_ACCEPTED`。

主要文件：

- `production/speed/speed_plan.json`：每镜调度动作、两档 workflow、指纹和估时。
- `production/speed/accepted_takes.json`：已验收成片登记表。
- `tools/register_accepted_take.py`：质量门通过后登记 clip、最终指纹与文件 SHA-256；下一次重建计划会自动复用。
- `workflows/ui/H3D_v4_DRAFT_PRECHECK_R2V_12_ready_shots.json`：可视化预演台。
- `workflows/ui/H3D_v4_FINAL_R2V_12_ready_shots.json`：可视化最终生产台。

## EXP-0015 实测

| 实验 | 参数 | 360/56 帧耗时 | 结论 |
|---|---:|---:|---|
| 原四镜头基准 | 864×480 / 25 / 强制段间卸载 | 382.4s | 基准 |
| 模型常驻四镜头 | 864×480 / 25 | 264.3s | 快 30.9%，结构相关 0.999993 |
| S02C Final | 864×480 / 25 | 35.1s | 最终质量基准 |
| S02C 20-step | 864×480 / 20 | 29.5s | 语义轨迹改变，拒绝全局采用 |
| S02C 18-step | 864×480 / 18 | 27.4s | 候选，暂不升级为最终档 |
| S02C Draft | 640×352 / 12 | 10.3s | 快 70.8%，仅用于语义预演 |

按 12 个可运行 R2V 镜头的 1114 帧线性估算：全量 Draft 约 204 秒（3.4 分钟），全部 Final 约 699 秒（11.6 分钟）。这不含两个 FL2V 镜头、阻断镜头拆分、人工验收及失败重试；它是 GPU 规划值，不是成片交付承诺。
