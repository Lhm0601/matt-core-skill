# Matt Core Skill

一个把**决策前移、阶段门禁、文件交接、证据验收和系统复盘**串起来的单主 Skill。

它从 Matt Pocock 的公开工作流获得方法论启发，并独立泛化到软件、视频、海报、文档、运营和混合项目；不是 Matt Pocock 官方 Skill。来源见 [ATTRIBUTION.md](ATTRIBUTION.md)。

## 核心结构

- **一个主入口**：`matt-core/SKILL.md` 负责适用判断、档位选择与阶段路由。
- **开工先复述（0→1 门禁）**：动工前用自己的话复述「用户目标 / 真正的问题 / 由此判断的范围」，确认后补日期；`check` 发现「目标复述」缺内容、缺「已确认」或缺日期就报错，挡住 01。
- **十阶段门禁**：项目卡 → 拷问 → 术语表 → ADR → **3R 参考与基准** → 原型 → Spec → 工单 → 实现验收 → 复盘。
- **3R 参考门**：动手前先查 GitHub 最佳实践（候选 ≥5、借用点、许可、达标线），并支持“只查参考、不建项目”的轻路径。
- **两种档位**：`light` 只要求 00/05/06/07；`full` 要求全部阶段。
- **项目文件自包含**：所有阶段状态保存在项目的 `.matt-core/`，不依赖某个 AI 的记忆。
- **确定性工具**：`flow.py` 提供 `init / status / next / check`，只使用 Python 标准库。
- **证据驱动**：结构检查不冒充真实验收，完整档复盘必须提出改系统的动作。
- **旧项目兼容**：`schema: 1` 不要求 3R；`schema < 3` 不检查确认台账；新项目写入 `schema: 3`。

## 仓库结构

```text
04_代码/matt-core-skill/
├── matt-core/
│   ├── SKILL.md
│   ├── references/
│   │   ├── workflow.md
│   │   ├── stage-playbook.md
│   │   ├── reference-gate.md
│   │   └── acceptance.md
│   ├── assets/templates/
│   └── scripts/flow.py
├── tests/test_flow.py
├── README.md
├── ATTRIBUTION.md
└── LICENSE
```

## 安装

### 一条命令（推荐）

```bash
git clone https://github.com/Lhm0601/matt-core-skill.git
cd matt-core-skill

./install.sh --global        # ~/.dsh/skills、~/.codex/skills、~/.claude/skills（存在才装）
./install.sh --project .     # 装到当前项目的 .agents/skills/
./install.sh --target DIR    # 装到指定技能目录
```

安装器会自检版本；重复执行时先把旧目录备份成 `matt-core.bak-<时间戳>`。

### DeepSeek Harness / 支持 `.agents/skills` 的宿主

将 `matt-core/` 整个目录复制到项目的 `.agents/skills/`：

```bash
mkdir -p .agents/skills
cp -R 04_代码/matt-core-skill/matt-core .agents/skills/
```

装到用户级（所有项目可用）：`cp -R 04_代码/matt-core-skill/matt-core ~/.dsh/skills/`。

DeepSeek Harness 也支持项目级 `.dsh/skills/` 和用户级 `~/.agents/skills/`；本仓库采用共享的 `.agents/skills` 布局。重新打开会话或让宿主刷新 Skill 目录后，对 AI 说：

```text
用 matt-core 推进这个项目，先完成对齐和 Spec，不要直接实现。
```

宿主支持斜杠调用时，也可使用 `/matt-core`。

只想在动手前查参考、不建项目时，直接说“过 3R / 查参考”，AI 会按 `references/reference-gate.md` 在项目目录写 `参考卡.md`。

## 手动使用 CLI

以下示例假设 Skill 已安装到当前项目的 `.agents/skills/matt-core/`：

```bash
# 初始化完整档
python3 .agents/skills/matt-core/scripts/flow.py init . \
  --name "示例项目" --type app --tier full

# 查看进度与下一步
python3 .agents/skills/matt-core/scripts/flow.py status .
python3 .agents/skills/matt-core/scripts/flow.py next .

# 确定性结构检查
python3 .agents/skills/matt-core/scripts/flow.py check .
```

`--type` 可选：`video | poster | doc | app | ops | mixed`。
`--tier` 可选：`full | light`。

已有 `.matt-core/` 时，`init` 会拒绝覆盖。阶段完成后，将对应文件中的：

```html
<!-- flow-status: pending -->
```

改为：

```html
<!-- flow-status: complete -->
```

只有真正达到阶段门禁时才改状态。每个文件必须在第 1 行有 H1、第 2 行有且只有一个完整 HTML 哨兵；正文或代码块里的重复哨兵、错位或冲突都会报错，不能用来绕过门禁。

## 项目中的结构

```text
.matt-core/
├── 00-confirmed.md
├── 00-project-card.md
├── 01-grilling.md
├── 02-glossary.md
├── 03-adr.md
├── 03r-references.md
├── 04-prototype.md
├── 05-spec.md
├── 06-tickets.md
├── 07-acceptance.md
├── 08-retro.md
└── state.json
```

本版不会自动读取旧版 `_流程/` 与中文阶段文件。已有项目应先备份并明确迁移，不要让两套目录同时承担状态真相。

`schema: 1` 的旧项目不需要 3R，也不会被自动改造；需要补做时手工复制对应模板并把哨兵改为 pending。`00-confirmed.md` 是确认台账：每个影响范围/形态/验收的决定记「用户原话 + 日期 + 状态」，项目卡「关键决定」用 `[已确认]` / `[待确认]` 标注；Spec 完成时不得残留 `[待确认]`。

## 测试

要求 Python 3.9+，无第三方依赖：

```bash
python3 -m unittest discover -s tests -v
```

## 边界

不要向流程文件写入账密、未脱敏个人名单、客户秘密或其他不应入库的信息。对外发布、覆盖成果和不可逆操作仍需用户明确确认。

## License

[MIT](LICENSE) © 2026 Lhm0601
