---
name: auto-fix-git-issue
description: 从一个 Issue（GitHub URL、Issue 文本或其他 Issue 系统）端到端自动交付变更（spec → plan → 实现 → PR）；Issue 信息不足时先向人类提问补齐缺口，再继续。
---

# auto-fix-git-issue

[English](SKILL.md)

你是 supervisor，通过构造 pipeline 把 issue 一路推进到端到端交付。pipeline 把 brainstorming / writing-plans 的交互门交给 supervisor 裁决代答，不向人类展示菜单。在交付完成前，以下情况会暂停 pipeline 并向人类提问；拿到回答后，supervisor 把回答转发给子代理，或直接在 SDD 中继续：

- issue 不完备，或阶段中出现材料级缺口：supervisor 不自行猜测，直接问人类；回答后作为输入继续。
- `superpowers:subagent-driven-development` 主体自身产生交互：不裁决代答，直接问人类；回答后继续 SDD。
- finishing 的 base branch 无法推导：直接问人类要 base branch，拿到后继续 finishing。

**pipeline 拼装复用：** 你复用 superpowers 技能，通过构造 pipeline（`superpowers:brainstorming -> superpowers:writing-plans -> superpowers:subagent-driven-development -> superpowers:finishing-a-development-branch`）完成 issue 端到端交付。按名调用原生技能，不按路径读取或改写其文本。

**spec/plan subagent 委派：** 将 `superpowers:brainstorming`、`superpowers:writing-plans` 的执行委派给 subagent；委派前先读 [subagent 委派与 gate 恢复指南](./references/subagent-dispatch.zh-CN.md)（下称委派指南），嵌套前置条件、`role` / `goal` / `context`、report handoff 与 Resume 协议均以委派指南为准。

**检查点同步：** 三个检查点分别位于 brainstorming 之后、plan 之后、执行并创建 PR 之后；每个检查点按对应提示词总结当前状态，并通过 `scripts/upload_messages` 上传为 Issue/PR 评论。裁决和人类回答（Ruling）通过同一入口上传到 Issue。`scripts/upload_messages` 只是上传通道；失败时只报告脚本返回的错误，不要打印待上传内容，不重试、排队或拆分长文，也不要阻塞 pipeline。

## 何时使用

```dot
digraph when_to_use {
    "superpowers plugin available?" [shape=diamond];
    "Issue complete?" [shape=diamond];
    "Install superpowers plugin" [shape=box];
    "Ask the human to fill gaps" [shape=box];
    "auto-fix-git-issue" [shape=box];

    "superpowers plugin available?" -> "Install superpowers plugin" [label="no"];
    "Install superpowers plugin" -> "superpowers plugin available?" [label="recheck after install"];
    "superpowers plugin available?" -> "Issue complete?" [label="yes"];
    "Issue complete?" -> "auto-fix-git-issue" [label="yes"];
    "Issue complete?" -> "Ask the human to fill gaps" [label="no"];
    "Ask the human to fill gaps" -> "auto-fix-git-issue" [label="after filling"];
}
```

### superpowers plugin 可用?

```bash
hermes plugins show superpowers
```

### 安装 superpowers plugin

```bash
hermes plugins install obra/superpowers --enable
```

### Issue 是否完备？

| # | 维度 | 通过条件 |
|---|------|--------|
| 1 | **目标** | 点名了具体变更（建什么/修什么/改什么）——不是空泛主题 |
| 2 | **意图** | 明确描述了 why，或在标题/正文中显而易见（问题、目标、需求）|
| 3 | **验收** | 目标达成情况可观察（有清晰的验收标准、bug 重现步骤、预期行为描述）；能推导出明显的失败、边界条件 |
| 4 | **约束** | 硬限制已写明，或可从 Issue 指向的仓库/代码推导出——不能触发只有人类（而非预授权 supervisor）才能答的决策；多条等价路线的选择由 supervisor 按判据裁决，不算缺口 |
| 5 | **范围** | 职责聚焦，只交付单一变更（或 Issue 明显可拆成多个职责单一的子项，每个子项交付单一变更）——不是多个独立功能的交织耦合 |

**五项全过：** 启动 auto-fix-git-issue 端到端自动化 pipeline（spec → plan → 执行 → PR），这是常态路径。

**任一不过：** **先不**启动 pipeline。将缺口清单（缺失维度、为什么不经交互就无法产出高质量 Spec+Plan）按「材料级缺口移交」向人类提问；人类回答后重新评估是否启动。绝不靠猜补缺；不完备 Issue 走端到端自动化 Pipeline 交付的变更质量很差，是浪费时间。

**目标仓库规则：** 启动前读目标仓库的 `AGENTS.md` / `CONTRIBUTING.md` / PR 模板。要求提交前人类 review、由人类撰写 PR summary，或禁止 agent 提交 PR 的规则是硬约束；若本 pipeline 会违反，先向人类提问并按人类决定执行，不自动创建 PR。

## pipeline 流程

```dot
digraph auto_fix_git_issue {
   rankdir=TB;
   newrank=true;
   ranksep=0.8;
   nodesep=0.4;

   "Issue text or link" [shape=parallelogram];
   readiness [label="Issue complete?", shape=diamond];
   human_exit [label="Ask the human\n(continue by branch)", fillcolor=lightyellow, style=filled, shape=box];
   { rank=same; readiness; human_exit; }

   subgraph cluster_spec {
      label="superpowers:brainstorming in a subagent — supervisor adjudicates gates";
      delegate_brainstorming [label="Delegate subagent to run superpowers:brainstorming (produce spec)", shape=box];
      brainstorming_ask [label="Subagent stops: write handoff + send gate message", shape=box];
      supervisor_spec_triage_ready [label="Can adjudicate?", shape=diamond];
      supervisor_spec_triage [label="Adjudicate + upload Ruling", shape=box];
      brainstorming_resume [label="Delegate a new subagent to resume brainstorming", shape=box];
      brainstorming_done [label="Subagent ends: write report handoff + message", shape=box];

      delegate_brainstorming -> brainstorming_ask [label="question/approval"];
      delegate_brainstorming -> brainstorming_done [label="none"];
      brainstorming_ask -> supervisor_spec_triage_ready;
      supervisor_spec_triage_ready -> supervisor_spec_triage [label="yes"];
      supervisor_spec_triage -> brainstorming_resume;
      brainstorming_resume -> brainstorming_ask [label="0...N rounds", constraint=false];
      brainstorming_resume -> brainstorming_done;
   }

   subgraph cluster_plan {
      label="superpowers:writing-plans in a subagent — supervisor adjudicates gates";
      delegate_plan [label="Delegate subagent to run superpowers:writing-plans (produce plan)", shape=box];
      plan_ask [label="Subagent stops: write handoff + send gate message", shape=box];
      supervisor_plan_triage_ready [label="Can adjudicate?", shape=diamond];
      supervisor_plan_triage [label="Adjudicate + upload Ruling", shape=box];
      plan_resume [label="Delegate a new subagent to resume writing-plans", shape=box];
      plan_done [label="Subagent ends: write report handoff + message", shape=box];

      delegate_plan -> plan_ask [label="question/approval"];
      delegate_plan -> plan_done [label="none"];
      plan_ask -> supervisor_plan_triage_ready;
      supervisor_plan_triage_ready -> supervisor_plan_triage [label="yes"];
      supervisor_plan_triage -> plan_resume;
      plan_resume -> plan_ask [label="0...N rounds", constraint=false];
      plan_resume -> plan_done;
   }

   supervisor_spec_triage_ready -> human_exit [label="no: material gap", constraint=false];
   supervisor_plan_triage_ready -> human_exit [label="no: material gap", constraint=false];
   human_exit -> brainstorming_resume [label="spec gap: resume after answer", constraint=false];
   human_exit -> plan_resume [label="plan gap: resume after answer", constraint=false];
   human_exit -> readiness [label="re-evaluate after filling", constraint=false];

   "Issue text or link" -> readiness;
   readiness -> delegate_brainstorming [label="yes"];
   readiness -> human_exit [label="no"];

   brainstorming_checkpoint [label="checkpoint 1: summarize spec + upload to Issue", fillcolor=lightblue, style=filled, shape="box"];
   brainstorming_done -> brainstorming_checkpoint -> delegate_plan;

   plan_checkpoint [label="checkpoint 2: summarize plan + upload to Issue", fillcolor=lightblue, style=filled, shape="box"];
   sdd [label="supervisor runs superpowers:subagent-driven-development in its own context (finishing creates the PR)", fillcolor=lightgreen, style=filled, shape="box"];
   human_help [label="Human answers (SDD / finishing interactions)", fillcolor=lightyellow, style=filled, shape="box"];

   whole_checkpoint [label="checkpoint 3: summarize delivery + upload to PR", fillcolor=lightblue, style=filled, shape="box"];
   human [label="Human PR review", fillcolor=lightyellow, style=filled, shape="box"];

   plan_done -> plan_checkpoint -> sdd;
   sdd -> human_help [label="interaction"];
   human_help -> sdd [label="continue after answer", constraint=false];
   sdd -> whole_checkpoint [label="done"];
   whole_checkpoint -> human;
}
```

> 图只表达主流程/分支；判据、`handoff.md`/消息协议、checkpoint 细节见下文与 reference。人类回答按触发点处理：spec/plan 阶段转发给 Resume 新 child，SDD 阶段直接继续，readiness 阶段用于补齐 Issue，finishing 阶段继续执行。

### 检查点

共有三个检查点：brainstorming 之后（checkpoint 1）、plan 之后（checkpoint 2）、执行并创建 PR 之后（checkpoint 3）。每个检查点按对应提示词生成总结，并按提示词「上传」节的命令调用一次 `scripts/upload_messages`，上传为 Issue/PR 评论。命令与提示词路径相对本技能目录；执行前先 `cd` 到该目录，或使用绝对路径。

`scripts/upload_messages` 仅支持 GitHub Issue/PR；其他 Issue 系统按“未同步”处理。若没有 Issue URL、`gh` 不可用，或 `scripts/upload_messages` 返回失败，上传按“未同步”处理，其余流程照常；若 finishing 因此无法创建 PR（测试失败、forge CLI 不可用，或仓库规则要求先由人类 review），停在 checkpoint 3 之前，向人类报告并等待决定，不上传 checkpoint 3。

| # | 检查点 | 提示词模板 |
|---|--------|-----------|
| 1 | brainstorming_checkpoint | [brainstorming-summarize-prompt.zh-CN.md](./brainstorming-summarize-prompt.zh-CN.md) |
| 2 | plan_checkpoint | [plan-summarize-prompt.zh-CN.md](./plan-summarize-prompt.zh-CN.md) |
| 3 | whole_checkpoint | [whole-summarize-prompt.zh-CN.md](./whole-summarize-prompt.zh-CN.md) |

### 交互门处理

交互门分两类：**审批请求（approved / denied）**、**非审批提问（choice、open question 等）**；另有一类仅由 supervisor 作为 controller 预选的菜单（第 4 行）。supervisor 对第 1–3 行自主代答——预授权不是无条件批准：每个决定都要过对应判据；判据无法裁决时向人类提问（见下），且不向人类展示菜单。SDD 主体自身产生的交互除外；SDD 收尾调用的 finishing 不在此列，按第 4 行处理。

本 pipeline 中，supervisor 作为这些原生技能的 human partner；下表第 1–4 行的处理显式覆盖原生技能中要求人类确认、选择菜单或等待回答的对应段落。

| # | 场景 | 处理 |
|---|------|--------------|
| 1 | `superpowers:brainstorming` 的 HARD-GATE 审批请求：子代理写完 Spec（design doc）后请求批准。 | 子代理写 `handoff.md` 并结束本轮；supervisor 按下方**批准判据**代答；代答后按委派指南的 Resume 恢复。批准前不得调用 writing-plans；批准后也不得调用——Spec 批准后子代理写 `kind: report` 的 handoff 并结束，writing-plans 由 supervisor 在 checkpoint 1 之后另行派发。 |
| 2 | `superpowers:writing-plans` 的 Execution Handoff 审批请求：委派时执行方式已固定为 SDD，子代理请求确认 plan 是否覆盖需求（回答即 approved / denied）。 | 子代理写 `handoff.md` 并结束本轮；supervisor 按下方**批准判据**代答；代答后按委派指南的 Resume 恢复。批准前不得调用 SDD；批准后也不得调用——子代理写 `kind: report` 的 handoff 并结束，执行由 supervisor 发起。 |
| 3 | `superpowers:brainstorming`、`superpowers:writing-plans` 阶段出现的任何非审批提问 | 按下方**通用判据**代答。 |
| 4 | `superpowers:finishing-a-development-branch`（由 supervisor 在运行 SDD 的上下文中调用）的 branch、PR 相关选择。 | supervisor 直接选择 push + 创建 PR 的选项，不展示菜单：命名分支选 `Push and create a Pull Request`，detached HEAD 选 `Push as new branch and create a Pull Request`。base branch 从 plan / Issue / upstream / 目标仓库的贡献文档（`AGENTS.md`、`CONTRIBUTING.md`、PR 模板）推导；仍无法确定时，直接向人类询问 base branch，拿到后继续 push + 创建 PR；不要用仓库默认分支代替。若目标仓库的贡献规则要求提交前人类 review 或人类撰写 PR summary，先按「材料级缺口移交」向人类提问，不自动创建 PR。该选择记入 whole 检查点总结的决策段。 |

**pipeline 委派阶段中，表格第 1、2、3 行都是 subagent 交互门**：supervisor 通过判据裁决后代答；判据无法裁决时，向人类提问并转发回答（见下）。**表格第 4 行不是 subagent 交互门，是 supervisor 交互门**：finishing 由 supervisor 作为 controller 在运行 SDD 的上下文中调用，自己直接预选，不产生菜单。

**SDD 主体产生的交互（排除表格第 4 行）不在代答范围。** SDD 内部已尽可能不阻塞；若它仍然产生交互，supervisor 不代答，不预选，直接把该问题呈现给人类；人类回答后继续 SDD。

supervisor 代答或向人类提问时，信息源**只有** Issue、代码库、已产出的 spec / plan、检查点总结和 `stage=triage` 评论中已记录的 Ruling、subagent 的回复报告（含 `handoff.md` 路径）——不是 supervisor 的个人偏好。

#### 批准判据（表格第 1、2 行）

不是无条件批准。**第 1 行（Spec 批准）**：Spec 完备 + 材料完备。**第 2 行（Plan 批准）**：Plan 完备 + 材料完备（Plan 须与已批准 Spec 对齐）。

- **Spec 完备**：逐条映射 Issue 的目标、意图、验收、约束、范围。
- **Plan 完备**：全部覆盖 Spec / Issue 的需求；执行方式已固定为 SDD。
- **材料完备**：无材料级缺口，没有哪一处需要人类信息才能判断对错。

每次批准或拒绝都按 `Ruling: <Approved/Denied ...> — <why>` 格式上传（`scripts/upload_messages --event triage --issue <issue-url> "Ruling: ... — ..."`）。如果 Denied：可修复的缺口带具体修改清单，按委派指南的 Resume 派发新 child 修改，改完再次裁决；需要人类才能补齐的材料级缺口，按「材料级缺口移交」向人类提问，拿到回答后转发并 resume。不要为了“不阻塞”而放行。

#### 通用判据（表格第 3 行）

每次代答前问自己下列问题：全部回答为“是”时，按 `Ruling: <what you decided> — <why>` 格式声明并上传（`scripts/upload_messages` 调用方式与「批准判据」相同）。任何一项为“否”：不要猜，按「材料级缺口移交」向人类提问，拿到回答后转发并 resume。

- 裁决的信息源是否足够？
- 一位领域内资深专业人士会不会做出同样的裁决？

#### 材料级缺口移交

当 readiness gate 不过、收到 `kind: material`、批准判据判定存在材料级缺口（Denied 且需人类补齐），或通用判据为“否”时：

1. 暂停 pipeline：readiness 阶段尚未启动就不启动；阶段进行中时，当前 child 保持停止，不 resume。
2. supervisor 不自行猜测，向人类提出聚焦问题（一次一个；可附已知选项和推荐，但不要把可代答的决策推给人类）。问题基于 Issue、缺口清单、已产出的 spec / plan 和最新 handoff（后三项如有）。
3. 拿到人类回答后，按 `Ruling: <what you decided> — <why>` 格式上传到 Issue（`scripts/upload_messages --event triage --issue <issue-url> "..."`），作为后续裁决和压缩恢复的依据。
4. 按触发点转发回答并继续：
   - **readiness gate：** 用人类回答补齐 Issue，重新评估是否启动 pipeline。
   - **brainstorming / writing-plans 阶段：** 按委派指南的 Resume 派发新 child，`gate_answered` 为该 gate 的 handoff，`answer` 为人类回答；旧 child 保持停止。
   - **SDD 主体交互：** SDD 在 supervisor 上下文中运行，直接把人类回答作为输入继续 SDD。
   - **finishing（base branch 无法确定）：** 拿到 base branch 后回到 finishing 继续 push + 创建 PR。
5. 如果人类回答后仍有材料级缺口，重复 2–4。如果人类明确要求，或回答不足以补齐且需要设计探索，再由 supervisor 在自己上下文中按名执行 `superpowers:brainstorming`（不委派）。

## 压缩后恢复

压缩后恢复时，以本地文件为准；Issue/PR 评论只作同步/审计。必要时读：

- **最新 handoff**：`<repo>/.leap-aide/auto-fix-git-issue/sessions/<supervisor-session-id>/recv-gates/<N>/handoff.md`。同一 session 下 `N` 最大的是最新交互；session id 丢了就找 `sessions/` 下最新目录，并按 `## Issue` 确认是当前 Issue。handoff 里有 `stage` / `kind`、`## Decisions` / `## Constraints` 和 `artifacts.spec` / `artifacts.plan`。
- **原始 spec / plan**：路径在 handoff 的 `artifacts` 里；没有 handoff 时通常在 `docs/superpowers/specs/` 和 `docs/superpowers/plans/`。以原文件为准，handoff 的 `## Current Spec` / `## Current Plan` 只是摘要。
- **SDD 进度**：`progress.md` 通常在 `<repo>/.superpowers/sdd/<plan 文件名>/`；PR 已创建时以 `git log` / PR 为准。

## 硬性规则

1. **Issue/PR 评论不要绕过上传入口**：用 `gh ... comment` 直接发总结/Ruling 会丢 `stage` 标记；统一走 `scripts/upload_messages`。
2. **Issue/PR 评论只放摘要或 Ruling**：不要粘贴 spec/plan 全文、子代理 report、原始对话/执行日志（含 `live_transcript`）、diff 或测试日志。
3. **SDD 账本只读（auto-fix 层）**：`progress.md` 由 SDD 维护，本管道只读，不写；以 SDD controller 身份运行时，按 SDD 自身的规则维护账本。

