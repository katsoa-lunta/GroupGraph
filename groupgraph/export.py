"""图文件导出：自有 JSON 为主，可选 GraphML/GEXF（供 Gephi 等外部工具）。

红线提醒：导出内容即图本身。真实数据导出的文件不得入库
（.gitignore 已覆盖 *.graphml / *.gexf / out/ 等路径），也别手写
进文档、注释、提交信息。
"""

from __future__ import annotations

import json
from xml.etree import ElementTree as ET

from .model import Graph, Interaction


def graph_to_dict(
    graph: Graph,
    communities: dict[str, int] | None = None,
    include_interactions: bool = True,
) -> dict:
    communities = communities or {}
    nodes = [
        {"id": u, "label": graph.nodes[u], "community": communities.get(u)}
        for u in sorted(graph.nodes)
    ]
    links = [
        {"src": s, "dst": d, "weight": w}
        for s, d, w in sorted(graph.edges(), key=lambda e: (e[0], e[1]))
    ]
    payload = {"nodes": nodes, "links": links}
    if include_interactions:
        payload["interactions"] = [
            {"src": it.src, "dst": it.dst, "kind": it.kind, "timestamp": it.timestamp}
            for it in graph.interactions
        ]
    return payload


def graph_from_dict(payload: dict) -> Graph:
    graph = Graph()
    for node in payload.get("nodes", []):
        graph.nodes[node["id"]] = node.get("label") or node["id"]
    for link in payload.get("links", []):
        row = graph.adj.setdefault(link["src"], {})
        row[link["dst"]] = row.get(link["dst"], 0.0) + float(link["weight"])
    for it in payload.get("interactions", []):
        graph.interactions.append(
            Interaction(it["src"], it["dst"], it["kind"], int(it["timestamp"]))
        )
    return graph


def to_json(
    graph: Graph,
    communities: dict[str, int] | None = None,
    include_interactions: bool = True,
) -> str:
    return (
        json.dumps(
            graph_to_dict(graph, communities, include_interactions),
            ensure_ascii=False,
            sort_keys=True,
            indent=1,
        )
        + "\n"
    )


def from_json(text: str) -> Graph:
    return graph_from_dict(json.loads(text))


def to_graphml(graph: Graph, communities: dict[str, int] | None = None) -> str:
    communities = communities or {}
    root = ET.Element("graphml")
    for key_id, name, domain, attr_type in [
        ("d0", "label", "node", "string"),
        ("d1", "community", "node", "string"),
        ("d2", "weight", "edge", "double"),
    ]:
        key = ET.SubElement(root, "key", id=key_id)
        key.set("for", domain)
        key.set("attr.name", name)
        key.set("attr.type", attr_type)
    g_el = ET.SubElement(root, "graph", edgedefault="directed")
    for u in sorted(graph.nodes):
        node = ET.SubElement(g_el, "node", id=u)
        ET.SubElement(node, "data", key="d0").text = graph.nodes[u]
        ET.SubElement(node, "data", key="d1").text = str(communities.get(u, ""))
    for i, (s, d, w) in enumerate(sorted(graph.edges(), key=lambda e: (e[0], e[1]))):
        edge = ET.SubElement(g_el, "edge", id=f"e{i}", source=s, target=d)
        ET.SubElement(edge, "data", key="d2").text = repr(w)
    return ET.tostring(root, encoding="unicode") + "\n"


def to_gexf(graph: Graph, communities: dict[str, int] | None = None) -> str:
    communities = communities or {}
    root = ET.Element("gexf", xmlns="http://www.gexf.net/1.3", version="1.3")
    g_el = ET.SubElement(root, "graph", mode="static", defaultedgetype="directed")
    nodes_el = ET.SubElement(g_el, "nodes")
    for u in sorted(graph.nodes):
        ET.SubElement(nodes_el, "node", id=u, label=graph.nodes[u])
    edges_el = ET.SubElement(g_el, "edges")
    for i, (s, d, w) in enumerate(sorted(graph.edges(), key=lambda e: (e[0], e[1]))):
        ET.SubElement(edges_el, "edge", id=str(i), source=s, target=d, weight=repr(w))
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"
