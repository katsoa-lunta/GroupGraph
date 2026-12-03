"""合成图 fixture 生成器：种子固定、可复现（规范红线，种子不许换）。

产出 tests/fixtures/graphs/core_small.json —— 编造的群聊导出格式。
结构：3 个 20 人小圈子，圈内互动密集（回复为主）、圈间仅有零星
提及，保证 Louvain 对拍时有明确的 ground truth。
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

SEED = 20240520  # 不许换：换掉等于换掉所有基线
BASE_TS = 1700000000
SPAN_HOURS = 48
COMMUNITIES = 3
MEMBERS_PER_COMMUNITY = 20
INTRA_INTERACTIONS = 250
INTER_INTERACTIONS = 24

FIXTURE_PATH = (
    Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "graphs" / "core_small.json"
)


def build_fixture(seed: int = SEED) -> dict:
    rng = random.Random(seed)
    members = []
    for i in range(COMMUNITIES * MEMBERS_PER_COMMUNITY):
        members.append({"uid": f"u{i:03d}", "nickname": f"合成成员{i:02d}"})

    def comm_of(idx):
        return idx // MEMBERS_PER_COMMUNITY

    messages = []
    msg_no = 0

    def add_msg(sender_idx, target_idx, kind):
        nonlocal msg_no
        ts = BASE_TS + rng.randint(0, SPAN_HOURS) * 3600 + rng.randint(0, 3599)
        msg = {"msg_id": f"m{msg_no:05d}", "sender": f"u{sender_idx:03d}", "timestamp": ts}
        if kind == "reply":
            msg["reply_to_sender"] = f"u{target_idx:03d}"
        else:
            msg["mentions"] = [f"u{target_idx:03d}"]
        messages.append(msg)
        msg_no += 1

    for c in range(COMMUNITIES):
        lo, hi = c * MEMBERS_PER_COMMUNITY, (c + 1) * MEMBERS_PER_COMMUNITY
        for _ in range(INTRA_INTERACTIONS):
            a = rng.randrange(lo, hi)
            b = rng.randrange(lo, hi)
            while b == a:
                b = rng.randrange(lo, hi)
            add_msg(a, b, "reply" if rng.random() < 0.7 else "mention")
    total = COMMUNITIES * MEMBERS_PER_COMMUNITY
    for _ in range(INTER_INTERACTIONS):
        a = rng.randrange(total)
        b = rng.randrange(total)
        while b == a or comm_of(b) == comm_of(a):
            b = rng.randrange(total)
        add_msg(a, b, "mention")
    return {
        "group_id": "g-synthetic-001",
        "group_name": "合成群（生成器产出）",
        "members": members,
        "messages": messages,
    }


def dump_fixture(payload: dict) -> str:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=1) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="生成合成图 fixture（种子固定，不许换）")
    parser.add_argument("--check", action="store_true", help="只校验现有 fixture 是否可复现")
    args = parser.parse_args()
    text = dump_fixture(build_fixture())
    if args.check:
        ok = FIXTURE_PATH.read_text(encoding="utf-8") == text
        print("fixture 可复现" if ok else "fixture 与生成器不一致！")
        raise SystemExit(0 if ok else 1)
    FIXTURE_PATH.parent.mkdir(parents=True, exist_ok=True)
    FIXTURE_PATH.write_text(text, encoding="utf-8")
    print(f"已生成 {FIXTURE_PATH}")


if __name__ == "__main__":
    main()
