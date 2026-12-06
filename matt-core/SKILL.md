---
name: matt-core
description: "将模糊需求压缩为可验收交付的九阶段项目流程。Use for cross-session, multi-agent or rework-prone app, video, design, document and operations work; maintain .matt-core artifacts, choose light/full mode, enforce gates and require evidence."
whenToUse: "用于需要前置对齐、跨会话交接、多人协作或证据验收的项目；不用于纯问答、仍在发散的脑暴，或用户明确要求直接完成的一次性小改动。"
---

# Matt Core

把决定要办的事前移，把执行圈在明确范围内，最后用证据验收并把经验回灌到系统。核心不是写更多文档，而是减少后续执行者必须自行猜测的决策。

## 开工路由

1. **先判断是否需要流程**：纯问答、方向探索、明确且可逆的一次性小改动，不自动初始化。用户明确要求直接做时尊重其选择。
2. **读取项目现状**：读取项目已有的指引文件、当前阶段文件和 `.matt-core/state.json`；不要重做已完成阶段。若发现旧版 `_流程/`，先与用户对齐迁移方式，不与 `.matt-core/` 双轨并行。
3. **选择档位**：
   - `light`：只要求 `00 / 05 / 06 / 07`，适合范围清楚、低风险、可逆的小项目。
   - `full`：九阶段全走。跨会话、多人/多代理、难逆转、返工成本高，或已经返工两次以上时必须使用。
4. **需要初始化时**：确认项目目录、项目名、类型与档位；用户已明确要求使用本流程时可直接初始化。类型取 `video | poster | doc | app | ops | mixed`。
5. **定位资源**：本 Skill 的 `scripts/`、`assets/`、`references/` 均相对于本文件所在目录解析，不假设任何工作区绝对路径。

初始化、流程原理和门禁详见 [workflow.md](references/workflow.md)。执行某阶段前，只读取 [stage-playbook.md](references/stage-playbook.md) 的对应章节；定义或执行验收时读取 [acceptance.md](references/acceptance.md)。

## 命令

```bash
python3 <skill-dir>/scripts/flow.py init <project-dir> --name "项目名" --type app --tier full
python3 <skill-dir>/scripts/flow.py status <project-dir>
python3 <skill-dir>/scripts/flow.py next <project-dir>
python3 <skill-dir>/scripts/flow.py check <project-dir>
```

`init` 不会覆盖已有 `.matt-core/`。不要通过删除目录来绕过保护；确需重建时先取得用户同意并保留备份。

## 阶段推进规则

- 一次只推进一个阶段；先读该阶段已有内容，再补缺口。
- 拷问阶段一次只问一个会影响范围、形态或验收的问题，不预设答案。
- 新名词进入 `02-glossary.md`；有真实取舍、难逆转或令人意外的决定进入 `03-adr.md`。
- 执行原型阶段时（`full` 必需，`light` 可选），至少制作两个低成本候选；正式实现前让用户选择，不替用户拍板。
- `05-spec.md` 是终点文档，`06-tickets.md` 是执行边界。实现时不得顺手扩 scope 或重构范围外内容。
- 每个阶段达到门禁后，才把对应文件第 2 行的 `<!-- flow-status: pending -->` 改为 `<!-- flow-status: complete -->`。每个文件只保留这一个完整哨兵；正文或代码块中的重复、冲突或错位哨兵会报错。
- `check` 只做确定性结构检查，不等于真实验收，也不证明产物质量。

## 必须停下来对齐的情况

- 需求互相矛盾、Spec 仍有开放问题，或实现必须偏离 Spec。
- 原型选择、不可逆决策、对外发布、权限变更、删除/覆盖既有成果。
- 涉及账密、个人名单、客户资料、未授权素材或外部上传。
- 验收缺少证据。此时报告缺什么，不写“已完成”。

## 收尾

按 Spec 逐条验收并记录命令、输出、路径、截图、哈希或其他可复核证据。完整档必须复盘，至少提出一项可执行的“改系统”动作；修改共享 Skill、模板、工具或规范前需取得所有者同意。
