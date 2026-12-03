"""自研带权 Louvain 社区发现。

取舍：
- resolution=1：不做尺度微调，与 networkx 默认对齐，方便对拍；
- 输入必须先经 Graph.undirected_adj() 无向投影（有向叠加为无向）；
- 增益公式的分母用总权重的两倍 m2=2m（标准定义）；
- 遍历顺序固定为排序后的节点序，增益比较用严格大于加小 epsilon——
  对拍要求完全可复现，任何随机性都会让 NMI 波动；
- 只在严格改进时搬移节点，避免在两个等效社区间来回振荡死循环。
"""

from __future__ import annotations

_EPS = 1e-12
_MAX_ROUNDS = 100
_MAX_LEVELS = 20


def louvain(adj: dict[str, dict[str, float]]) -> dict[str, int]:
    """输入无向对称邻接，返回 node -> 社区 id（从 0 连续编号，确定性）。"""
    nodes = sorted(adj)
    if not nodes:
        return {}
    degrees = {u: sum(adj[u].values()) for u in nodes}
    m2 = sum(degrees.values())
    if m2 <= 0:
        return {u: i for i, u in enumerate(nodes)}

    cur_adj = {u: dict(nbrs) for u, nbrs in adj.items()}
    cur_nodes = list(nodes)
    # assign 维护原始节点 -> 当前层超节点 id；聚合后 id 重排为 0..k-1，
    # 每轮必须把原始节点的归属同步映射到新的超节点 id
    assign: dict = {u: u for u in nodes}
    for _level in range(_MAX_LEVELS):
        deg = {u: sum(cur_adj[u].values()) for u in cur_nodes}
        comm = _phase1(cur_adj, cur_nodes, deg, m2)
        reps = sorted(set(comm.values()))
        if len(reps) == len(cur_nodes):
            break  # 无聚合发生：本层已收敛，各超节点即社区
        new_id = {r: i for i, r in enumerate(reps)}
        assign = {o: new_id[comm[s]] for o, s in assign.items()}
        cur_adj, cur_nodes = _aggregate(cur_adj, comm, new_id)

    # 社区代表统一重排为 0..k-1，保证标签稳定可快照
    reps = sorted(set(assign.values()))
    relabel = {r: i for i, r in enumerate(reps)}
    return {o: relabel[a] for o, a in assign.items()}


def _phase1(cur_adj: dict, nodes: list, deg: dict, m2: float) -> dict:
    """单层局部搬移：每个节点搬到增益最大的邻居社区。"""
    comm = {u: u for u in nodes}
    comm_tot = {u: deg[u] for u in nodes}
    order = sorted(nodes)
    for _ in range(_MAX_ROUNDS):
        moved = False
        for u in order:
            nbr_comm: dict = {}
            for v, w in cur_adj[u].items():
                if v == u:
                    continue
                cv = comm[v]
                nbr_comm[cv] = nbr_comm.get(cv, 0.0) + w
            cu = comm[u]
            comm_tot[cu] -= deg[u]
            best_c = cu
            best_gain = 0.0
            for cv in sorted(nbr_comm):
                gain = nbr_comm[cv] - comm_tot[cv] * deg[u] / m2
                if gain > best_gain + _EPS:
                    best_gain = gain
                    best_c = cv
            comm[u] = best_c
            comm_tot[best_c] += deg[u]
            if best_c != cu:
                moved = True
        if not moved:
            break
    return comm


def _aggregate(cur_adj: dict, comm: dict, new_id: dict) -> tuple[dict, list]:
    """把社区聚合为超节点：内部边变自环（对称存两份，度数守恒）。"""
    new_nodes = list(range(len(new_id)))
    new_adj: dict = {i: {} for i in new_nodes}
    for u in cur_adj:
        cu = new_id[comm[u]]
        for v, w in cur_adj[u].items():
            cv = new_id[comm[v]]
            new_adj[cu][cv] = new_adj[cu].get(cv, 0.0) + w
    return new_adj, new_nodes
