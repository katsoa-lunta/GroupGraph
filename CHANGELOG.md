# 更新日志

## [0.2.0] - 2026-12-06

性能与算法增强：

- PageRank 新增 numpy 向量化路径：float64 排名向量配合 `bincount` 稀疏散射，保留原有阻尼、悬空节点、收敛判据与 warm-start 语义；无 numpy 时自动回退原纯 Python 实现。
- Louvain 热点改用连续整数索引、复用邻居权重数组和物化邻接行，减少字符串哈希与临时字典分配；候选顺序和浮点累加顺序不变，5000 节点基准图划分与旧实现逐项一致。
- 新增 numpy / 纯 Python 路径一致性及模拟 numpy 缺失回退测试；对拍门禁与渲染快照保持绿色，布局代码未调整。

基准前后对比（Windows / Python 3.14，5000 节点 / 20 万互动，`python tools/benchmark.py` 前后各跑一次）：

| 指标 | 改动前 | 改动后 |
| --- | ---: | ---: |
| PageRank（8 轮） | 1.27s | 0.61s |
| Louvain（8 社区） | 10.27s | 9.07s |
| 全量指标合计 | 11.53s | 9.68s |
| 力导向首帧（3 轮） | 2.26s | 1.28s |

布局代码未改，首帧差异包含运行环境波动；两项性能底线均保持达标。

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
