# H3 Director for ComfyUI

[English](README.md)

这是一套基于 MiniMax H3 和 ComfyUI 的“一分钟叙事视频导演层”。它不要求视频模型一次自由发挥一分钟，而是把剧本编译为原子镜头、显式世界状态、角色/场景锚点、逐镜 Prompt、分级渲染、质量门禁和精确剪辑表。

> 仓库包含工作流、编排代码、实验记录和小体积预览证据，不包含 MiniMax H3 模型权重。两个新竖屏案例已完成编译和本地合同验证，但在 GPU 真正生成并审片以前，不把它们描述为已出片。

## 当前进展

| 里程碑 | 状态 | 规模 | 已验证效果 |
|---|---|---:|---|
| H3 单镜基线 | 通过 | 864×480，5.17 秒 | RTX 5090 上约97.42秒生成 |
| 跨镜人物一致性 | 通过 | 2镜，11.04秒 | TAKE-004中多视图角色和场景锚点有效 |
| 第一个一分钟基线 | 技术通过 / 质量失败 | 10镜，59.46秒 | 证明单纯拼接不等于导演系统 |
| Draft性能架构 | 通过 | 640×352，12步 | 模型常驻使四镜批次从382.4秒降到264.3秒，改善30.9% |
| 复杂一分钟导演预览 | 通过 | 26镜，1440帧，60秒 | 640×352 Draft首轮317.16秒，之后只返工拒绝镜头 |
| 竖屏写实悬疑 | 编译通过 / GPU待运行 | 24镜，精确60秒 | Draft 352×640；Final 480×864；7个角色/场景锚点 |
| 竖屏水彩幻想 | 编译通过 / GPU待运行 | 24镜，精确60秒 | Draft 352×640；Final 480×864；7个角色/场景锚点 |

[查看当前选定的一分钟导演预览](runs/EXP-0017-SELECTED/H3D_v5_60S_SELECTED_PREVIEW.mp4)

![EXP-0017全片审片表](runs/EXP-0017-SELECTED/full_cut_shot_review.jpg)

## 导演台架构

```text
剧本/故事想法
  → 故事圣经与节拍合同
  → 人物、场景、道具注册表
  → 24–28个原子镜头合同
  → 世界状态模拟（状态不闭合则禁止上GPU）
  → 逐镜Prompt编译与锚图自举
  → Draft低成本预演
  → 人物/动作/物理/光照/故事门禁
  → 只返工失败镜头
  → Final渲染
  → 按EDL精确总装为1440帧/60秒
```

核心原则是：一个镜头只承担一个关键状态变化。每镜明确前置条件、结束状态、角色/服装/道具/光照/空间锁、镜头设计、参考图语义和通过/失败标准。复杂接触、释放、进门和变形动作可切换为首尾帧视频，不稳定镜头可以单独返工。

## 两个新竖屏案例

### EXP-0019｜《不存在的十三层》

药品配送员在停电电梯里遇到幽灵般的男孩，穿过不存在的走廊，最后救回真正呼吸困难的孩子。24镜状态台账锁定林遥、男孩、红色药箱、吸入器、玩具飞机、电梯和救援交接。

- 剧本/角色库/分镜：`project_portrait_floor13/`
- 状态台账、EDL和API工作流：`production/portrait_floor13/`
- ComfyUI画布：`workflows/ui/H3D_PORTRAIT_FLOOR13_*_60S.json`
- Draft：**352×640 / 12步**
- Final：**480×864 / 25步**
- 交付：可无裁切放大至 **720×1280**

### EXP-0020｜《雨向上走的那天》

水彩女孩诺诺与折纸狐狸沿竖向纸艺城市追赶一颗发光种子。24镜状态台账限制只出现一只狐狸、一颗种子，明确狐狸离散折叠状态、雨向、桥绳、钟声和花园终态。

- 剧本/角色库/分镜：`project_portrait_upward_rain/`
- 状态台账、EDL和API工作流：`production/portrait_upward_rain/`
- ComfyUI画布：`workflows/ui/H3D_PORTRAIT_UPWARD_RAIN_*_60S.json`
- Draft：**352×640 / 12步**
- Final：**480×864 / 25步**
- 交付：可无裁切放大至 **720×1280**

## 目录

```text
project*/                 故事圣经、资产注册表、分镜清单
production/               状态台账、EDL、API工作流、锚点任务
workflows/ui/              可直接导入ComfyUI的可视化工作流
tools/                     编译、验证、渲染和审片工具
assets/                    实验锚图与评审资产
runs/                      精选实验结果和审计证据
vendor/                    上游H3 Director自定义节点子模块
```

## 快速开始

要求：Python 3.10+、ComfyUI、NVIDIA GPU、FFmpeg，以及上游节点所需的 MiniMax H3 模型文件。模型权重不在本仓库中。

```bash
git clone --recurse-submodules https://github.com/max0989x/h3-director-comfyui.git
cd h3-director-comfyui
python -m pip install -r requirements.txt
python tools/validate_portrait_cases.py
```

验证输出应包含 `"status": "passed"`，两个案例各24镜、1440帧、60秒和7个锚点。

性能实验使用的可选显存清理补丁也已保存。它删除重复的段间卸载，只保留下一段采样前的一次清理：

```bash
git -C vendor/ComfyUI_MiniMaxH3_Director apply ../../patches/aimixer-pre-sample-cleanup.patch
```

直接把 `workflows/ui/*.json` 导入ComfyUI即可查看导演节点如何组织角色图、逐镜Prompt、时长、分辨率、步数和总装顺序。

Windows通过SSH隧道访问远端ComfyUI：

```powershell
.\tools\connect_remote_comfyui.ps1 `
  -HostName "your-gpu-host.example.com" `
  -SshPort 22 `
  -UserName "root"
```

随后本机访问 `http://127.0.0.1:8188`。脚本不保存密码。

## 质量与速度原则

- Draft 12步只用于剧情、人物、动作和空间预检。
- Final保持25步，低步数测试曾改变道具和姿态轨迹。
- 显存允许时保持模型常驻，避免逐镜重复加载。
- 已验收TAKE按指纹复用，只重跑失败镜头。
- 必须有联系表、状态台账和人工语义验收，才可宣布一分钟成片成功。
- 工作流编译通过不等于画面通过。

## 上游与许可

`vendor/ComfyUI_MiniMaxH3_Director` 指向 [AIMixer/ComfyUI_MiniMaxH3_Director](https://github.com/AIMixer/ComfyUI_MiniMaxH3_Director)，上游采用 Apache-2.0。模型权重和模型许可相互独立，本仓库不分发权重；生产使用前请核对模型与输出条款。
