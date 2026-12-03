---
title: 测试
---

<div align="center">

[English](testing.md) | **中文**

</div>

# 测试

所有门禁都离线运行，只需要 Bash 与 Python 3 标准库。ShellCheck 是可选项；没有它时 shell linter 降级为 `bash -n`。

## 运行全部

```bash
tests/run-all.sh
```

运行器打印每个套件，失败后继续，任一失败则退出非零。

## 套件

### `tests/skill-layout/test-no-dev-files-in-skills.sh`

- `skills/` 内不得有 `CREATION-LOG.md` 或 `test-*.md`；代理可能把开发材料误当成实时指令。
- 双语配对由 `tests/i18n/` 单独负责。

### `tests/i18n/test-check-translation-pairing.sh`

- 针对仓库运行 `scripts/check_translation_pairing.py`：`--check-all`、`--check-tree docs`、`--check-tree skills`、`--check-tree . --depth 1`。
- `.github/` 被排除：其流程模板保持英文单语，因为 GitHub 没有多语言模板机制。
- 负向 fixture 证明单边漂移、缺少双胞胎或记录、缺少 frontmatter 或切换链接、fenced code block 漂移都会失败。
- 每个 `*.i18n.yaml` 记录按标题 slug 路径保存两侧的 sha256-16 摘要。fenced code block 不参与正文哈希，但必须逐字节一致。

两侧对齐后重新记录：

```bash
python3 scripts/check_translation_pairing.py --write name.md
```

### `tests/skill-size/test-skill-size.sh`

- `skills/*/SKILL.md` 与 `skills/*/SKILL.zh-CN.md` 各自必须低于 20,000 字节。上下文压缩可能在该边界截断被调用的技能，所以只在某些情况下需要的内容应放进 `references/`。

### `tests/shell-lint/test-lint-shell.sh`

- 使用临时 fixture 和 `PATH` 上的假 `shellcheck`。
- 验证 `.sh` 与带 shebang 的无扩展名脚本会被扫描、Markdown 与 Python 文件被忽略、显式文件模式有效、`bash -n` 失败会导致失败、缺少 `shellcheck` 只产生警告。

### `tests/version-bump/test-bump-version.sh`

- 在 fixture 仓库上覆盖 bump、check、audit。
- 覆盖格式保留、非字符串 YAML 拒绝且不产生半更新、非法新版本、IP 地址等 audit 边界。

### `tests/hermes/`

Python 标准库 `unittest` 套件。它按路径加载 `.hermes-plugin/__init__.py`，用忠实的 fake context 跑真实 `register(ctx)`；fake 的 `register_skill` 会拒绝非 `Path` 值。

```bash
python3 -m unittest discover -s tests/hermes -t tests/hermes -p 'test_*.py' -v
```

证明：

- 每个 `skills/*/SKILL.md` 都以 `Path` 注册，且 description 非空并来自 frontmatter。
- 只注册 `pre_llm_call`，与 `provides_hooks` 一致。
- 首轮提示包含插件名、技能名、描述与 `skill_view` 用法，但不含技能正文。
- 后续轮只有在 compact 补注入或 dispatch 停手提醒适用时才返回内容；`platform="subagent"` 始终返回 `None`。
- 摘要内部引用 bootstrap marker 不算有效提示；补注入按压缩摘要 fingerprint 只发生一次。
- 加载过 `auto-fix-git-issue` 的会话收到 `delegate_task` dispatch 结果后，hook 会注入停手提醒；该提醒在技能加载被 compact 掉后仍有效，不记录为 compact 补注入，也不会泄漏到其他会话。
- 两种安装布局都能解析；技能树缺失或为空时响亮失败。
- 提示与停手提醒都低于 Hermes 的上下文溢出上限。

### `tests/auto-fix-git-issue/test-upload-messages.sh`

- 通过 `PATH` 遮蔽使用假 `gh`；不访问网络。
- 覆盖事件/目标矩阵、YAML frontmatter 标记（`stage`、`author`）、可见标题、字面量/文件/stdin 摘要、空输入、`gh` 失败，以及调用 CLI 前的密钥阻断。

### `scripts/lint-shell.sh`

仓库级 shell lint。安装 ShellCheck 时以 `--severity=warning --external-sources --source-path=SCRIPTDIR` 运行，然后对每个 shell 文件执行 `bash -n`。没有 ShellCheck 时给出警告，仍执行语法检查。

## 约定

- 测试不访问网络。
- 不依赖 pytest、jq、yq、node 或其他运行时依赖。
- 新增套件必须加入 `tests/run-all.sh`。
- 编辑双语对的任一侧后，用 `scripts/check_translation_pairing.py --write <anchor.md>` 重新记录。
- fixture 放在 `mktemp` 目录，由 cleanup trap 清理。
- 测试必须在没有 git 仓库时也能通过。

## 真实 Hermes 验证（可选）

有可用 Hermes 启动器时：

```bash
hermes plugins doctor . --ci
HERMES_PLUGINS_DEBUG=1 hermes plugins list
```

`doctor` 会执行真实的发现、清单解析、导入、`register(ctx)`、hook 注册与技能注册检查。它不是必需门禁，因为开发环境可能没有启动器；`tests/hermes/` 套件离线覆盖同一契约。
