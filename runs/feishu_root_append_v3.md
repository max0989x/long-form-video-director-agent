
## 画面质量优化：EXP-0009–0014

当前 v3 生产计划：15 个剧情镜头、1418 帧、约 59.08 秒。12 个 Ref2V 镜头和 2 个 FL2V 状态桥可执行；S08B 因四轮复测仍未达到生产标准，被编译器阻断，等待拆成“到帘前 / 穿帘”两个短镜头。

- [EXP-0009｜高风险镜头 v3 合批验证](https://ecnnxtgv7zk5.feishu.cn/wiki/KaGvwgW7Vim8FekuyYKcYiXmnWg)
- [EXP-0010｜S08A 听筒释放 FL2V](https://ecnnxtgv7zk5.feishu.cn/wiki/DQfxwim4riQXjxklRlEceg3Hnuh)
- [EXP-0011｜S08B 深蹲姿态锚图 Ref2V](https://ecnnxtgv7zk5.feishu.cn/wiki/QnG0wR3cBidsQhkW74xcy0dEnTg)
- [EXP-0012｜S08B 运动机位 FL2V](https://ecnnxtgv7zk5.feishu.cn/wiki/HtwWwuxzAiWF1qktEj3cHSmEnqZ)
- [EXP-0013｜S08B 后门专用机位 Ref2V](https://ecnnxtgv7zk5.feishu.cn/wiki/SjyEwJNoyiZW9PkYJj9cj0Psnih)
- [EXP-0014｜S08B 锁机位 FL2V](https://ecnnxtgv7zk5.feishu.cn/wiki/CEF9wkOiKimToBkr4UtcoaX3n6f)

架构变化：参考资产从单一角色/场景图升级为 identity × lighting × pose 与按机位拆分的场景覆盖库；Prompt Compiler 新增 STATE LOCKS；接触/分离动作路由 FL2V；生产编译器拒绝所有 blocked 镜头。
