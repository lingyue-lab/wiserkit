---
name: using-attached-locals
description: Operate a named remote environment through its MCP methods — when a prompt names an attached_local_* environment, find the methods carrying that environment ID and execute the task there.
---

# using-attached-locals

[中文](SKILL.zh-CN.md)

When a prompt points to a remote environment whose name starts with `attached_local_`, query the MCP methods that exactly contain that environment ID; those methods operate the remote environment directly.

## When to use

Use it only when all three conditions hold:

1. The prompt names an `attached_local_*` environment, and `attached_local_*` is the environment ID.
2. The task operates on that environment (executing commands, viewing, troubleshooting, and so on).
3. The environment ID exactly matches a group of MCP methods, and no environment IDs within that group are substrings of one another (`attached_local_a` and `attached_local_ab` share a prefix — a containment relationship — so the environment cannot be matched exactly; do not use this skill, stop and ask the human how to proceed).

The skill uses environments already attached to the session. A request to attach or detach an environment is an agentgateway-side operation: answer that it is outside this skill's capability and belongs on the gateway side.

## Operate the environment

1. **Extract the environment ID.** Take the exact `attached_local_…` string from the prompt; that string is the environment ID.
2. **Locate the MCP methods.** Scan the session's available MCP tool methods for the environment ID; those methods operate the environment.
3. **Execute an MCP method.** Run the method that fits the task's need to operate the environment.
