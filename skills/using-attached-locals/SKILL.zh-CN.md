---
name: using-attached-locals
description: 通过 MCP 方法操作指定的远程环境——提示词点名 attached_local_* 环境时，找到携带这些 connection-id 的方法并在其中执行任务。
---

# using-attached-locals

[English](SKILL.md)

当提示词指向远程环境且提供了每个环境的 `connection-id` 时，如果想远程操作它们，先在 MCP 方法中查询包含这些 `connection-id` 的方法。

## 何时使用

下列条件都满足时使用：

1. 提示词点名了一个或多个 `attached_local_*` 环境（`attached_local_*` 即 `connection-id`，id 都以 `attached_local_` 开始，以 `_babecafe` 结尾，不符合要求为非法 id，不使用本技能）。
2. 需要操作（运行命令、查看信息等）环境。
3. 当前 MCP 能够基于 `connection-id` 精确匹配出包含该 id 的一组方法（不为空），且方法可正常工作。

## 操作环境

1. **提取环境对应的 `connection-id`。** 从提示词中取出精确的 `connection-id`（以 `attached_local_` 开始，以 `_babecafe` 结尾）。
2. **定位 MCP 方法。** 用 `connection-id` 扫描会话中可用的 MCP 工具方法，这些工具方法可用于操作环境。
3. **执行 MCP 方法。** 按需执行合适的 MCP 方法以操作环境。
4. **处理连接中断。** `connection-id` 对应的 MCP 方法可能失效。遇到这种情况，意味着环境的连接中断，无法使用本技能中的 MCP 方法操作环境，用别的方式继续任务；如无法继续，向人类报告。

> 多个不同的 `connection-id` 可操作同一个环境。
> 连接中断后，可新建连接（带新的 `connection-id`）操作原环境。
