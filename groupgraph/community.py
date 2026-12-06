"""自研带权 Louvain 社区发现。

取舍：
- resolution=1：不做尺度微调，与 networkx 默认对齐，方便对拍；
- 输入必须先经 Graph.undirected_adj() 无向投影（有向叠加为无向）；
- 增益公式的分母用总权重的两倍 m2=2m（标准定义）；
- 遍历顺序固定为排序后的节点序，增益比较用严格大于加小 epsilon——
  对拍要求完全可复现，任何随机性都会让 NMI 波动；
- 只在严格改进时搬移节点，避免在两个等效社区间来回振荡死循环。

性能取舍：排序后的节点先映射为连续整数，社区总权重与每轮邻居聚合
改用复用数组，避免热循环反复哈希字符串和分配临时字典。邻接顺序、
社区候选排序与浮点累加顺序保持不变，因此优化不改变划分结果。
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
    deg = [sum(adj[u].values()) for u in nodes]
    m2 = sum(deg)
    if m2 <= 0:
        return {u: i for i, u in enumerate(nodes)}

    index = {u: i for i, u in enumerate(nodes)}
    # 字典插入顺序仍沿用输入邻接：首轮聚合的浮点累加顺序与旧实现一致。
    cur_adj = {index[u]: {index[v]: w for v, w in nbrs.items()} for u, nbrs in adj.items()}
    cur_nodes = list(range(len(nodes)))
    # assign 维护原始节点 -> 当前层超节点 id；聚合后 id 重排为 0..k-1，
    # 每轮必须把原始节点的归属同步映射到新的超节点 id。
    assign = list(cur_nodes)
    for _level in range(_MAX_LEVELS):
        deg = [sum(cur_adj[u].values()) for u in cur_nodes]
        # 同一层邻接不变，物化非自环行项目可避免每轮重复创建视图、重复判断自环。
        rows = [tuple((v, w) for v, w in cur_adj[u].items() if v != u) for u in cur_nodes]
        comm = _phase1(rows, cur_nodes, deg, m2)
        reps = sorted(set(comm))
        if len(reps) == len(cur_nodes):
            break  # 无聚合发生：本层已收敛，各超节点即社区
        new_id = {r: i for i, r in enumerate(reps)}
        new_of = [new_id[c] for c in comm]
        assign = [new_of[s] for s in assign]
        cur_adj, cur_nodes = _aggregate(cur_adj, new_of, len(new_id))

    # 社区代表统一重排为 0..k-1，保证标签稳定可快照
    reps = sorted(set(assign))
    relabel = {r: i for i, r in enumerate(reps)}
    return {u: relabel[a] for u, a in zip(nodes, assign)}


def _phase1(rows: list, nodes: list, deg: list, m2: float) -> list:
    """单层局部搬移：每个节点搬到增益最大的邻居社区。"""
    size = len(nodes)
    comm = list(range(size))
    comm_tot = deg.copy()
    order = nodes  # 调用方始终提供升序连续 id，无需重复排序。
    nbr_weight = [0.0] * size
    marks = [-1] * size
    stamp = 0
    for _ in range(_MAX_ROUNDS):
        moved = False
        for u in order:
            # 时间戳标记让数组可以跨节点复用，同时正确保留零权边语义。
            stamp += 1
            candidates = []
            add_candidate = candidates.append
            for v, w in rows[u]:
                cv = comm[v]
                if marks[cv] != stamp:
                    marks[cv] = stamp
                    nbr_weight[cv] = w
                    add_candidate(cv)
                else:
                    nbr_weight[cv] += w
            cu = comm[u]
            deg_u = deg[u]
            comm_tot[cu] -= deg_u
            best_c = cu
            best_gain = 0.0
            candidates.sort()
            for cv in candidates:
                gain = nbr_weight[cv] - comm_tot[cv] * deg_u / m2
                if gain > best_gain + _EPS:
                    best_gain = gain
                    best_c = cv
            comm_tot[best_c] += deg_u
            if best_c != cu:
                comm[u] = best_c
                moved = True
        if not moved:
            break
    return comm


def _aggregate(cur_adj: dict, new_of: list, size: int) -> tuple[dict, list]:
    """把社区聚合为超节点：内部边变自环（对称存两份，度数守恒）。"""
    new_nodes = list(range(size))
    new_adj: dict = {i: {} for i in new_nodes}
    for u, nbrs in cur_adj.items():
        cu = new_of[u]
        for v, w in nbrs.items():
            cv = new_of[v]
            new_adj[cu][cv] = new_adj[cu].get(cv, 0.0) + w
    return new_adj, new_nodes
