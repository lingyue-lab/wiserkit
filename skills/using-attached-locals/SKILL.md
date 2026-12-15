---
name: using-attached-locals
description: Operate named remote environments through their MCP methods — when a prompt names attached_local_* environments, find the methods carrying those environment IDs and execute the task there.
---

# using-attached-locals

[中文](SKILL.zh-CN.md)

When the prompt points at remote environments and provides their environment IDs, to operate them remotely first query the MCP methods that contain those environment IDs.

## When to use

Use it only when all three conditions hold:

1. The prompt names one or more `attached_local_*` environments; the environment name is the ID, starting with `attached_local_` and ending with `_babecafe`; a name that fails this format is an illegal ID and the skill does not apply.
2. The task operates on the environment (running commands, viewing information, and so on).
3. The environment ID exactly matches a non-empty group of MCP methods containing it.

## Operate the environment

1. **Extract the environment ID.** Take the exact environment ID from the prompt (starting with `attached_local_` and ending with `_babecafe`).
2. **Locate the MCP methods.** Scan the session's available MCP tool methods for the environment ID; those methods operate the environment.
3. **Execute an MCP method.** Run the method that fits the task's need to operate the environment.
4. **Handle connection interruptions.** The connection to an attached-local environment may be interrupted, causing MCP methods to fail. When this happens, continue the task by other means; if it cannot continue, report to the human.
