---
name: using-attached-locals
description: 通过 MCP 方法操作指定的远程环境——提示词点名 attached_local_* 环境时，找到携带该环境 ID 的方法并在其中执行任务。
---

# using-attached-locals

[English](SKILL.md)

当提示词指向一个以 `attached_local_` 开头的远程环境时，在 MCP 方法中查询精确包含该环境 ID 的方法，这些方法可以直接操作远程环境。

## 何时使用

下列条件都满足时使用：

1. 提示词点名了 `attached_local_*` 环境，`attached_local_*` 对应环境 ID。
2. 需要操作（执行命令、查看、排查问题等）该环境。
3. 能够基于环境 ID 精确匹配出 MCP 中的一组方法，且该组方法名中的所有环境 ID 之间不存在包含关系（`attached_local_a`、`attached_local_ab` 两个环境 ID 有共同前缀，存在包含关系，无法精确匹配环境，不使用本技能；停下问人类如何继续）。

本技能只使用会话中已挂载的环境。接入或摘除环境的请求是 agentgateway 侧的操作：回答它超出本技能的能力范围、属于网关侧的事务。

## 操作环境

1. **提取环境 ID。** 从提示词中取出精确的 `attached_local_…` 字符串，该字符串就是环境 ID。
2. **定位 MCP 方法。** 用环境 ID 扫描会话中可用的 MCP 工具方法，这些工具方法可用于操作环境。
3. **执行 MCP 方法。** 根据需求执行合适的 MCP 方法以操作环境。
