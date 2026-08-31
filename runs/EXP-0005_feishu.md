<callout emoji="🎬">
**状态：进行中。** 十镜 59.46 秒首轮已提交，ComfyUI 已识别 10 个独立 Ref2VA segment、1427 帧；逐镜串行生成并启用段间清显存。
</callout>

# 实验目标

从文本故事圣经、角色库和多机位场景库稳定生产《别出声》一分钟首版。每镜独立生成、独立验收，失败镜头单独重做，最后只拼接通过镜头。

# 已验证前置条件

- EXP-0001：RTX 5090 / CUDA 13 / ComfyUI 环境通过。
- EXP-0002：5.17 秒非 Turbo 画质、空间和音频基线通过。
- EXP-0003：角色母图＋室内/外多机位场景母图跨镜连续性通过；失败镜头重做与重新拼接机制通过。

# 固定生产参数

| 项目 | 值 |
|-|-|
| 模型 | MiniMax H3 Ref2VA INT8 ConvRot |
| 文本编码器 | Qwen3-VL 32B MiniMax H3 NVFP4 AWQ |
| 输出 | 864×480 / 24 fps / 1427 帧 / 约 59.46 秒 |
| 镜头 | 10 个 Director Group，124–158 帧/镜 |
| 采样 | 25 steps / res_multistep / simple / CFG 1.0 |
| seed | 2026083100 |
| 显存策略 | 单卡串行、每段清显存、失败镜头缓存后独立重做 |

# 角色与场景库

- 林夏角色母图：`linxia_anchor_v1.png`
- 闯入者角色母图：`intruder_anchor_v1.png`
- 照相馆室内母图：`photo_studio_master_v1.png`
- 照相馆外景母图：`photo_studio_exterior_master_v1.png`

# 验收方式

每镜制作九点抽帧并检查：人物身份、服装、手部、道具、空间左右关系、屏幕方向、镜头运动、首尾连续性、文字/商标和音频。硬门槛失败保留原 TAKE，只调整一个变量重做该镜。

# 当前运行

- API 工作流：`workflows/api/h3d_1min_r2v_v2.json`
- ComfyUI prompt_id：`dec18e5e-82b3-4b56-88a0-e072f02f9b5f`
- 首轮纯推理预计 20–30 分钟；验收与定向返工预计 2–5 小时。
