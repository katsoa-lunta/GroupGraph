# 更新日志

## [0.1.0] - 2025-06-18

首次实现：

- 群聊导出 JSON 解析与建图（回复 3.0 / 提及 1.0 边权）。
- 自研增量 PageRank、带权 Louvain、时序切片聚合（24 片上限，超出自动聚合）。
- 对拍门禁 `tests/test_algorithm_crosscheck.py`（networkx 参考实现，缺失时用内置参考）。
- 本地化渲染（自包含 HTML + 内联 SVG + 自研力导向布局）与渲染快照测试。
- 分享导出脱敏（昵称打码 / 匿名化映射）与隐私护栏测试（禁网、日志脱敏）。
- 命令行入口（build / metrics / render / export / share / web）与极简本地 Web 界面（仅 127.0.0.1）。
- 可选 graph-tool 加速路径接口（`[fast]` extras，仅 Linux/macOS；Windows 测试自动 skip）。
- `tools/benchmark.py`（5000 节点 / 20 万边基准）与 `tools/make_fixture_graph.py`（种子固定合成图生成器）。
