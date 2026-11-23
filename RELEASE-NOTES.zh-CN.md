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

## v0.1.0 (2026-11-20)

wiserkit 首个版本。

- 新增 `auto-fix-git-issue` 技能：Issue → 完备性门 → spec → plan → superpowers SDD 交付 → PR；三份检查点总结同步到 Issue/PR 评论。
- 新增原生 Hermes 打包：`.hermes-plugin/plugin.yaml` + `__init__.py`，注册内置技能并在首轮注入一段简短的技能提示。
- 新增双语文档（英文 + `.zh-CN.md` 双胞胎），并配 `*.i18n.yaml` 哈希记录与配对检查器。
- 新增项目脚手架：MIT 许可、代理/贡献指南、文档、GitHub 模板与版本升级工具。
- 新增离线测试门禁：技能布局与大小、假 `gh` 下的 `upload_messages`、Hermes 注册/bootstrap、shell lint、版本升级；统一由 `tests/run-all.sh` 运行。
