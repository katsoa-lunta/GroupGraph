"""图数据模型：有向加权图 + 原始互动记录（供时序分析）。"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Interaction:
    """一条原始互动。保留时间戳是为了时序切片；kind 决定基础权重。"""

    src: str
    dst: str
    kind: str  # "reply" | "mention"
    timestamp: int


@dataclass
class Graph:
    """有向加权图。

    nodes: uid -> 展示名（昵称）。
    adj: src -> {dst: 权重}，权重为同向所有互动按 kind 加权后的求和。
    interactions: 原始互动记录，供时序演化切片使用；分享导出前必须丢弃。
    """

    nodes: dict[str, str] = field(default_factory=dict)
    adj: dict[str, dict[str, float]] = field(default_factory=dict)
    interactions: list[Interaction] = field(default_factory=list)

    def add_interaction(self, interaction: Interaction, weight: float) -> None:
        self.nodes.setdefault(interaction.src, interaction.src)
        self.nodes.setdefault(interaction.dst, interaction.dst)
        row = self.adj.setdefault(interaction.src, {})
        row[interaction.dst] = row.get(interaction.dst, 0.0) + weight
        self.interactions.append(interaction)

    @property
    def node_count(self) -> int:
        return len(self.nodes)

    @property
    def edge_count(self) -> int:
        return sum(len(row) for row in self.adj.values())

    def edges(self):
        """按插入序产出 (src, dst, weight)。"""
        for src, row in self.adj.items():
            for dst, w in row.items():
                yield src, dst, w

    def out_weight(self, node: str) -> float:
        return sum(self.adj.get(node, {}).values())

    def undirected_adj(self) -> dict[str, dict[str, float]]:
        """无向投影：两个方向的权重求和。

        取舍：社区发现关心"走得近"而非方向。方向叠加把单边示好和双向
        互动一视同仁，避免"只 @ 别人、从没被回应"的对被当成强边。
        """
        und: dict[str, dict[str, float]] = {n: {} for n in self.nodes}
        for src, dst, w in self.edges():
            und[src][dst] = und[src].get(dst, 0.0) + w
            und[dst][src] = und[dst].get(src, 0.0) + w
        return und

    def without_interactions(self) -> "Graph":
        """返回不含原始互动的副本——分享导出前用，减少泄露面。"""
        return Graph(nodes=dict(self.nodes), adj={s: dict(r) for s, r in self.adj.items()})
