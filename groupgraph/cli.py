"""命令行入口：建图 / 算指标 / 渲染 / 导出 / 分享脱敏 / 本地界面。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import __version__, build, evolution, render
from .anonymize import Anonymizer, share_payload
from .community import louvain
from .export import from_json, to_gexf, to_graphml, to_json
from .pagerank import pagerank


def _load_graph(path: str):
    return from_json(Path(path).read_text(encoding="utf-8"))


def cmd_build(args) -> None:
    graph = build.parse_export(args.input)
    Path(args.output).write_text(to_json(graph), encoding="utf-8")
    print(f"建图完成：{graph.node_count} 节点 / {graph.edge_count} 边 → {args.output}")


def cmd_metrics(args) -> None:
    graph = _load_graph(args.input)
    pr, iters = pagerank(graph)
    communities = louvain(graph.undirected_adj())
    result = {
        "pagerank": pr,
        "pagerank_iterations": iters,
        "communities": communities,
        "community_count": len(set(communities.values())),
    }
    if graph.interactions:
        result["evolution"] = evolution.evolution_report(graph, args.max_slices)
    Path(args.output).write_text(
        json.dumps(result, ensure_ascii=False, sort_keys=True, indent=1) + "\n", encoding="utf-8"
    )
    print(f"指标完成：PageRank {iters} 轮收敛，社区 {result['community_count']} 个 → {args.output}")


def cmd_render(args) -> None:
    graph = _load_graph(args.input)
    communities = louvain(graph.undirected_adj())
    data = render.build_render_data(graph, communities, seed=args.seed)
    Path(args.output).write_text(render.render_html(data, title=args.title), encoding="utf-8")
    print(f"渲染完成：{data['meta']['node_count']} 节点 → {args.output}")


def cmd_export(args) -> None:
    graph = _load_graph(args.input)
    communities = louvain(graph.undirected_adj())
    text = {
        "json": lambda: to_json(graph, communities),
        "graphml": lambda: to_graphml(graph, communities),
        "gexf": lambda: to_gexf(graph, communities),
    }[args.format]()
    Path(args.output).write_text(text, encoding="utf-8")
    print(f"导出完成（{args.format}）→ {args.output}")


def cmd_share(args) -> None:
    payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
    graph = build.parse_export(payload)
    anonymizer = Anonymizer(graph.nodes)
    communities = louvain(graph.undirected_adj())
    share = share_payload(graph, communities, anonymizer)
    Path(args.output).write_text(
        json.dumps(share, ensure_ascii=False, sort_keys=True, indent=1) + "\n", encoding="utf-8"
    )
    if args.mapping:
        Path(args.mapping).write_text(
            json.dumps(anonymizer.mapping, ensure_ascii=False, sort_keys=True, indent=1) + "\n",
            encoding="utf-8",
        )
        print(f"警告：映射表 {args.mapping} 含真名，属敏感信息，请勿外发")
    print(f"分享导出完成（已脱敏：昵称打码 + 匿名化映射）→ {args.output}")


def cmd_web(args) -> None:
    from .webui import serve

    serve(args.dir, args.port)


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(
        prog="groupgraph", description="群聊社交图谱分析（本地工具，数据不出本机）"
    )
    parser.add_argument("--version", action="version", version=f"groupgraph {__version__}")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("build", help="解析群聊导出 JSON 并建图")
    p.add_argument("--input", required=True, help="群聊导出 JSON 路径")
    p.add_argument("--output", required=True, help="输出图 JSON 路径")
    p.set_defaults(func=cmd_build)

    p = sub.add_parser("metrics", help="计算 PageRank / 社区 / 时序演化")
    p.add_argument("--input", required=True, help="图 JSON 路径")
    p.add_argument("--output", required=True, help="指标 JSON 输出路径")
    p.add_argument("--max-slices", type=int, default=24, help="时序切片上限（默认 24）")
    p.set_defaults(func=cmd_metrics)

    p = sub.add_parser("render", help="渲染自包含 HTML 可视化")
    p.add_argument("--input", required=True, help="图 JSON 路径")
    p.add_argument("--output", required=True, help="HTML 输出路径")
    p.add_argument("--seed", type=int, default=render.DEFAULT_SEED, help="布局种子（默认固定）")
    p.add_argument("--title", default="GroupGraph 群聊图谱")
    p.set_defaults(func=cmd_render)

    p = sub.add_parser("export", help="导出 GraphML / GEXF / JSON")
    p.add_argument("--input", required=True, help="图 JSON 路径")
    p.add_argument("--format", choices=["graphml", "gexf", "json"], required=True)
    p.add_argument("--output", required=True)
    p.set_defaults(func=cmd_export)

    p = sub.add_parser("share", help="分享导出（自动脱敏）")
    p.add_argument("--input", required=True, help="群聊导出 JSON 路径")
    p.add_argument("--output", required=True, help="脱敏后的分享 JSON 路径")
    p.add_argument("--mapping", default=None, help="匿名映射表输出路径（含真名，勿外发）")
    p.set_defaults(func=cmd_share)

    p = sub.add_parser("web", help="启动极简本地界面（仅 127.0.0.1）")
    p.add_argument("--dir", default=".", help="静态文件目录")
    p.add_argument("--port", type=int, default=8000)
    p.set_defaults(func=cmd_web)

    args = parser.parse_args(argv)
    args.func(args)
