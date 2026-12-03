"""群聊导出 JSON 解析与建图。

编造的导出格式（仅供本工具自用，仅供合成数据）：
{
  "group_id": "g-synthetic-001",
  "group_name": "合成群",
  "members": [{"uid": "u001", "nickname": "成员01"}, ...],
  "messages": [
    {"msg_id": "m00001", "sender": "u001", "timestamp": 1700000000,
     "mentions": ["u002"], "reply_to_sender": "u003"}
  ]
}

边权公式取舍：
- 回复（reply）计 3.0：回复是"我看见你并且回应你"，群聊里最强的
  显式互动信号，理应主导权重；
- 提及（mention）计 1.0：@ 可能是广播式的（@全员/点名不回应），
  信号弱得多，权重压到回复的 1/3，避免广播 @ 刷出假核心；
- 自互动（回复自己 / @自己）直接丢弃，防止灌水刷权重；
- 同一 msg_id 重复出现只计一次，防止重复导出导致权重翻倍。
"""

from __future__ import annotations

import json
from pathlib import Path

from .model import Graph, Interaction

REPLY_WEIGHT = 3.0
MENTION_WEIGHT = 1.0
KIND_WEIGHTS = {"reply": REPLY_WEIGHT, "mention": MENTION_WEIGHT}


def parse_export(payload) -> Graph:
    """把群聊导出（dict 或 JSON 文件路径）解析成图。"""
    if isinstance(payload, (str, Path)):
        payload = json.loads(Path(payload).read_text(encoding="utf-8"))
    graph = Graph()
    for member in payload.get("members", []):
        graph.nodes[member["uid"]] = member.get("nickname") or member["uid"]
    seen_msg_ids = set()
    for msg in payload.get("messages", []):
        msg_id = msg.get("msg_id")
        if msg_id is not None and msg_id in seen_msg_ids:
            continue
        seen_msg_ids.add(msg_id)
        sender = msg["sender"]
        ts = int(msg["timestamp"])
        reply_to = msg.get("reply_to_sender")
        if reply_to and reply_to != sender:
            graph.add_interaction(Interaction(sender, reply_to, "reply", ts), REPLY_WEIGHT)
        for target in msg.get("mentions", []):
            if target != sender:
                graph.add_interaction(Interaction(sender, target, "mention", ts), MENTION_WEIGHT)
    return graph
