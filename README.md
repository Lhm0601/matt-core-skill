# Matt Core Skill

一个把**决策前移、阶段门禁、文件交接、证据验收和系统复盘**串起来的单主 Skill。

它从 Matt Pocock 的公开工作流获得方法论启发，并独立泛化到软件、视频、海报、文档、运营和混合项目；不是 Matt Pocock 官方 Skill。来源见 [ATTRIBUTION.md](ATTRIBUTION.md)。

## 核心结构

- **一个主入口**：`matt-core/SKILL.md` 负责适用判断、档位选择与阶段路由。
- **九阶段门禁**：项目卡 → 拷问 → 术语表 → ADR → 原型 → Spec → 工单 → 实现验收 → 复盘。
- **两种档位**：`light` 只要求 00/05/06/07；`full` 要求全部阶段。
- **项目文件自包含**：所有阶段状态保存在项目的 `.matt-core/`，不依赖某个 AI 的记忆。
- **确定性工具**：`flow.py` 提供 `init / status / next / check`，只使用 Python 标准库。
- **证据驱动**：结构检查不冒充真实验收，完整档复盘必须提出改系统的动作。

## 仓库结构

```text
matt-core-skill/
├── matt-core/
│   ├── SKILL.md
│   ├── references/
│   │   ├── workflow.md
│   │   ├── stage-playbook.md
│   │   └── acceptance.md
│   ├── assets/templates/
│   └── scripts/flow.py
├── tests/test_flow.py
├── README.md
├── ATTRIBUTION.md
└── LICENSE
```

## 安装

### DeepSeek Harness / 支持 `.agents/skills` 的宿主

将 `matt-core/` 整个目录复制到项目的 `.agents/skills/`：

```bash
git clone https://github.com/Lhm0601/matt-core-skill.git
mkdir -p .agents/skills
cp -R matt-core-skill/matt-core .agents/skills/
```

DeepSeek Harness 也支持项目级 `.dsh/skills/` 和用户级 `~/.agents/skills/`；本仓库采用共享的 `.agents/skills` 布局。重新打开会话或让宿主刷新 Skill 目录后，对 AI 说：

```text
用 matt-core 推进这个项目，先完成对齐和 Spec，不要直接实现。
```

宿主支持斜杠调用时，也可使用 `/matt-core`。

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
├── 00-project-card.md
├── 01-grilling.md
├── 02-glossary.md
├── 03-adr.md
├── 04-prototype.md
├── 05-spec.md
├── 06-tickets.md
├── 07-acceptance.md
├── 08-retro.md
└── state.json
```

本版不会自动读取旧版 `_流程/` 与中文阶段文件。已有项目应先备份并明确迁移，不要让两套目录同时承担状态真相。

## 测试

要求 Python 3.9+，无第三方依赖：

```bash
python3 -m unittest discover -s tests -v
```

## 边界

不要向流程文件写入账密、未脱敏个人名单、客户秘密或其他不应入库的信息。对外发布、覆盖成果和不可逆操作仍需用户明确确认。

## License

[MIT](LICENSE) © 2026 Lhm0601
