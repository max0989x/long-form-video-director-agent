# 实验结果

<callout emoji="✅">
**结论：首帧单锁不够，首尾关键帧双锁有效。** 关键物理过渡正式升级为“导演故事板关键帧 → FL2VA 补间”，不再只依赖连续性文字。
</callout>

## TAKE 对比

| TAKE | 唯一变化 | 结果 |
|-|-|-|
| 001 | S01 已验收末帧作为 `first_frame` | 第 0 帧完全连续，但人物只在门口转身/挪动，末帧仍停在阈值附近。FAIL。 |
| 002 | 保持首帧与 seed，仅把 Prompt 简化为“立即向远离摄影机方向穿过已打开的门” | 站位仍被首帧强烈吸住，没有完整交付末状态。FAIL。 |
| 003 | 增加已审核的 `S02A_target_last_v1.png` 作为 `last_frame` | 起点与 S01 完全一致，终点人物与红伞均在室内、人行道为空；90 帧在两端之间连续过渡。CONDITIONAL PASS。 |

## TAKE-003 参数

- 模型：MiniMax H3 FL2VA INT8。
- 3.75 秒 / 90 帧 / 864×480 / 24 fps。
- 25 steps / 相同 seed。
- 纯执行 65 秒。
- 首帧：真实 S01 第 123 帧。
- 末帧：基于真实首帧生成并人工检查的同机位故事板目标帧。

## 架构结论

1. `continuity_in/out` 是导演状态合同，但不是像素硬约束。
2. 角色/场景锚图适合重建稳定镜头；跨门、抓取落点、灯光切换等关键过渡应由已审核首尾帧锁定。
3. 导演调度器需要按镜头选择执行器：普通镜头走 Ref2VA，关键过渡走 FL2VA；二者分别生成并进入同一逐镜缓存/拼接队列。
4. 末帧关键图必须先通过空间、身份、道具状态审查，否则 FL2VA 会稳定地把错误补出来。

## 产物

- `runs/EXP-0007-TAKE-003/EXP-0007_S02A_fl2v_take003_00001_.mp4`
- `runs/EXP-0007-TAKE-003/contact_sheet.png`
- `assets/continuity/S02A_target_last_v1.png`
- `tools/build_i2v_bridge_workflow.py`
