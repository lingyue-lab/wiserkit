---
title: wiserkit 贡献指南
---

<div align="center">

[English](AGENTS.md) | **中文**

</div>

# wiserkit — 贡献指南

## 如果你是 AI 代理

动手前先读本文件和 `.github/PULL_REQUEST_TEMPLATE.md`。本仓库是影响行为的技能框架，不是普通代码库。

提交 PR 前必须：

1. 搜索开放和已关闭的 issue/PR，确认没有重复。若已存在，停下来告诉人类伙伴。
2. 确认问题由人类伙伴实际遇到。不要提交推测性或理论性修复，也不要遍历 issue 列表找活干。
3. 披露模型、harness、harness 版本、已安装插件，以及人类伙伴让你做什么。
4. 把完整 diff 给人类伙伴看，并取得明确同意后再提交。
5. 一个 PR 只解决一个问题。无关改动请拆分。

PR 模板要求一份由人类撰写、少于 200 词的摘要。跳过模板章节、隐瞒生成环境或捆绑无关改动的 PR 会被直接关闭。

## 项目形态

- **Harness 支持：当前为 Hermes。** 当前运行时打包是 `.hermes-plugin/plugin.yaml` + `.hermes-plugin/__init__.py`（含 `register(ctx)`）。不要在无关 PR 里顺手新增其他 harness 清单；新增 harness 应是独立改动，自带清单目录、bootstrap 与端到端测试。`skills/` 内容按可跨适配层复用的方式编写，harness 专用代码留在适配层。
- `skills/` 是唯一内容源。一个技能是 `skills/<name>/SKILL.md`，可带 `references/`、`scripts/`、prompts、templates。
- 插件名是 `wiserkit`；技能通过 Hermes 的 `skill_view` 以 `wiserkit:<name>` 调用。
- superpowers 只按限定名（`superpowers:<name>`）使用。绝不按路径读取、复制、打补丁或 vendor 它的文件。

## 运行时不变式

- 调用 `ctx.register_skill(name, Path(skill_md), description=...)`。Hermes 0.20.5 要求 `pathlib.Path`；传 `str` 会在 Hermes 内部抛异常并静默禁用整个插件。Hermes 0.22.0+ 会归一化 `Path(path)`，但仍统一传 `Path`，让同一份代码保持 0.20.5 契约；测试模拟严格行为。
- 只注册 `plugin.yaml` 声明的 hook。当前是 `pre_llm_call`，`provides_hooks` 必须与代码一致。
- 提示在首轮注入；compact 后若非摘要消息中找不到 bootstrap marker，则补注入一次。首轮路径仍由 `is_first_turn` 守卫；两条路径都必须保留 `platform != "subagent"`。不要移除子代理守卫，否则被委派的子代理也会收到控制端提示。补注入按会话/压缩摘要 fingerprint 限制为一次。
- 提示只包含技能名、描述和调用语法，绝不嵌入技能正文。保持在 4,000 字符以内；Hermes 在 10,000 字符处会把注入上下文溢出到文件。
- 同一个 `pre_llm_call` hook 会在最新消息是 `delegate_task` 的 dispatch 结果、且会话加载过 `wiserkit:auto-fix-git-issue` 时，注入一条简短的停手提醒。提醒携带停手规则，不嵌入技能正文；它不是 bootstrap，不得记录为 compact 补注入。它保留子代理守卫，并保持在 4,000 字符以内。该提醒存在的原因是宿主的 `delegate_task` 结果会宣传 `live_transcripts_hint`（"Read or `tail -f` ... at any time"），与技能规则竞争。
- 两种布局（clone 布局的 `../skills` 与扁平布局的 `skills`）都无法解析时，`_skills_dir()` 必须响亮失败。
- GitHub 仓库必须命名为 `wiserkit`。Hermes 安装时记录仓库名，发现阶段读取清单名；两者不一致会导致插件未启用。不要用子目录安装。

## 技能规则

- `SKILL.md` 与 `SKILL.zh-CN.md` 各自必须低于 20,000 字节（按字节，不按字符）。只在某些情况下需要的内容移到 `references/`。
- 技能改动就是行为改动。要跑通受影响流程，并在 PR 中给出证据。不要为了符合通用文风指南而重写或重组技能正文。
- 中英双胞胎的机器字面量必须完全一致：事件名、标志、隐藏标记、stage 名、`superpowers:` 名称、handoff 字段和路径。
- `.leap-aide/auto-fix-git-issue/...` 是技能写入的运行态，绝不提交。该 legacy 名称是有意保留的，不属于 `wiserkit` 改名范围。

## Markdown 风格

一个段落一行、一个列表项一行、一个表行一行。不要按固定列宽硬换行。代码块、表格和语言切换块保留各自的行结构；只展开正文。Markdown 是按渲染结果阅读的，硬换行会按作者的列宽断开，而不是读者的列宽，还会把一句修改拆到两个 diff hunk。

## 测试

`tests/run-all.sh` 是总门禁：

| 套件 | 证明内容 |
|---|---|
| `tests/skill-layout/test-no-dev-files-in-skills.sh` | `skills/` 内没有开发材料 |
| `tests/i18n/test-check-translation-pairing.sh` | `*.i18n.yaml` 哈希、frontmatter/切换链接/代码块不变式、单边漂移与目录完整性 |
| `tests/skill-size/test-skill-size.sh` | 每个 `SKILL.md` / `SKILL.zh-CN.md` 低于 20,000 字节 |
| `tests/shell-lint/test-lint-shell.sh` | shell linter 扫描的文件与参数正确 |
| `tests/version-bump/test-bump-version.sh` | 版本升级、漂移检测与审计行为 |
| `tests/hermes/` | 用忠实的 fake context 跑真实 `register(ctx)`：Path 注册、描述、hook、bootstrap、compact 补注入、dispatch 停手提醒、布局 |
| `tests/auto-fix-git-issue/test-upload-messages.sh` | 假 `gh`/`gt` 下的上传矩阵、标记、密钥阻断与失败处理 |
| `scripts/lint-shell.sh` | 仓库 shell 语法（ShellCheck 可选） |

约定：

- 测试不访问网络。假 `gh`、`gt` 与 `shellcheck` 通过 `PATH` 遮蔽。
- Python 测试只用标准库 `unittest`；不要引入 pytest、jq、yq、node 等运行时依赖。
- fixture 放在 `mktemp` 目录，并用 trap 清理。
- 新增套件必须加入 `tests/run-all.sh`。

`hermes plugins doctor . --ci` 是在有可用 Hermes 启动器时的可选真实验证；它不是必需门禁，因为开发环境可能没有启动器。

## 版本管理

`.hermes-plugin/plugin.yaml` 是唯一版本源，登记在 `.version-bump.json`。

```bash
scripts/bump-version.sh <X.Y.Z>   # bump + audit
scripts/bump-version.sh --check   # drift check
scripts/bump-version.sh --audit   # find undeclared version strings
```

用户可见改动要同步更新 `RELEASE-NOTES.md` 与 `RELEASE-NOTES.zh-CN.md`。

## 双语配对

每个文档对是 `name.md` + `name.zh-CN.md` + `name.i18n.yaml`。记录文件保存每个标题下正文的哈希，用于发现单边修改。两侧都必须在字节 0 处以 YAML frontmatter 开头，并在前 20 行内带语言切换链接；fenced code block 必须逐字节一致。

两侧对齐后重新记录哈希：

```bash
python3 scripts/check_translation_pairing.py --write name.md
```

不要手工修改 `*.i18n.yaml` 的哈希。门禁是 `--check-all` 加 `--check-tree docs`、`--check-tree skills`、`--check-tree . --depth 1`，由 `tests/i18n/` 覆盖。`.github/` 下的流程模板保持英文单语（GitHub 没有多语言模板机制）；Issue 与 PR 仍可用中文提交。`docs/superpowers/` 下由 superpowers 工作流生成的 Markdown 是豁免的工作材料。

## 边界

- 运行时零第三方依赖。
- 新增 harness 适配层应作为独立、经过测试的改动，自带适配层与测试。
- 未经决策不把领域专用或个人技能放进本框架；单独发布。
- 不捆绑无关改动，不提交 fork 同步 PR。
