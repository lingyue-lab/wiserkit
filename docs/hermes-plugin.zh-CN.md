---
title: Hermes 插件打包
---

<div align="center">

[English](hermes-plugin.md) | **中文**

</div>

# Hermes 插件打包

wiserkit 当前提供**原生 Hermes 插件**。当前清单是 `.hermes-plugin/plugin.yaml`；当前入口是 `.hermes-plugin/__init__.py` 中的 `register(ctx)`。本文档描述 Hermes 适配层。目前没有接入其他 harness；如新增适配层，会自带清单目录与集成测试。

## 为什么是 `.hermes-plugin/`

Hermes 扫描 `<plugins-root>/<plugin>/plugin.yaml`，并允许一层分类目录（`<plugins-root>/<category>/<plugin>/plugin.yaml`）。`hermes plugins install <owner>/wiserkit` 后的安装树是：

```text
~/.hermes/plugins/wiserkit/
├── .hermes-plugin/
│   ├── plugin.yaml
│   └── __init__.py
└── skills/
    └── auto-fix-git-issue/
        └── SKILL.md
```

发现逻辑会向下递归一层进入 `.hermes-plugin` 并加载清单与模块。运行时 key 是 `wiserkit/.hermes-plugin`；技能命名空间来自清单的 `name` 字段（`wiserkit`），因此技能以 `wiserkit:auto-fix-git-issue` 加载。

Hermes 不读取 `.claude-plugin/` 等其他 harness 清单目录，也不会翻译它们。因此本仓库目前没有 `.claude-plugin/`、`.codex-plugin/`、`.cursor-plugin/` 或 `marketplace.json`；新增 harness 适配层会自带清单目录。

## 安装名不变量

安装时 Hermes 记录**仓库名**，发现阶段读取**清单名**。两者都必须是 `wiserkit`，否则插件会被安装但永不启用。因此：

- GitHub 仓库必须命名为 `wiserkit`。
- 不要按仓库子目录安装（`owner/repo/subdir`）；那样只会复制 `.hermes-plugin/`，同级 `skills/` 查找会失败。
- 不要添加根级 `plugin.yaml` 或根级 `plugin.json`。根级 `plugin.yaml` 会被当作缺少 `__init__.py` 的原生插件；根级 `plugin.json` 会让 Hermes 切换到 portable Agent Plugins v1 加载器。

安装时 Hermes 可能打印 “no plugin.yaml / __init__.py” 警告。该布局下这是预期行为。

## 清单

```yaml
name: wiserkit
version: "<version>"
description: WiserKit skills and workflow bootstrap for Hermes Agent
author: LeapAide
manifest_version: 1
license: MIT
provides_hooks:
  - pre_llm_call
tags:
  - hermes
  - skills
  - workflow
```

`provides_hooks` 必须与 `register(ctx)` 注册的 hook 完全一致。`version` 是带引号的 YAML 字符串，其实际值由 `.version-bump.json` 消费。

## 注册

```python
for name, skill_md, description in skills:
    ctx.register_skill(name, Path(skill_md), description=description)
```

- **Hermes 0.20.5 要求 `pathlib.Path`。** 传 `str` 会在 Hermes 内部抛异常并静默禁用整个插件。Hermes 0.22.0+ 会归一化 `Path(path)`，但仍传 `Path`，让同一份代码保持 0.20.5 契约。
- description 来自每个 `SKILL.md` 的 frontmatter。`register_skill` 默认传 `""`，会让技能在 Hermes 目录中显示为空。
- `_skills_dir()` 支持两种布局：`.hermes-plugin/` 与同级 `../skills`（git-clone 安装），以及模块旁的 `skills/`（扁平安装）。两者都无法解析时抛 `RuntimeError`；静默跳过会让损坏的安装看起来正常。
- 模块只用 Python 标准库，不使用相对 import；Hermes 从 `wiserkit/.hermes-plugin` key 推导模块标识。

## 技能发现与压缩恢复

Hermes 0.20.5 到 0.21.x 不会把插件技能列进系统提示的 `<available_skills>` 索引。Hermes 0.22.0 及以后会：插件技能出现在 `plugin` 分类下，使用限定名 `plugin:skill`，描述按 `skills.index_desc_limit` 裁剪（默认 60 字符）。因此插件使用一条与版本无关的路径：下面的首轮提示，加上 compact 后提示被摘要掉时的补注入。

插件注册一个 `pre_llm_call` hook：

```text
<EXTREMELY_IMPORTANT>
wiserkit:skill bootstrap for hermes

The wiserkit plugin is installed in this Hermes session.
Bundled skills:
- wiserkit:auto-fix-git-issue — <frontmatter description>

Load one with skill_view("wiserkit:<skill-name>"), for example
skill_view("wiserkit:auto-fix-git-issue").
Read a supporting file with
skill_view("wiserkit:<skill-name>", file_path="references/...").
The wiserkit skills directory is: <absolute path>
</EXTREMELY_IMPORTANT>
```

- 提示只包含技能名与描述，绝不嵌入技能正文。加载技能仍是显式选择。
- 同一个 hook 还会在最新消息是 `delegate_task` 的 dispatch 结果、且该会话加载过 `wiserkit:auto-fix-git-issue` 时，注入一条独立的停手提醒。提醒携带该技能的长时间阻塞规则（重复轮询与任何包含 `sleep N` 的单次动作，例如 `cd ... && sleep N ...`，只能交给 `delegate_task` child 执行，以保证 child 结果及时投递），不嵌入技能正文。它不是 bootstrap 提示，不记录 compact 补注入状态，保留 `platform != "subagent"` 守卫，并保持在 4,000 字符以内。
- 首轮只在 `is_first_turn` 为真且 `platform != "subagent"` 时返回 `{"context": ...}`。被委派的子代理以 `platform="subagent"` 运行，不能收到控制端提示。
- 后续轮次只有在非摘要消息中找不到 bootstrap marker，且该会话/压缩尚未补注入过时才返回上下文；resume 或中途加载插件时状态为空，会补注入一次。补注入优先读取 `api_content`（实际发送给 API 的字节），忽略摘要内部的 marker 文本，并按会话记录摘要 fingerprint，因此即使宿主不回放 `api_content`，每次压缩也最多补注入一次；记录上限为 128 个会话。
- Hermes 0.22.0 及以后，原生索引已经承担发现职责，提示对发现是冗余的，但仍承载索引 60 字符裁剪之外的完整描述。插件不注册 system prompt section，也不按 Hermes 版本分支。
- hook 接受 `**kwargs`，Hermes 新增载荷字段时不会破坏插件。
- Hermes 在注入上下文超过 10,000 字符时溢出到文件。提示达到该上限时插件会抛错；测试强制更紧的 4,000 字符上限。

## 版本兼容

| Hermes | 插件技能进入 `<available_skills>` | 技能索引增量 | 发现路径 |
|---|---|---|---|
| 0.20.5–0.21.x | 否 | 无 | 首轮提示 + compact 补注入 |
| 0.22.0–0.23.3 | 是（`plugin:skill`，描述裁剪） | 有 | 原生索引；提示作为完整描述补充 |

插件只使用 API 交集：`register_skill(name, Path(...), description=...)` 与 `register_hook("pre_llm_call", callback)`。`provides_hooks` 保持 `[pre_llm_call]`；绝不按条件注册 hook。不要解析 `hermes_cli.__version__`（当前构建惰性解析，源码 checkout 可能报 `0.0.0`），也不要依赖 prompt builder 的私有符号。Hermes 0.23.3 的开发者指南仍写着插件技能不被索引；代码与 `register_skill` docstring 才是权威。

## 本地开发

任选一种：

- 把仓库软链或复制到 `~/.hermes/plugins/wiserkit`，然后运行 `hermes plugins enable wiserkit`。
- `hermes plugins install file:///path/to/wiserkit --enable`（Hermes 会对 `file://` 来源给出警告）。
- 放到 `./.hermes/plugins/wiserkit`，并设置 `HERMES_ENABLE_PROJECT_PLUGINS=1`（受信任门控）。

诊断：

```bash
HERMES_PLUGINS_DEBUG=1 hermes plugins list
hermes plugins doctor . --ci
```

`doctor` 使用临时 `HERMES_HOME` 执行真实的发现、清单解析、导入、`register(ctx)`、hook 注册与技能注册。有可用启动器时它是最好的端到端检查；没有时，离线 `tests/hermes/` 套件覆盖同一契约。

## 版本管理

`.hermes-plugin/plugin.yaml` 是唯一版本源。`package.json` 当前有意缺失；适配层如需使用可以再添加。

```bash
scripts/bump-version.sh <X.Y.Z>
scripts/bump-version.sh --check
scripts/bump-version.sh --audit
```

升级工具在写入前检查所有声明的清单，保留 YAML 引号与行内注释，并原子写入。

## 运行态

`auto-fix-git-issue` 把 handoff 与检查点写入 `<repo>/.leap-aide/auto-fix-git-issue/`。该目录名早于 `wiserkit` 改名，有意保持不变：它是技能、references、prompts 与测试中的行为字面量。不要在插件打包工作中重命名它。
