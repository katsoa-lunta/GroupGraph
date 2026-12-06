# GroupGraph

**English | [简体中文](README.zh-CN.md)**

[![Python 3.10+](https://img.shields.io/badge/python-%3E%3D3.10-3776AB)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-22C55E)](LICENSE)
[![Local-first](https://img.shields.io/badge/local--first-no%20cloud-0F766E)](#privacy)

**Group-chat social graph analysis. Self-contained interactive HTML, no CDN, no cloud.**

Turn a group-chat export into a weighted interaction graph, find key members and communities, explore how the network changes over time, and inspect everything locally. GroupGraph is a single-machine, local-first tool: your chat data stays on your device.

![GroupGraph demo: 60 nodes in three Louvain communities, with node sizes based on PageRank](docs/demo.png)

*Synthetic fixture only: 60 nodes, 3 communities, deterministic FR layout, and Louvain NMI=1.0 against NetworkX.*

## Part of the Local Privacy Toolbox

| Project | What it does |
| --- | --- |
| [ChatScope](https://github.com/katsoa-lunta/ChatScope) | Semantic search for chat exports |
| [VoiceTrail](https://github.com/katsoa-lunta/VoiceTrail) | Local voice-message transcription & analysis |
| [MineDB](https://github.com/katsoa-lunta/MineDB) | Personal data warehouse with Text2SQL |
| **[GroupGraph](https://github.com/katsoa-lunta/GroupGraph)** | **Group-chat social graph analysis — this project** |
| [PhotoNest](https://github.com/katsoa-lunta/PhotoNest) | Local smart photo album |
| [MiniMe](https://github.com/katsoa-lunta/MiniMe) | Fine-tune a digital twin of your texting style |

## Features

- **Algorithm cross-check gates** — the built-in PageRank and weighted Louvain implementations are tested against NetworkX (or bundled reference implementations when NetworkX is unavailable). PageRank requires Spearman ≥ 0.999; community detection allows label permutation and requires NMI ≥ 0.99. The committed synthetic fixture scores **NMI=1.0**.
- **Incremental PageRank** — warm-start power iteration after graph updates, with the same fixed point as a cold run. NumPy acceleration is used when available, with an automatic standard-library fallback.
- **Deterministic weighted Louvain** — discover tightly connected circles from the undirected weighted projection, with stable ordering and reproducible results.
- **Temporal slices** — aggregate interactions into as many as 24 time windows to inspect group evolution without flooding the output.
- **Self-contained visualization** — a deterministic Fruchterman–Reingold layout and inline SVG packed into one HTML file. No JavaScript package, CDN, server, or cloud service is required to view it.
- **Privacy-aware sharing** — mask nicknames and anonymize member IDs; the anonymization mapping is not written to disk by default.
- **CLI and optional local Web UI** — the minimal `http.server` interface binds only to `127.0.0.1`.

## Quick start

Python **3.10 or newer** is required. Runtime graph analysis uses the standard library; NumPy is an optional acceleration path. Development extras install the reference-test and demo-image dependencies.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

Build and explore a graph:

```bash
python -m groupgraph build   --input chat_export.json --output out/graph.json
python -m groupgraph metrics --input out/graph.json --output out/metrics.json
python -m groupgraph render  --input out/graph.json --output out/graph.html
python -m groupgraph export  --input out/graph.json --format graphml --output out/graph.graphml
python -m groupgraph share   --input chat_export.json --output out/share.json
python -m groupgraph web     --dir out --port 8000   # binds 127.0.0.1 only
```

Open `out/graph.html` directly, or visit `http://127.0.0.1:8000` after starting the local Web UI. The parser accepts GroupGraph's documented JSON export shape; replies contribute weight **3.0**, mentions **1.0**, and self-interactions are ignored. See [`groupgraph/build.py`](groupgraph/build.py) for the format and weighting rationale.

Optional graph-tool acceleration is available on Linux/macOS with `pip install -e ".[fast]"`; it is not required on Windows, and its tests skip cleanly when graph-tool is unavailable.

## Reproduce the demo

The README image is generated entirely from the committed synthetic fixture (60 members, 3 ground-truth communities, seed `20240520`). It uses GroupGraph's own FR coordinates, PageRank values, and Louvain assignments; the NMI in the title is measured against NetworkX, not hard-coded.

```bash
python tools/make_fixture_graph.py --check
python tools/make_demo_image.py
```

The script writes [`docs/demo.png`](docs/demo.png). Pillow and NetworkX are installed through the development extras. No real group-chat export is needed or accepted by the demo workflow.

## Benchmarks

```bash
python tools/benchmark.py           # full benchmark: 5,000 nodes / 200k interactions
python tools/benchmark.py --small   # quick smoke benchmark
```

Performance budgets: full metrics **< 30 s**, force-directed first frame **< 3 s**.

v0.2.0 before/after results on one Windows / Python 3.14 machine, using 5,000 nodes and 200,000 interactions (one run per version):

| Metric | v0.1.0 | v0.2.0 |
| --- | ---: | ---: |
| PageRank, 8 iterations | 1.27 s | 0.61 s |
| Louvain, 8 communities | 10.27 s | 9.07 s |
| Full metrics total | 11.53 s | 9.68 s |
| Force-directed first frame, 3 iterations | 2.26 s | 1.28 s |

PageRank now uses a NumPy float64 vector and `bincount` sparse scatter when available. Louvain reuses arrays and contiguous integer indices to reduce hot-loop allocations; its benchmark partition remains identical to the previous implementation. Layout code was unchanged, so the first-frame difference includes normal run-to-run variation. See the [changelog](CHANGELOG.md) for details.

## Tests

```bash
python -m unittest discover -s tests -v
python -m ruff check .
python -m ruff format --check .
```

The suite is offline by construction: [`tests/_bootstrap.py`](tests/_bootstrap.py) blocks real network calls. Cross-check coverage lives in [`tests/test_algorithm_crosscheck.py`](tests/test_algorithm_crosscheck.py), and rendering has snapshot coverage. All graph fixtures are synthetic and reproducible; **real group data must never be committed**. See [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Privacy

- Analysis and rendering stay on your machine; the optional Web UI listens only on `127.0.0.1`.
- Logs redact nicknames and user IDs as `[已脱敏]`.
- Share exports are anonymized by default, and raw interaction records are removed before sharing.
- Real graph files and screenshots are excluded by `.gitignore`.
- Report vulnerabilities through the private process in [`SECURITY.md`](SECURITY.md).

## License

Released under the [MIT License](LICENSE). Copyright (c) 2026 katsoa-lunta.
