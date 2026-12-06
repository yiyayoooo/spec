#!/usr/bin/env python3
"""Run the YiYaYo planning rounds with MetaGPT's Team/Role SOP.

Requires metagpt >= 0.8.2 and Python 3.11 (MetaGPT does not support 3.12+).
Without an LLM API key the script only prints the role prompts (--dry-run).

Usage:
    python run_planning.py --round 1 --dry-run
    python run_planning.py --round 3
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

ROUNDS = {
    1: {
        "title": "问题定义与 MVP 范围",
        "idea": (
            "YiYaYo: a voice-first English learning product for adults in mainland China "
            "and the Chinese diaspora, focused on exam prep (kaoyan), workplace and travel "
            "scenarios. Platforms: iOS, Android, H5 website, admin console. Define the "
            "problem, personas, competitive position and an MVP scope that can ship in 7 months."
        ),
        "roles": [
            {
                "name": "ProductManager",
                "profile": "Product lead for a children's language learning app",
                "goal": "Define who has which problem, why now, and a testable MVP scope",
                "constraints": "Every feature must map to a metric; no feature without a user problem",
            },
            {
                "name": "CompetitiveAnalyst",
                "profile": "Competitive analyst for consumer learning products",
                "goal": "Factual teardown of Duolingo, Speak, Lingokids, Hongen",
                "constraints": "No guessing at non-public data; never propose copying competitor assets",
            },
        ],
    },
    2: {
        "title": "课件体系与内容策略",
        "idea": (
            "Design the YiYaYo adult curriculum: kaoyan / workplace / travel / daily tracks, "
            "a 10-minute lesson template, activity types (shadowing, retell, mock exam), "
            "content sourcing and copyright red lines for exam papers, Duolingo, "
            "New Concept English, BBC and films."
        ),
        "roles": [
            {
                "name": "CoursewareDesigner",
                "profile": "Head of courseware design for children's language learning",
                "goal": "Produce a CEFR-aligned lesson template with observable outcomes",
                "constraints": "Each lesson must close the loop within 8 minutes",
            },
            {
                "name": "CurriculumExpert",
                "profile": "Second language acquisition curriculum expert",
                "goal": "Ensure difficulty gradient, repetition and corrective feedback are sound",
                "constraints": "Flag any design that violates child cognitive development",
            },
            {
                "name": "ChildUXResearcher",
                "profile": "Child interaction researcher",
                "goal": "Ensure children can play independently without frustration",
                "constraints": "Neutral failure feedback; no red crosses or descending sounds",
            },
        ],
    },
    3: {
        "title": "技术架构与实时语音链路",
        "idea": (
            "Design the YiYaYo platform for two regions (mainland China and global): Flutter app, "
            "Next.js web/admin, Go api-server, Python ai-orchestrator, self-hosted LiveKit, "
            "self-hosted SenseVoice/FunASR + Qwen2.5 (vLLM) + CosyVoice2 on GPU, "
            "PostgreSQL/Redis/ClickHouse/NATS, OSS/R2, Kubernetes with Helm and Argo CD. "
            "Target end-to-end voice latency P95 <= 1.2s for 10k DAU."
        ),
        "roles": [
            {
                "name": "Architect",
                "profile": "System architect for a 6-8 person startup team",
                "goal": "Design a K8s-native architecture that ships in 6 months and scales to multi-region",
                "constraints": "Reject architecture for its own sake; justify every split",
            },
            {
                "name": "AIEngineer",
                "profile": "Realtime speech AI engineer",
                "goal": "Design the ASR/LLM/TTS pipeline with a per-stage latency budget",
                "constraints": "Every latency number needs a basis; every vendor needs a fallback",
            },
            {
                "name": "SecurityCompliance",
                "profile": "Security and compliance lead for children's products",
                "goal": "Make child data protection and content safety non-negotiable",
                "constraints": "Reject any 'ship first, comply later' plan",
            },
        ],
    },
    4: {
        "title": "路线图、质量门禁与交付拆分",
        "idea": (
            "Turn the product and architecture decisions into a 30-week dual-market roadmap "
            "with milestones, release gates, risk register and OpenSpec change breakdown."
        ),
        "roles": [
            {
                "name": "ProjectManager",
                "profile": "Delivery manager for the YiYaYo MVP",
                "goal": "Produce a 26-week milestone plan with verifiable exit criteria",
                "constraints": "Every milestone needs automated tests, performance baselines and rollback drills",
            },
            {
                "name": "QALead",
                "profile": "QA lead",
                "goal": "Define release gates that cannot be waived silently",
                "constraints": "No 'fix it next release' without a recorded risk",
            },
            {
                "name": "GrowthLead",
                "profile": "Growth lead",
                "goal": "Protect activation, retention and conversion through the roadmap",
                "constraints": "Only reason from funnel metrics and testable hypotheses",
            },
        ],
    },
}

OUTPUT_DIR = Path(__file__).resolve().parents[2] / "docs" / "planning" / "metagpt" / "generated"


def print_prompts(round_no: int) -> None:
    spec = ROUNDS[round_no]
    print(f"# Round {round_no}: {spec['title']}\n")
    print(f"## Idea\n{spec['idea']}\n")
    for role in spec["roles"]:
        print(f"## Role: {role['name']}")
        print(f"- profile: {role['profile']}")
        print(f"- goal: {role['goal']}")
        print(f"- constraints: {role['constraints']}\n")


async def run_round(round_no: int) -> Path:
    try:
        from metagpt.roles import Role
        from metagpt.team import Team
    except ImportError:
        sys.exit(
            "metagpt is not installed. Use Python 3.11 and `uv pip install 'metagpt>=0.8.2'`, "
            "or run with --dry-run to print the role prompts."
        )

    spec = ROUNDS[round_no]
    team = Team()
    team.hire(
        [
            Role(
                name=role["name"],
                profile=role["profile"],
                goal=role["goal"],
                constraints=role["constraints"],
            )
            for role in spec["roles"]
        ]
    )
    team.invest(investment=3.0)
    team.run_project(spec["idea"])
    await team.run(n_round=6)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    target = OUTPUT_DIR / f"round-{round_no}.md"
    lines = [f"# Round {round_no}: {spec['title']}", "", f"> Idea: {spec['idea']}", ""]
    for message in team.env.history:
        content = (message.content or "").strip()
        if content:
            lines.extend([f"## {message.role}", "", content, ""])
    target.write_text("\n".join(lines), encoding="utf-8")
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description="Run YiYaYo planning rounds with MetaGPT")
    parser.add_argument("--round", type=int, choices=sorted(ROUNDS), required=True)
    parser.add_argument("--dry-run", action="store_true", help="Only print role prompts")
    args = parser.parse_args()

    if args.dry_run:
        print_prompts(args.round)
        return

    target = asyncio.run(run_round(args.round))
    print(f"Wrote {target}")


if __name__ == "__main__":
    main()
