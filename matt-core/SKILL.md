---
name: matt-core
description: "将模糊需求压缩为可验收交付的十阶段项目流程（含 3R 参考门：动手前先查 GitHub 最佳实践、定达标线再开工）。Use for cross-session, multi-agent or rework-prone app, video, design, document and operations work; maintain .matt-core artifacts, choose light/full mode, enforce gates and require evidence."
whenToUse: "用于需要前置对齐、跨会话交接、多人协作或证据验收的项目；也用于任何新交付物开工前只想快速过参考门（3R 轻路径）。不用于纯问答、仍在发散的脑暴，或用户明确要求直接完成的一次性小改动。"
---

# Matt Core

把决定要办的事前移，把执行圈在明确范围内，最后用证据验收并把经验回灌到系统。核心不是写更多文档，而是减少后续执行者必须自行猜测的决策。

## 开工路由

1. **先判断是否需要流程**：纯问答、方向探索、明确且可逆的一次性小改动，不自动初始化。用户明确要求直接做时尊重其选择。
2. **读取项目现状**：读取 `00-project-card.md`（项目圣经入口）、当前阶段文件和 `.matt-core/state.json`；不要重做已完成阶段。若发现旧版 `_流程/`，先与用户对齐迁移方式，不与 `.matt-core/` 双轨并行。
3. **选择档位**：
   - `light`：只要求 `00 / 05 / 06 / 07`，适合范围清楚、低风险、可逆的小项目；3R 可选，但新交付物仍建议做。
   - `full`：十阶段全走（含 3R）。跨会话、多人/多代理、难逆转、返工成本高，或已经返工两次以上时必须使用。
4. **需要初始化时**：确认项目目录、项目名、类型与档位；用户已明确要求使用本流程时可直接初始化。类型取 `video | poster | doc | app | ops | mixed`。
5. **只想查参考、不建项目**（3R 轻路径）：在项目目录写 `参考卡.md`（有 `_流程/` 就放 `_流程/参考卡.md`），按 [reference-gate.md](references/reference-gate.md) 归类、检索、落卡；交付说明首行写 `参考卡：<路径>`。这层与完整流程共用同一套标准。
6. **定位资源**：本 Skill 的 `scripts/`、`assets/`、`references/` 均相对于本文件所在目录解析，不假设任何工作区绝对路径。

初始化、流程原理和门禁详见 [workflow.md](references/workflow.md)。执行某阶段前，只读取 [stage-playbook.md](references/stage-playbook.md) 的对应章节；做参考检索时读 [reference-gate.md](references/reference-gate.md)；定义或执行验收时读 [acceptance.md](references/acceptance.md)。

## 命令

```bash
python3 <skill-dir>/scripts/flow.py init <project-dir> --name "项目名" --type app --tier full
python3 <skill-dir>/scripts/flow.py status <project-dir>
python3 <skill-dir>/scripts/flow.py next <project-dir>
python3 <skill-dir>/scripts/flow.py check <project-dir>
```

`init` 不会覆盖已有 `.matt-core/`。不要通过删除目录来绕过保护；确需重建时先取得用户同意并保留备份。旧项目（`state.json` 的 `schema` 为 1）不要求 3R，保持原有九段行为。

## 阶段推进规则

- 一次只推进一个阶段；先读该阶段已有内容，再补缺口。
- 拷问阶段一次只问一个会影响范围、形态或验收的问题，不预设答案；允许先高熵发散，到 Spec 必须收敛并写明被砍方向。
- 新名词进入 `02-glossary.md`；说不清术语时先让 AI 给 3 个候选词与定义，再选。
- 有真实取舍、难逆转或令人意外的决定进入 `03-adr.md`。
- 3R（`03r-references.md`）先于原型：候选 ≥5、选定 1–3、写借用点、记许可、定达标线与停止条件；查无对口写替代依据，不编造仓库或星数。
- 执行原型阶段时（`full` 必需，`light` 可选），至少两个低成本候选，且每个候选注明借用了 3R 的哪一条；正式实现前让用户选择，不替用户拍板。
- `05-spec.md` 是终点文档，`06-tickets.md` 是执行边界。实现时不得顺手扩 scope 或重构范围外内容；主观项的证据用录屏/截图/真实反馈，不用形容词。
- 每个阶段达到门禁后，才把对应文件第 2 行的 `<!-- flow-status: pending -->` 改为 `<!-- flow-status: complete -->`。每个文件只保留这一个完整哨兵；正文或代码块中的重复、冲突或错位哨兵会报错。
- `check` 只做确定性结构检查，不等于真实验收，也不证明产物质量。

## 必须停下来对齐的情况

- 需求互相矛盾、Spec 仍有开放问题，或实现必须偏离 Spec。
- 原型选择、不可逆决策、对外发布、权限变更、删除/覆盖既有成果。
- 涉及账密、个人名单、客户资料、未授权素材或外部上传。
- 参考与许可有疑问（GPL/AGPL/许可不明只能借思路）。
- 验收缺少证据。此时报告缺什么，不写“已完成”。

## 收尾

按 Spec 逐条验收并记录命令、输出、路径、截图、哈希或其他可复核证据。完整档必须复盘，至少提出一项可执行的“改系统”动作；复盘同时把每条坑写成下次能直接粘的规则（纠错本），修改共享 Skill、模板、工具或规范前需取得所有者同意。
