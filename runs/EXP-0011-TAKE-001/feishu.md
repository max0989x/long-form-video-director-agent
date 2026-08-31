# EXP-0011｜S08B 深蹲姿态锚图 Ref2V

状态：失败，但姿态子目标通过。

- 107/107 帧，4.458 秒，Ref2VA 推理约 76 秒。
- 改动：站立暗光定妆图替换为暗光深蹲姿态锚图，并新增 STATE LOCKS。
- 成功：人物全程低姿态，移动方向和穿门动作连续，没有站直。
- 失败：H3 仍自动点亮台灯并恢复暖光，违反上游关灯状态。

![S08B 姿态锚图审片](@./runs/EXP-0011-TAKE-001/review/S08B_grid.jpg)

<source path="@./runs/EXP-0011-TAKE-001/EXP-0011_S08B_pose_state_r2v_00001_.mp4"/>

结论：pose-conditioned reference 有效；纯文本光照锁不能压过模型对台灯的视觉先验。
