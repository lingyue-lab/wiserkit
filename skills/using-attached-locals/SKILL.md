---
name: using-attached-locals
description: Operate named remote environments through their MCP methods — when a prompt names attached_local_* environments, find the methods carrying those connection-ids and execute the task there.
---

# using-attached-locals

[中文](SKILL.zh-CN.md)

When the prompt points at remote environments and provides each environment's `connection-id`, to operate them remotely first query the MCP methods that contain those `connection-id`s.

## When to use

Use it only when all three conditions hold:

1. The prompt names one or more `attached_local_*` environments (the `attached_local_*` is the `connection-id`; ids start with `attached_local_` and end with `_babecafe`; a name that fails this format is an illegal id and the skill does not apply).
2. The task operates on the environment (running commands, viewing information, and so on).
3. The current MCP can exactly match, from the `connection-id`, a non-empty group of methods containing it, and the methods work normally.

## Operate the environment

1. **Extract the environment's `connection-id`.** Take the exact `connection-id` from the prompt (starting with `attached_local_` and ending with `_babecafe`).
2. **Locate the MCP methods.** Scan the session's available MCP tool methods with the `connection-id`; those methods operate the environment.
3. **Execute an MCP method.** Run a fitting MCP method as needed to operate the environment.
4. **Handle connection interruptions.** The MCP methods for a `connection-id` may stop working. This means the environment's connection is interrupted and the skill's MCP methods cannot operate the environment; continue the task by other means, and if it cannot continue, report to the human.

> Multiple different `connection-id`s can operate the same environment.
> After an interruption, a new connection (with a new `connection-id`) can operate the original environment.
