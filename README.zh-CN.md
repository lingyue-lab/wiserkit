---
title: wiserkit
---

<div align="center">

[English](README.md) | **中文**

</div>

# wiserkit

接入 Hermes Agent 与 Google Antigravity 的技能框架。它**按限定名使用 [superpowers]，不修改它**；从不复制 superpowers 文件、按路径读取或编辑它。

第一个内置技能是 `auto-fix-git-issue`。

## 技能

| 技能 | 调用方式 | 作用 |
|---|---|---|
| `auto-fix-git-issue` | `skill_view("wiserkit:auto-fix-git-issue")` | Issue（GitHub/Gitea URL、Issue 文本或其他 Issue 系统）→ 完备性门 → 头脑风暴 spec → plan → 经未修改的 `superpowers:subagent-driven-development` 交付（收尾调用 `superpowers:finishing-a-development-branch` 创建 PR）。三份检查点总结同步回 Issue/PR 评论：已批准的 spec、plan、整体交付；checkpoint 3 的 Delivery Summary 包含 SDD final whole-branch review 的 verdict、带处置的 findings 和 scoped re-review 结论，可选的折叠 details 附录放原始报告；代答与人类答复的 Ruling 同步回 Issue。 |

在 Hermes 0.22 之前，插件技能不会出现在系统提示的可用技能索引中，因此插件在首轮注入一段简短提示，列出内置技能名与描述，并在 compact 后提示被摘要掉时补注入一次。Hermes 0.22.0 及以后会将插件技能原生列进索引（描述默认裁剪到 60 字符）；提示仍作为完整描述的补充保留。只有调用时才加载技能正文。

## 依赖

- 支持原生插件的 Hermes Agent（`plugin.yaml` + `register(ctx)`）。
- 已安装 **superpowers**。技能只按限定名调用：

  ```bash
  hermes plugins install obra/superpowers --enable
  ```

- `gh` CLI 在 `PATH` 上且已认证（`gh auth status`），用于检查点/Ruling 同步。不可用时跳过上传，并在交付说明中标注“未同步”。
- Issue 信息足以支撑高质量 Spec+Plan（目标、意图、验收、约束、范围），或缺口可以由人类补齐；不完备时技能先向人类提问，补齐后继续。

技能自身的门禁、委派协议与恢复行为见 [`skills/auto-fix-git-issue/SKILL.zh-CN.md`](skills/auto-fix-git-issue/SKILL.zh-CN.md) 与 [`references/subagent-dispatch.zh-CN.md`](skills/auto-fix-git-issue/references/subagent-dispatch.zh-CN.md)。

## 安装

```bash
# 1. superpowers first
hermes plugins install obra/superpowers --enable

# 2. this framework
hermes plugins install <owner>/wiserkit --enable
```

GitHub 仓库必须命名为 `wiserkit`。Hermes 安装时记录仓库名，而 `.hermes-plugin/plugin.yaml` 声明 `name: wiserkit`；两者不一致时插件会被安装但不会启用。不要按仓库子目录安装：那样只会复制 `.hermes-plugin/`，而同级的 `skills/` 树必须和它放在一起。

安装时 Hermes 可能打印 “no plugin.yaml / __init__.py” 警告。这是预期的：原生清单位于 `.hermes-plugin/`。安装后请重启活动的 Hermes 会话。

## 本地开发

任选一种：

- 把本仓库软链或复制到 `~/.hermes/plugins/wiserkit`，然后运行 `hermes plugins enable wiserkit`。
- 直接安装：`hermes plugins install file:///path/to/wiserkit --enable`（Hermes 会对 `file://` 来源给出警告）。
- 项目级插件：放到 `./.hermes/plugins/wiserkit`，并设置 `HERMES_ENABLE_PROJECT_PLUGINS=1`（受信任门控）。

常用诊断：

```bash
HERMES_PLUGINS_DEBUG=1 hermes plugins list
hermes plugins doctor . --ci
```

`hermes plugins doctor` 会执行真实的发现、导入、`register(ctx)`、hook 与技能注册检查。它是可选项；离线测试套件在没有可用 Hermes 启动器时覆盖同一契约。

## 目录结构

```text
wiserkit/
├── .antigravity-plugin/     # Antigravity native plugin manifest
├── .hermes-plugin/          # Hermes manifest + register(ctx)
├── .github/                 # PR / issue templates
├── docs/                    # testing, Hermes, and Antigravity plugin guides
├── scripts/                 # shell lint + version bump
├── skills/
│   └── auto-fix-git-issue/  # SKILL.md, prompts, references, upload_messages
└── tests/                   # offline gates
```

`skills/` 是唯一内容源，`.hermes-plugin/` 与 `.antigravity-plugin/` 是轻量宿主适配层。

## 开发门禁

```bash
tests/run-all.sh
```

统一入口覆盖：

| 门禁 | 命令 |
|---|---|
| 技能布局（无开发文件） | `tests/skill-layout/test-no-dev-files-in-skills.sh` |
| 双语配对记录 | `tests/i18n/test-check-translation-pairing.sh` |
| 技能大小（低于 20,000 字节） | `tests/skill-size/test-skill-size.sh` |
| shell lint 脚本自身 | `tests/shell-lint/test-lint-shell.sh` |
| 版本升级工具 | `tests/version-bump/test-bump-version.sh` |
| Hermes 注册 + bootstrap | `python3 -m unittest discover -s tests/hermes -t tests/hermes -p 'test_*.py' -v` |
| Antigravity 清单 + 目录不变量 | `python3 -m unittest discover -s tests/antigravity -t tests/antigravity -p 'test_*.py' -v` |
| `upload_messages` + 假 `gh`/`gt` | `tests/auto-fix-git-issue/test-upload-messages.sh` |
| 仓库 shell lint | `scripts/lint-shell.sh` |

不访问网络，也不依赖第三方工具。见 [docs/testing.zh-CN.md](docs/testing.zh-CN.md)。

## 版本管理

`.hermes-plugin/plugin.yaml` 与 `.antigravity-plugin/plugin.json` 通过 `.version-bump.json` 保持同步。

```bash
scripts/bump-version.sh <X.Y.Z>   # bump + audit
scripts/bump-version.sh --check   # detect drift
scripts/bump-version.sh --audit   # find undeclared version strings
```

## 双语配对

每个文档对由三个文件组成：`name.md`、`name.zh-CN.md`、`name.i18n.yaml`。记录文件保存每个标题下正文（排除 fenced code）的 sha256-16 摘要，用于发现单边修改。两侧都必须在字节 0 处以 YAML frontmatter 开头，并在前 20 行内带语言切换链接。fenced code block 必须逐字节一致；它们承载不可翻译的事实。

两侧对齐后重新记录哈希：

```bash
python3 scripts/check_translation_pairing.py --write name.md
```

门禁：

```bash
python3 scripts/check_translation_pairing.py --check-all
python3 scripts/check_translation_pairing.py --check-tree docs
python3 scripts/check_translation_pairing.py --check-tree skills
python3 scripts/check_translation_pairing.py --check-tree . --depth 1
```

`.github/` 下的流程模板保持英文单语：GitHub 没有多语言模板机制，中文 `PULL_REQUEST_TEMPLATE.zh-CN.md` 不会被使用。Issue 与 PR 仍可用中文提交。`docs/superpowers/` 下由 superpowers 工作流生成的 Markdown 是豁免的工作材料。

## 运行态

`auto-fix-git-issue` 把运行态写入 `<repo>/.leap-aide/auto-fix-git-issue/`。该目录名早于 `wiserkit` 改名，有意保持不变，以保证技能行为、会话恢复与测试完全一致。

## Harness 支持

当前适配层面向 **Hermes Agent**（`.hermes-plugin/`）与 **Google Antigravity**（`.antigravity-plugin/`）。新增其他 harness 应是一次独立改动，自带清单目录、bootstrap（如需要）与集成测试；`skills/` 内容按可跨适配层复用的方式编写。

本仓库目前没有 `.claude-plugin/`、`.codex-plugin/`、`.cursor-plugin/`、`commands/`、`agents/`、`hooks/` 目录、`hooks.json` 或 `package.json`。Hermes 适配层契约见 [docs/hermes-plugin.zh-CN.md](docs/hermes-plugin.zh-CN.md)，Antigravity 适配层契约见 [docs/antigravity-plugin.zh-CN.md](docs/antigravity-plugin.zh-CN.md)。

## 兼容目标

superpowers **7.0.2**；Hermes 原生插件契约（**0.20.5 至 0.23.3**）。因为技能按名调用，不假设 superpowers 的文件布局。

[superpowers]: https://github.com/obra/superpowers
