#!/usr/bin/env python3
"""Matt Core nine-stage project workflow CLI (standard library only)."""

import argparse
import json
import os
import re
import sys
import tempfile
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_TEMPLATE_DIR = HERE.parent / "assets" / "templates"
FLOW_DIRNAME = ".matt-core"
STATE_NAME = "state.json"
STATUS_LINE_RE = re.compile(
    r"<!--[ \t]*flow-status[ \t]*:[ \t]*(pending|complete)[ \t]*-->[ \t]*"
)
PLACEHOLDER_RE = re.compile(r"\{\{[^}]*\}\}")
TYPES = ("video", "poster", "doc", "app", "ops", "mixed")
TIERS = ("full", "light")

# id, label, filename, required in full, required in light, goal, next action
STAGES = [
    (0, "项目卡", "00-project-card.md", True, True,
     "写清一句话目标、终点交付物、验收线与范围外事项",
     "补全项目卡；信息不足时一次只问一个最影响范围或验收的问题。"),
    (1, "拷问", "01-grilling.md", True, False,
     "通过一次一问消除关键分歧",
     "围绕为什么、谁使用、用来干什么继续拷问，并记录答案的影响。"),
    (2, "术语表", "02-glossary.md", True, False,
     "统一核心术语与命名口径",
     "为核心名词写定义与‘不是什么’，有争议的候选词做场景测试。"),
    (3, "ADR", "03-adr.md", True, False,
     "记录真实取舍、可逆性与决定理由",
     "只把有真实取舍、难逆转或令人意外的决定写成 ADR。"),
    (4, "原型", "04-prototype.md", True, False,
     "用低成本候选换取用户反馈并明确选择",
     "制作至少两个有真实差异的候选，记录用户评价；未选择前不做正式版。"),
    (5, "Spec", "05-spec.md", True, True,
     "形成目标、范围、验收与证据齐全的终点文档",
     "收口 Spec 并做决策点审计；开放问题未解决前不要实现。"),
    (6, "工单", "06-tickets.md", True, True,
     "把 Spec 拆成范围单一、依赖明确的可验收工单",
     "检查工单范围重叠与依赖，标出串行顺序和可并行项。"),
    (7, "实现与验收", "07-acceptance.md", True, True,
     "按工单实现，并用可复核证据逐条验收 Spec",
     "只在工单范围内实现；按 Spec 验收并保存真实命令、输出与路径。"),
    (8, "复盘", "08-retro.md", True, False,
     "把返工根因转化为至少一项改系统动作",
     "记录数字、根因与改系统建议；共享修改先取得所有者同意。"),
]

FALLBACK_TEMPLATES = {
    "00-project-card.md": """# Project Card · {{PROJECT_NAME}}
<!-- flow-status: pending -->

## One-sentence Goal

## Final Deliverables

## Acceptance Criteria
- [ ]

## Out of Scope
-
""",
    "01-grilling.md": """# Grilling · {{PROJECT_NAME}}
<!-- flow-status: pending -->

| # | Question | Answer | Impact |
|---|---|---|---|
| Q1 |  |  |  |
""",
    "02-glossary.md": """# Glossary · {{PROJECT_NAME}}
<!-- flow-status: pending -->

| Term | Definition | Not / distinguished from | Source |
|---|---|---|---|
|  |  |  |  |
""",
    "03-adr.md": """# ADR · {{PROJECT_NAME}}
<!-- flow-status: pending -->

## ADR-001 · Title
- Status: proposed
- Reversibility:
- Context:
- Decision:
- Trade-off:
- Impact:
""",
    "04-prototype.md": """# Prototype Evaluation · {{PROJECT_NAME}}
<!-- flow-status: pending -->

| Candidate | Artifact | What to evaluate | Cost |
|---|---|---|---|
| A |  |  |  |
| B |  |  |  |

## User Feedback and Selection
""",
    "05-spec.md": """# Spec · {{PROJECT_NAME}}
<!-- flow-status: pending -->

## Goal

## Scope

## Out of Scope
-
-
-

## Acceptance Criteria
| # | Criterion | How to verify |
|---|---|---|

## Evidence Requirements

## Open Questions
""",
    "06-tickets.md": """# Tickets · {{PROJECT_NAME}}
<!-- flow-status: pending -->

| ID | Scope | Blocked by | Acceptance | Status |
|---|---|---|---|---|
| T1 |  | None |  | Pending |
| T2 |  | T1 |  | Pending |
""",
    "07-acceptance.md": """# Acceptance Record · {{PROJECT_NAME}}
<!-- flow-status: pending -->

| # | Criterion | Evidence | Result |
|---|---|---|---|
| 1 |  |  |  |
""",
    "08-retro.md": """# Retro · {{PROJECT_NAME}}
<!-- flow-status: pending -->

## Root Causes

## System Changes
- [ ]
""",
}


def flow_dir(project):
    return Path(project) / FLOW_DIRNAME


def state_path(project):
    return flow_dir(project) / STATE_NAME


def read_text(path):
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return ""


def write_atomic(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_name = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=str(path.parent),
            prefix=path.name + ".", suffix=".tmp", delete=False,
        ) as handle:
            handle.write(text)
            tmp_name = handle.name
        os.replace(tmp_name, path)
    finally:
        if tmp_name and os.path.exists(tmp_name):
            os.unlink(tmp_name)


def fill_template(text, name, project_type, tier, today):
    return (text.replace("{{PROJECT_NAME}}", name)
                .replace("{{DATE}}", today)
                .replace("{{TYPE}}", project_type)
                .replace("{{TIER}}", tier))


def load_state(project):
    path = state_path(project)
    if not path.exists():
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else None
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None


def save_state(project, state):
    state["updated"] = date.today().isoformat()
    write_atomic(state_path(project), json.dumps(state, ensure_ascii=False, indent=2) + "\n")


def status_markers(text):
    markers = []
    for index, line in enumerate(text.splitlines()):
        match = STATUS_LINE_RE.fullmatch(line)
        if match:
            markers.append((index, match.group(1)))
    return markers


def parse_status(text):
    """Return pending/complete only for one canonical marker below the H1."""
    lines = text.splitlines()
    markers = status_markers(text)
    if len(markers) != 1:
        raise ValueError(f"完整 HTML 哨兵应有且只有 1 个，实际 {len(markers)} 个")
    if not lines or not lines[0].startswith("# "):
        raise ValueError("第 1 行必须是 H1")
    index, status = markers[0]
    if index != 1:
        raise ValueError("哨兵必须位于第 2 行（H1 正下方）")
    return status


def reset_template_status(text):
    parse_status(text)
    lines = text.splitlines(keepends=True)
    ending = "\r\n" if lines[1].endswith("\r\n") else "\n" if lines[1].endswith("\n") else ""
    lines[1] = "<!-- flow-status: pending -->" + ending
    return "".join(lines)


def stage_state(project, filename):
    path = flow_dir(project) / filename
    if not path.exists():
        return "missing", path
    try:
        status = parse_status(read_text(path))
    except ValueError:
        return "invalid", path
    return ("done" if status == "complete" else "todo"), path


def required(stage, tier):
    return stage[3] if tier == "full" else stage[4]


def state_error(state):
    if state is None:
        return "缺少或无法解析 state.json；请先在目标项目初始化"
    if state.get("tier") not in TIERS:
        return "state.json 的 tier 必须是 full 或 light"
    if state.get("type") not in TYPES:
        return "state.json 的 type 无效"
    return None


def next_stage(project, state):
    tier = state["tier"]
    for stage in STAGES:
        if required(stage, tier) and stage_state(project, stage[2])[0] != "done":
            return stage
    return None


def do_init(args):
    project = Path(args.dir).expanduser().resolve()
    if project.exists() and not project.is_dir():
        print(f"❌ 项目路径不是目录：{project}")
        return 2
    if flow_dir(project).exists():
        print(f"❌ {flow_dir(project)} 已存在；init 不会覆盖。请先检查或备份")
        return 2
    if not args.name.strip():
        print("❌ --name 不能为空")
        return 2

    if args.template_dir:
        template_dir = Path(args.template_dir).expanduser().resolve()
        if not template_dir.is_dir():
            print(f"❌ 模板目录不存在：{template_dir}")
            return 2
    else:
        template_dir = DEFAULT_TEMPLATE_DIR

    today = date.today().isoformat()
    rendered_templates = {}
    for stage in STAGES:
        filename = stage[2]
        source = template_dir / filename
        raw = read_text(source) if source.exists() else FALLBACK_TEMPLATES[filename]
        try:
            raw = reset_template_status(raw)
        except ValueError as exc:
            print(f"❌ 模板 {source} 的状态哨兵无效：{exc}")
            return 2
        rendered_templates[filename] = fill_template(
            raw, args.name.strip(), args.type, args.tier, today,
        )

    flow_dir(project).mkdir(parents=True, exist_ok=False)
    for filename, rendered in rendered_templates.items():
        write_atomic(flow_dir(project) / filename, rendered)

    save_state(project, {
        "schema": 1,
        "name": args.name.strip(),
        "type": args.type,
        "tier": args.tier,
        "created": today,
    })
    print(f"✅ 已初始化：{flow_dir(project)}")
    print(f"   项目：{args.name.strip()} ｜ 类型：{args.type} ｜ 档位：{args.tier}")
    return 0


def do_status(args):
    project = Path(args.dir).expanduser().resolve()
    state = load_state(project)
    error = state_error(state)
    if error:
        print(f"❌ {error}")
        return 2

    tier = state["tier"]
    print(f"项目：{state.get('name', '')} ｜ 类型：{state['type']} ｜ 档位：{tier}")
    print(f"创建：{state.get('created', '')} ｜ 更新：{state.get('updated', '')}\n")
    print("| # | 阶段 | 文件 | 状态 |")
    print("|---|---|---|---|")
    done = 0
    total = 0
    for stage in STAGES:
        req = required(stage, tier)
        status, _ = stage_state(project, stage[2])
        if req:
            total += 1
            done += int(status == "done")
        icon = {
            "done": "✅ 完成", "todo": "⏳ 待填写",
            "missing": "❌ 缺文件", "invalid": "❌ 状态异常",
        }[status]
        if not req:
            icon += "（可选）"
        print(f"| {stage[0]} | {stage[1]} | {stage[2]} | {icon} |")

    nxt = next_stage(project, state)
    if nxt is None:
        print(f"\n✅ 必修阶段全部完成（{done}/{total}）")
    else:
        print(f"\n⏳ 进度 {done}/{total} ｜ 下一步：第 {nxt[0]} 段「{nxt[1]}」→ {nxt[2]}")
    return 0


def do_next(args):
    project = Path(args.dir).expanduser().resolve()
    state = load_state(project)
    error = state_error(state)
    if error:
        print(f"❌ {error}")
        return 2

    stage = next_stage(project, state)
    if stage is None:
        print("✅ 必修阶段全部完成。可补做可选复盘、归档或提出模板改进。")
        return 0
    print(f"下一步：第 {stage[0]} 段「{stage[1]}」")
    print(f"文件：{flow_dir(project) / stage[2]}")
    print(f"目标：{stage[5]}")
    print(f"动作：{stage[6]}")
    print("完成后仅在该阶段达到门禁时，将 flow-status 改为 complete。")
    return 0


def do_check(args):
    project = Path(args.dir).expanduser().resolve()
    state = load_state(project)
    error = state_error(state)
    if error:
        print(f"❌ {error}")
        return 2

    tier = state["tier"]
    errors = []
    warnings = []
    if not str(state.get("name", "")).strip():
        errors.append("state.json 的 name 为空")

    for stage in STAGES:
        req = required(stage, tier)
        status, path = stage_state(project, stage[2])
        if status == "missing":
            (errors if req else warnings).append(f"{stage[2]} 缺失")
            continue
        text = read_text(path)
        if not text:
            (errors if req else warnings).append(f"{stage[2]} 为空或无法读取")
            continue
        if PLACEHOLDER_RE.search(text):
            errors.append(f"{stage[2]} 仍有未替换的 {{{{...}}}} 占位符")
        if status == "invalid":
            errors.append(
                f"{stage[2]} 的 flow-status 哨兵无效：需唯一、完整独立成行，并位于 H1 下第 2 行"
            )
        elif status != "done":
            (errors if req else warnings).append(f"{stage[2]} 仍是 pending")
        if stage[0] == 5:
            if not any(key in text for key in ("Out of Scope", "不做", "范围外")):
                errors.append("05-spec.md 缺少 Out of Scope / 不做")
            if not any(key in text for key in ("Acceptance Criteria", "验收标准")):
                errors.append("05-spec.md 缺少验收标准")
            if not any(key in text for key in ("Evidence", "证据")):
                errors.append("05-spec.md 缺少证据要求")
        elif stage[0] == 6:
            table_ids = re.findall(r"^\|\s*(T\d+)\b", text, re.M)
            detail_ids = re.findall(r"^###\s*(T\d+)\b", text, re.M)
            task_count = len(set(table_ids + detail_ids))
            if task_count < 2:
                errors.append(f"06-tickets.md 只有 {task_count} 个不同工单 ID（至少 2 个）")
        elif stage[0] == 7 and not any(key in text for key in ("Evidence", "证据")):
            errors.append("07-acceptance.md 缺少 Evidence / 证据")
        elif stage[0] == 8 and not any(key in text for key in ("System Changes", "改系统")):
            errors.append("08-retro.md 缺少 System Changes / 改系统")

    print(f"项目：{state.get('name', '')} ｜ 档位：{tier}")
    if errors:
        print(f"❌ 确定性问题：{len(errors)} 个")
        for item in errors:
            print(f"  - {item}")
    else:
        print("✅ 确定性问题：0 个")
    if warnings:
        print(f"提示：{len(warnings)} 个（可选阶段或附加问题）")
        for item in warnings:
            print(f"  - {item}")
    if args.strict and warnings:
        print("--strict：提示按失败处理")
        return 1
    return 1 if errors else 0


def build_parser():
    parser = argparse.ArgumentParser(prog="flow.py", description="Matt Core 九阶段项目流程")
    parser.add_argument("--version", action="version", version="matt-core-flow 1.0.0")
    sub = parser.add_subparsers(dest="cmd", required=True)

    init = sub.add_parser("init", help="初始化 .matt-core/，拒绝覆盖")
    init.add_argument("dir")
    init.add_argument("--name", required=True)
    init.add_argument("--type", default="mixed", choices=list(TYPES))
    init.add_argument("--tier", default="full", choices=list(TIERS))
    init.add_argument("--template-dir", default="")
    init.set_defaults(func=do_init)

    for command, help_text, function in (
        ("status", "查看阶段状态", do_status),
        ("next", "显示下一必修阶段", do_next),
        ("check", "执行确定性结构检查", do_check),
    ):
        child = sub.add_parser(command, help=help_text)
        child.add_argument("dir")
        if command == "check":
            child.add_argument("--strict", action="store_true")
        child.set_defaults(func=function)
    return parser


def main():
    args = build_parser().parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
