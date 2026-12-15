---
name: using-attached-locals
description: 通过 MCP 方法操作指定的远程环境——提示词点名 attached_local_* 环境时，找到携带这些环境 ID 的方法并在其中执行任务。
---

# using-attached-locals

[English](SKILL.md)

当提示词指向远程环境且提供了环境 ID 时，如果想远程操作它们，先在 MCP 方法中查询包含这些环境 ID 的方法。

## 何时使用

下列条件都满足时使用：

1. 提示词点名了一个或多个 `attached_local_*` 环境，环境名即 ID，以 `attached_local_` 开始，以 `_babecafe` 结尾，不符合要求为非法 ID，不使用本技能。
2. 需要操作（运行命令、查看信息等）环境。
3. 能够基于环境 ID 精确匹配出 MCP 中包含该 ID 的方法（不为空）。

## 操作环境

1. **提取环境 ID。** 从提示词中取出精确的环境 ID（以 `attached_local_` 开始，以 `_babecafe` 结尾）。
2. **定位 MCP 方法。** 用环境 ID 扫描会话中可用的 MCP 工具方法，这些工具方法可用于操作环境。
3. **执行 MCP 方法。** 根据需求执行合适的 MCP 方法以操作环境。
4. **处理连接中断。** attached-local 环境的连接有可能被中断，此时 MCP 方法失败。遇到这种情况，用别的方式继续任务；如无法继续，向人类报告。
