<callout emoji="🌑">
**状态：已排队。** EXP-0007 完成后自动运行，只改变全局 Prompt 的灯光规则。
</callout>

# 假设

EXP-0006 的 S05B 蹲藏动作已经完成，但暗场仍出现暖亮照明。原因不是暗场锚图失效，而是全局电影风格写了 `warm practical light`，它与“台灯已经关闭”的镜头状态冲突。

# 单变量设计

- 镜头：S05B，4.458 秒 / 107 帧。
- 人物锚图、暗场室内锚图、seed、采样参数和单镜 Prompt 保持不变。
- 全局 Prompt 从“冷雨光 + 暖实景灯”改为：`lighting must follow the bound location reference and continuity state exactly`。
- 仍以 Ref2VA 执行，验证是否仅靠解除全局冲突就能恢复暗场。

# 硬门槛

1. 台灯从第 0 帧到末帧始终关闭。
2. 主光为门外青蓝雨光，黑位有细节但没有暖灯照亮。
3. 人物从站立连续屈膝并藏到固定柜台后，不得瞬移。
4. 柜台、绿电话、入口与后门位置不变。
5. 人物身份、炭灰外套和电话状态稳定。

# 产物

- 工作流：`workflows/api/exp0008_s05b_dark_v2.json`
