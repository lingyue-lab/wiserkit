---
title: wiserkit 发布说明
---

<div align="center">

[English](RELEASE-NOTES.md) | **中文**

</div>

# 发布说明

## 未发布

- 新增 Hermes 0.22.0–0.23.3 兼容：这些版本会把插件技能原生列进系统提示的可用技能索引，描述按 `skills.index_desc_limit` 裁剪。
- 新增 compact 后补注入：非摘要消息中找不到 bootstrap marker 时（通常发生在 compact 摘要之后），`pre_llm_call` 按会话/压缩摘要 fingerprint 补注入一次提示。Hermes 0.20.5–0.21.x 上的技能发现不再因 compact 丢失；`platform != "subagent"` 守卫不变。
- `auto-fix-git-issue` 的 checkpoint 3 Delivery Summary 现在包含 SDD final whole-branch review 的 verdict、带 file:line 和处置的 findings，以及 scoped re-review 结论；可选的折叠 details 附录放原始报告。没有单独的审查评论或 checkpoint 4：final review 在 PR 创建之前运行。
- `auto-fix-git-issue` 现在强制使用独立 worktree：readiness 门之后、brainstorming 之前，supervisor 必须通过 `superpowers:using-git-worktrees` 创建并进入 worktree（已预授权，不再询问人类）；spec、plan 和 SDD 都在其中运行，主 checkout 不再被修改。创建失败时 pipeline 停下等待人类决定，不再退化为原地工作。
- `auto-fix-git-issue` 现在会保留交付 worktree 及其 SDD plan workspace 目录（`.superpowers/sdd/<plan>/`）供本地审计：不删除 worktree，也不执行 SDD final review 的 `rm -rf <workspace>` 清理，只有人类可以移除。
- `auto-fix-git-issue` 现在给同步的 Issue/PR 评论加上 YAML frontmatter（`stage: <checkpoint>`、`author: LeapAide`），不再使用隐藏的 HTML 注释。
- `auto-fix-git-issue` 不再把宿主的嵌套委派能力（`delegation.max_spawn_depth`、`delegation.orchestrator_enabled`）当作 dispatch 前置条件：委派指南删掉了该检查、对应 checklist 项和重复的 fallback 说明，supervisor 不会再为宿主配置停下来提问。builder-check 的 review 回退到 `superpowers:brainstorming` 自身的行为。
- `auto-fix-git-issue` checkpoint 2 的 plan 总结新增可选的 `Root cause` 小节，仅用于 bug report 类 Issue：用通俗语言说明 bug 触发条件、触发流程和修复思路；非 bug report 类 Issue 省略该小节。
- `auto-fix-git-issue` 的三份检查点总结现在面向不了解目标仓库的读者，而不是本流程的读者：每份总结都自成一体。
- `auto-fix-git-issue` 的 worktree 指南现在记录了 cwd 陷阱：supervisor 终端的 cwd 会在多次调用之间保持，SDD 脚本按它解析输出目录，cwd 过期就会把 brief / review package 静默写到 worktree 之外。每条命令显式传 `workdir=`，并检查打印出的输出路径。
- `auto-fix-git-issue` 的 subagent dispatch goal 现在明确写出回复契约：child 的最终消息就是 `## Kind` / `## Gate` / `## Supplement` / `## Handoff Path` 四个小节，小节之外不写任何内容，以回复正文而不是文件的形式写出；`## Supplement` 只放 handoff 里没有的、对本次裁决有影响的关键事实。消息模板同样带上了这份契约。
- `auto-fix-git-issue` 现在禁止 supervisor 执行长时间阻塞任务，以保证 child 结果及时投递：重复动作（重复轮询、重复 `cat`）和任何包含 `sleep N` 的单次动作（例如 `cd ... && sleep N ...`）只能交给 `delegate_task` child 执行，child 重复动作时必须在动作之间插入 `sleep N`。委派指南中的 dispatch 后停手章节被移除；Hermes 插件仍会在 dispatch 结果处注入该规则，避免它在长上下文中失效。
- `auto-fix-git-issue` 的检查点总结现在与 Issue 使用同一种语言：三份总结提示词明确读者是 Issue 提出者，中文 Issue 不会再产出英文总结。
- `auto-fix-git-issue` 现在除了 GitHub 也支持同步到 Gitea：`scripts/upload_messages` 新增 `--type github|gitea`，分别通过 `gh`（默认）或 `gt` 发布；检查点提示词和消息同步指南说明了何时传 `--type gitea`，密钥阻断也能识别 `gitea_pat_` 令牌。
- 新增 `using-container` 技能：当多 session 的项目操作（测试、构建、软件包变更）可能冲突时，在 podman 容器中执行它们；podman 缺失时从静态发布包装进 `$HOME/.local`，镜像存储经用户级 `storage.conf` 保持在 `$HOME` 下。ADR 0001 记录为何拒绝 docker、发行版软件包和停下问人类。
- 新增 `using-attached-locals` 技能：提示词点名一个或多个 `attached_local_*` 远程环境（`attached_local_*` 即 `connection-id`，以 `attached_local_` 开始、以 `_babecafe` 结尾，其他格式为非法 id）时，按 `connection-id` 精确匹配出包含它的非空 MCP 方法组，执行契合任务的方法。
- `using-attached-locals` 技能现把 `attached_local_*` 名称视为 `connection-id` 而非环境的名字：多个 `connection-id` 可到达同一环境，重连会得到新的 `connection-id`。
- `using-attached-locals` 技能现处理连接中断：`connection-id` 对应的 MCP 方法失效即连接中断，用别的方式继续任务；如无法继续，向人类报告。
- 新增根目录 `GLOSSARY.md` 双语词条表，收录领域五词：`attached-local target`、`attached-locals`、`remote environment`、`connection-id`、`MCP method`。
- 新增 `using-browser-desktop` 技能：所有浏览器任务（访问网址、打开页面、点击、填写表单、登录、读取渲染页面）都通过共享浏览器桌面的进程内接收员驱动唯一那份 Chrome（优先 `browser_exec` 工具），让用户在 browser-desktop 面板实时观看；绝不自己启动 Chrome 或改写自己的 Selenium/Playwright 自动化。
- 新增原生 Antigravity 插件打包（`.antigravity-plugin/plugin.json`，不在根目录放置 `plugin.json`/`plugin.yaml`，v1 不含 `hooks.json`）及离线契约测试（`tests/antigravity/test_plugin.py`）；扩展 `scripts/bump-version.py` 支持 JSON 顶层字符串 `"version"` 字段；将 `auto-fix-git-issue` 技能文档中性化，并新增双语 Hermes/Antigravity 适配器指南（`skills/auto-fix-git-issue/references/harness-adapters.zh-CN.md`）。
- 加固 `auto-fix-git-issue` 的 worktree 契约以对齐上游 `superpowers:using-git-worktrees` 并消除与宿主 `workspace` 的歧义：`isolated-worktree` 现覆盖复用非本 Issue linked worktree 的行为、禁用原生 worktree 工具并固定使用 `git worktree add` 在 `.worktrees/` 下创建（避免在主 checkout 修改并提交 `.gitignore`）、对 `GIT_DIR`/`GIT_COMMON` 做路径规范化并增加 submodule 检查（`--show-superproject-working-tree`）；dispatch context 字段由 `workspace` 重命名为 `worktree`（同步更新 `subagent-dispatch` 与 `isolated-worktree`），避免与宿主会话 workspace 及 SDD workspace 同名混淆；`harness-adapters` 新增 `Subagent workspace 模式` 行，要求 Hermes 在 `config.yaml` 中保持 `delegation.worktree_isolation: false`、Antigravity 固定使用 `Workspace: "inherit"`。
- 新增 `auto-fix-git-issue-grill` 技能：基于 `mattpocock/skills`（`grilling`、`domain-modeling`、`to-spec`、`to-tickets`、`implement-spec`、`tdd`、`code-review`、`pr`）的无人值守 Issue 到 PR 交付流水线，采用本地文件模式（`<worktree>/.scratch/<slug>/`），内联 `git worktree add` 隔离、PR 交付和可选 `scripts/upload_messages` 同步。

## v0.1.0 (2026-11-20)

wiserkit 首个版本。

- 新增 `auto-fix-git-issue` 技能：Issue → 完备性门 → spec → plan → superpowers SDD 交付 → PR；三份检查点总结同步到 Issue/PR 评论。
- 新增原生 Hermes 打包：`.hermes-plugin/plugin.yaml` + `__init__.py`，注册内置技能并在首轮注入一段简短的技能提示。
- 新增双语文档（英文 + `.zh-CN.md` 双胞胎），并配 `*.i18n.yaml` 哈希记录与配对检查器。
- 新增项目脚手架：MIT 许可、代理/贡献指南、文档、GitHub 模板与版本升级工具。
- 新增离线测试门禁：技能布局与大小、假 `gh` 下的 `upload_messages`、Hermes 注册/bootstrap、shell lint、版本升级；统一由 `tests/run-all.sh` 运行。
