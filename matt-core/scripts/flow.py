#!/usr/bin/env python3
"""Matt Core ten-stage project workflow CLI (standard library only).

Stages 0-8 keep their original numbering; 3R (reference gate) sits between
ADR and prototype and only applies to projects created with schema >= 2, so
existing nine-stage projects keep working unchanged.
"""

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
SCHEMA = 3
CONFIRMED_NAME = "00-confirmed.md"
CONFIRMED_STATUSES = ("已确认", "待确认")
DECISION_TAG_RE = re.compile(r"^[-*]\s*\[(已确认|待确认)\]\s*(.+)$")
GOAL_HEADING_RE = re.compile(r"^##\s*目标复述", re.M)
SECTION_HEADING_RE = re.compile(r"^##\s", re.M)
GOAL_LABEL_RE = re.compile(r"^\s*[-*]?\s*(?:目标|问题|已确认[^：:]*)[：:]\s*")
GOAL_DATE_RE = re.compile(r"20\d{2}-\d{2}-\d{2}")

# id, label, filename, required in full, required in light, goal, next action
STAGES = [
    (0, "项目卡", "00-project-card.md", True, True,
     "写清一句话目标、终点交付物、验收线与范围外事项",
     "补全项目卡与 00-confirmed.md 确认台账：每个影响范围/形态/验收的决定，写明用户原话与状态；信息不足时一次只问一个问题。"),
    (1, "拷问", "01-grilling.md", True, False,
     "通过一次一问消除关键分歧",
     "围绕为什么、谁使用、用来干什么继续拷问，并记录答案的影响。"),
    (2, "术语表", "02-glossary.md", True, False,
     "统一核心术语与命名口径",
     "为核心名词写定义与‘不是什么’，有争议的候选词做场景测试。"),
    (3, "ADR", "03-adr.md", True, False,
     "记录真实取舍、可逆性与决定理由",
     "只把有真实取舍、难逆转或令人意外的决定写成 ADR。"),
    ("3R", "参考与基准", "03r-references.md", True, False,
     "先找参考、定达标线，再开始做原型",
     "按分类表检索：候选≥5，选定 1–3 写借用点，记许可与达标线；查无对口写替代依据。"),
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
    "00-confirmed.md": """# Confirmation Ledger · {{PROJECT_NAME}}

> 每个影响范围、形态或验收的决定，必须有一行记录用户原话/来源；标“待确认”的项不得进入 05-spec 的已定范围。

| # | 决策 | 用户原话 / 来源 | 日期 | 状态 |
|---|---|---|---|---|
| 1 |  |  |  | 待确认 |
""",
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
    "03r-references.md": """# 参考与基准 · {{PROJECT_NAME}}
<!-- flow-status: pending -->

## 1. 归类与检索

## 2. 候选（≥5）
| # | 仓库/作品 | 路 | 星数 | 最近更新 | 许可 | 相关度 |
|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |
| 4 |  |  |  |  |  |  |
| 5 |  |  |  |  |  |  |

## 3. 选定与借用点（1–3）

## 4. 达标线与停止条件
- 参照物：
- 算够的标准：
- 预算上限：

## 5. 能力边界
- 已知做不好：
- 绕法：

## 6. 许可与排除

## 7. 验收点
- [ ] 借用点 → 文件/版本
- [ ] 许可已记、红线已查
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


def schema_of(state):
    try:
        return int(state.get("schema", 1))
    except (TypeError, ValueError):
        return 1


def stage_enabled(stage, state):
    """3R applies to schema>=2 projects; schema 1 keeps the nine-stage behavior."""
    if stage[0] == "3R":
        return schema_of(state) >= 2
    return True


def required(stage, tier, state):
    if not stage_enabled(stage, state):
        return False
    return stage[3] if tier == "full" else stage[4]


def candidate_count(text):
    """Count numbered candidate rows whose name cell is filled."""
    count = 0
    for line in text.splitlines():
        if not line.lstrip().startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) >= 2 and re.fullmatch(r"\d+", cells[0]) and cells[1]:
            count += 1
    return count


def goal_restatement_issues(text):
    """Gate 0 -> 1: the project card must carry a confirmed goal restatement."""
    issues = []
    match = GOAL_HEADING_RE.search(text)
    if not match:
        return [
            "00-project-card.md 缺少「## 目标复述」段：先用 2–4 句复述用户目标与真正的问题，"
            "用户确认后再进 01 拷问"
        ]
    rest = text[match.end():]
    following = SECTION_HEADING_RE.search(rest)
    section = rest[:following.start()] if following else rest
    body = []
    for line in section.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith(">"):
            continue
        stripped = GOAL_LABEL_RE.sub("", stripped).strip()
        if stripped:
            body.append(stripped)
    if len("".join(body)) < 20:
        issues.append(
            "00-project-card.md 的「目标复述」不足 20 字：写清用户目标与真正的问题"
        )
    if "已确认" not in section:
        issues.append(
            "00-project-card.md 的「目标复述」未标「已确认」：先让用户确认，再进 01 拷问"
        )
    if not GOAL_DATE_RE.search(section):
        issues.append(
            "00-project-card.md 的「目标复述」缺少确认日期（YYYY-MM-DD）"
        )
    return issues


def decision_bullets(text):
    """Return bullet lines under the 关键决定 / Key decisions heading."""
    bullets = []
    inside = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            inside = (
                "关键决定" in stripped
                or stripped.lstrip("# ").strip().lower() in ("key decisions", "decisions")
            )
            continue
        if inside and stripped.startswith(("- ", "* ")):
            bullets.append(stripped)
    return bullets


def ledger_rows(text):
    """Parse numbered rows of the confirmation ledger (5 columns)."""
    rows = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if len(cells) < 5 or not re.fullmatch(r"\d+", cells[0]):
            continue
        rows.append({
            "no": cells[0],
            "decision": cells[1],
            "source": cells[2],
            "date": cells[3],
            "status": cells[4],
        })
    return rows


def shares_run(left, right, length=8):
    """True when two strings share a run of at least `length` characters."""
    left = left.strip()
    if not left:
        return False
    if len(left) < length:
        return left in right
    return any(left[i:i + length] in right for i in range(len(left) - length + 1))


def confirmation_errors(project, spec_done):
    """Schema>=3: decisions must be tagged and backed by the confirmation ledger."""
    errors = []
    ledger_path = flow_dir(project) / CONFIRMED_NAME
    if not ledger_path.exists():
        errors.append(
            f"{CONFIRMED_NAME} 缺失：把每个影响范围/形态/验收的决定记成一行（用户原话 + 日期 + 状态）"
        )
        return errors
    ledger_text = read_text(ledger_path)
    if not ledger_text.strip():
        errors.append(f"{CONFIRMED_NAME} 为空")
        return errors
    if PLACEHOLDER_RE.search(ledger_text):
        errors.append(f"{CONFIRMED_NAME} 仍有未替换的 {{{{...}}}} 占位符")
    rows = ledger_rows(ledger_text)
    if not rows and spec_done:
        errors.append(
            f"{CONFIRMED_NAME} 没有可解析的确认行；表头应为 | # | 决策 | 用户原话 / 来源 | 日期 | 状态 |"
        )
    for row in rows:
        if row["status"] not in CONFIRMED_STATUSES:
            errors.append(
                f"{CONFIRMED_NAME} 第 {row['no']} 行状态必须是 已确认/待确认，实际：{row['status'] or '空'}"
            )
        if not row["decision"]:
            errors.append(f"{CONFIRMED_NAME} 第 {row['no']} 行缺少决策描述")
        if row["status"] == "已确认" and not row["source"]:
            errors.append(
                f"{CONFIRMED_NAME} 第 {row['no']} 行标了已确认，但没有记用户原话/来源"
            )

    card_path = flow_dir(project) / "00-project-card.md"
    bullets = decision_bullets(read_text(card_path))
    confirmed_rows = [row for row in rows if row["status"] == "已确认"]
    pending = []
    for bullet in bullets:
        match = DECISION_TAG_RE.match(bullet)
        if not match:
            errors.append(
                "00-project-card.md 的关键决定未标状态："
                f"{bullet[:40]}（应以 [已确认] / [待确认] 开头）"
            )
            continue
        tag, text = match.group(1), match.group(2).strip()
        if tag == "待确认":
            pending.append(text)
            continue
        if not any(shares_run(text, row["decision"]) for row in confirmed_rows):
            errors.append(
                "00-project-card.md 标了 [已确认]，但台账没有对应确认记录："
                f"{text[:40]}（把同一决策写进 {CONFIRMED_NAME} 并填用户原话）"
            )
    if spec_done:
        if pending:
            errors.append(
                "05-spec.md 已完成，但关键决定仍有待确认项："
                + "；".join(item[:30] for item in pending)
                + "（先回用户确认，或移入 Spec 的开放问题）"
            )
        if not confirmed_rows:
            errors.append(
                f"05-spec.md 已完成，但 {CONFIRMED_NAME} 没有任何『已确认』记录"
                "（至少记下用户授权/已确认的那一条）"
            )
    return errors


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
        if not stage_enabled(stage, state):
            continue
        if required(stage, tier, state) and stage_state(project, stage[2])[0] != "done":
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

    ledger_source = template_dir / CONFIRMED_NAME
    ledger_raw = (
        read_text(ledger_source)
        if ledger_source.exists()
        else FALLBACK_TEMPLATES[CONFIRMED_NAME]
    )
    write_atomic(
        flow_dir(project) / CONFIRMED_NAME,
        fill_template(ledger_raw, args.name.strip(), args.type, args.tier, today),
    )

    save_state(project, {
        "schema": SCHEMA,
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
        if not stage_enabled(stage, state):
            continue
        req = required(stage, tier, state)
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

    if schema_of(state) >= SCHEMA:
        ledger_path = flow_dir(project) / CONFIRMED_NAME
        if not ledger_path.exists():
            print(f"\n❌ 确认台账：{CONFIRMED_NAME} 缺失")
        else:
            rows = ledger_rows(read_text(ledger_path))
            confirmed = sum(1 for row in rows if row["status"] == "已确认")
            pending = sum(1 for row in rows if row["status"] == "待确认")
            print(f"\n确认台账：{confirmed} 已确认 / {pending} 待确认（{CONFIRMED_NAME}）")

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
    file_status = {}
    if not str(state.get("name", "")).strip():
        errors.append("state.json 的 name 为空")

    for stage in STAGES:
        if not stage_enabled(stage, state):
            continue
        req = required(stage, tier, state)
        status, path = stage_state(project, stage[2])
        file_status[stage[2]] = status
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
        if stage[0] == 0 and status == "done" and schema_of(state) >= SCHEMA:
            errors.extend(goal_restatement_issues(text))
        elif stage[0] == 5:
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
        elif stage[0] == "3R" and status == "done":
            count = candidate_count(text)
            if count < 5:
                errors.append(f"03r-references.md 候选不足 5 个（当前 {count} 个）")
            missing = [key for key in ("选定", "借用点", "许可") if key not in text]
            if not any(key in text for key in ("达标线", "停止条件")):
                missing.append("达标线/停止条件")
            if missing:
                errors.append("03r-references.md 缺少：" + "、".join(missing))

    if schema_of(state) >= SCHEMA:
        errors.extend(
            confirmation_errors(project, file_status.get("05-spec.md") == "done")
        )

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
    parser = argparse.ArgumentParser(
        prog="flow.py", description="Matt Core 十阶段项目流程（含 3R 参考门）")
    parser.add_argument("--version", action="version", version="matt-core-flow 2.2.0")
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
