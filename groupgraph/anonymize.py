"""分享导出脱敏：昵称打码 / 匿名化映射。

取舍：
- 映射确定性：按 uid 排序编号，同一图多次导出结果一致（快照测试
  与对拍都依赖可复现）；
- id 和昵称都要替换：只改昵称不够——uid 本身常常能反查出真人；
- 原始互动（含时间戳）在分享产物里直接丢弃：时间戳序列也是还原
  身份的侧信道；
- 映射表默认不落盘。落盘等于把"匿名 -> 真名"的钥匙交出去，只有
  用户显式给路径才写（CLI --mapping），并提示勿外发。
"""

from __future__ import annotations

from .export import graph_to_dict
from .model import Graph


class Anonymizer:
    """uid 排序编号，产出匿名 id 与打码昵称。"""

    def __init__(self, uids, prefix: str = "匿名用户#") -> None:
        ordered = sorted(uids)
        self._label = {u: f"{prefix}{i:04d}" for i, u in enumerate(ordered)}
        self._anon = {u: f"anon-{i:04d}" for i, u in enumerate(ordered)}

    def label(self, uid: str) -> str:
        return self._label.get(uid, "匿名用户#未知")

    def anon_id(self, uid: str) -> str:
        return self._anon.get(uid, "anon-未知")

    @property
    def mapping(self) -> dict:
        """匿名 id -> 原 uid / 原昵称。含真名，属敏感信息，勿外发。"""
        return {self._anon[u]: {"uid": u, "nickname": self._label[u]} for u in sorted(self._label)}


def anonymize_graph(graph: Graph, anonymizer: Anonymizer) -> Graph:
    """id 与昵称都替换为匿名形式；原始互动丢弃（见模块 docstring）。"""
    nodes = {anonymizer.anon_id(u): anonymizer.label(u) for u in graph.nodes}
    adj: dict[str, dict[str, float]] = {}
    for src, dst, w in graph.edges():
        a = anonymizer.anon_id(src)
        b = anonymizer.anon_id(dst)
        row = adj.setdefault(a, {})
        row[b] = row.get(b, 0.0) + w
    return Graph(nodes=nodes, adj=adj)


def anonymize_export(payload: dict, anonymizer: Anonymizer) -> dict:
    """对群聊导出 JSON 做整体匿名化（members / messages 全部改写）。"""
    out = {
        "group_id": "anon-group",
        "group_name": "已匿名群",
        "members": [
            {"uid": anonymizer.anon_id(m["uid"]), "nickname": anonymizer.label(m["uid"])}
            for m in payload.get("members", [])
        ],
        "messages": [],
    }
    for msg in payload.get("messages", []):
        new = {
            "msg_id": msg.get("msg_id"),
            "sender": anonymizer.anon_id(msg["sender"]),
            "timestamp": msg.get("timestamp"),
        }
        if msg.get("reply_to_sender"):
            new["reply_to_sender"] = anonymizer.anon_id(msg["reply_to_sender"])
        if msg.get("mentions"):
            new["mentions"] = [anonymizer.anon_id(u) for u in msg["mentions"]]
        out["messages"].append(new)
    return out


def share_payload(graph: Graph, communities: dict[str, int], anonymizer: Anonymizer) -> dict:
    """分享导出的最终产物：匿名图 + 社区标签，不含原始互动。"""
    anon_graph = anonymize_graph(graph, anonymizer)
    anon_communities = {
        anonymizer.anon_id(u): c for u, c in communities.items() if u in graph.nodes
    }
    return graph_to_dict(anon_graph, anon_communities, include_interactions=False)
