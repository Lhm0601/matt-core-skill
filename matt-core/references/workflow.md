# 九阶段流程与门禁

## 一句话原则

把模糊想法压缩成明确终点与互不重叠的执行范围。文档不是目的，减少错误决策、返工和上下文丢失才是目的。

## 项目目录

```text
<project>/
└── .matt-core/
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

`state.json` 只保存项目名、类型、档位和日期。阶段完成状态的唯一真相是各 Markdown 文件中的 `flow-status` 哨兵，避免状态文件与正文互相矛盾。

## 两种档位

- **light**：`00 / 05 / 06 / 07` 必需，其余可选。适合边界明确、可逆、低风险的小项目。
- **full**：九阶段全部必需。跨会话、多人或多代理协作、返工成本高、难逆转，以及已返工两次以上的项目使用完整档。
- 纯脑暴、事实问答或用户明确要求直接完成的小改动，可以不建立流程。

档位控制文档开销，不降低证据标准。`light` 也不能用“已完成”代替验收证据。

## 九阶段门禁

| # | 阶段 | 文件 | 进入下一阶段的条件 |
|---|---|---|---|
| 0 | 项目卡 | `00-project-card.md` | 一句话目标、终点交付物、可验证验收线、范围外事项写清 |
| 1 | 拷问 | `01-grilling.md` | 关键分歧已有答案，主要使用场景与不适用场景明确 |
| 2 | 术语表 | `02-glossary.md` | 核心名词有定义和“不是什么”，命名口径统一 |
| 3 | ADR | `03-adr.md` | 有真实取舍或难逆转的决定均记录背景、取舍和可逆性 |
| 4 | 原型 | `04-prototype.md` | 至少两个候选、有用户评价、明确选择与放弃理由 |
| 5 | 规格 | `05-spec.md` | 目标、用户故事、做/不做、验收标准、证据与开放问题齐全 |
| 6 | 工单 | `06-tickets.md` | 每张工单范围单一、依赖明确、可独立验收，尽量无文件冲突 |
| 7 | 实现与验收 | `07-acceptance.md` | 工单逐项完成，Spec 逐条验收并附可复核证据 |
| 8 | 复盘 | `08-retro.md` | 记录数字、根因，以及至少一项改模板/工具/SOP 的动作 |

没有达到门禁时，停在该阶段补信息或请用户决定，不把未决问题悄悄推给实现者。

## 状态与命令

```bash
python3 <skill-dir>/scripts/flow.py init <project-dir> --name "项目名" --type mixed --tier full
python3 <skill-dir>/scripts/flow.py status <project-dir>
python3 <skill-dir>/scripts/flow.py next <project-dir>
python3 <skill-dir>/scripts/flow.py check <project-dir>
```

- `init`：创建九份模板和 `state.json`；已有 `.matt-core/` 时拒绝覆盖。
- `status`：展示所有阶段、当前档位与必修进度。
- `next`：指出第一个未完成的必修阶段及其目标。
- `check`：检查缺文件、未完成哨兵、残留占位符，以及 Spec、工单、验收和复盘的基本结构。
- `check --strict`：把可选文件缺失或待填写等提示也视为失败。

阶段完成后，仅修改该文件的哨兵：

```html
<!-- flow-status: complete -->
```

每个阶段文件必须在第 1 行有 H1、第 2 行有且只有一个完整 HTML 哨兵。正文或代码块中的完整哨兵会被视为重复；错位、缺失或 `pending / complete` 冲突都会报状态异常，不能被当成完成。

不要为了让检查通过而提前改状态。

## 反模式

- 跳过拷问直接做正式版。
- 把 Spec 写成愿望清单，没有 Out of Scope 和可判定的验收标准。
- 多张工单修改同一范围，导致并行冲突。
- 把“脚本运行成功”当成“产物验收通过”。
- 复盘只有感受，没有能改变下次行为的系统动作。
- 为了让工具显示绿色而伪造状态、证据或用户选择。
