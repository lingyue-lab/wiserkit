---
name: using-attached-locals
description: Run a task inside a named attached-local remote environment — when a prompt names an attached-local-* environment to execute in or reports a fault there, find the matching MCP target and pick its method from in-session tool descriptions.
---

# using-attached-locals

[中文](SKILL.zh-CN.md)

When a prompt targets a named remote environment — an agentgateway MCP target whose name starts with `attached-local` (example: `attached-local-sandbox-192.168.1.202-dhyugg`) — run the task inside that environment through the target's MCP methods. Commands for the task run through the matched target; the local shell serves this checkout only.

## When to use

Use it when either holds:

1. The prompt names an `attached-local-*` environment and asks to execute or run something there.
2. The prompt reports a fault in a named remote environment (for example, its docker instance misbehaving).

The skill uses already-attached targets. A request to attach or detach an environment is an agentgateway-side operation: answer that it is outside this skill's capability and belongs on the gateway side.

## Steps

1. **Extract the environment name.** Take the exact `attached-local-…` string from the prompt. Done when the prompt carries that exact string. A partial name or no name at all means stop and ask the human which environment; never guess.
2. **Find the target.** Scan the session's available MCP tools for the exact name — every method of a target carries the target name. Done when all methods of exactly one target are identified. Zero matches: tell the human the target is not attached in this session. Multiple matches: stop and ask which one.
3. **Pick the method by task shape.** Read the matched tools' names and descriptions as they appear in this session: command execution for shell commands and docker diagnostics, file methods for file access, and so on. Done when one method whose description covers the task is chosen. The in-session tool descriptions are the source of truth; a remembered tool name is not.
4. **Execute and report.** Run through the chosen method with the remote environment's paths and working directory, verify the outcome from the method's output, and attribute the results to the environment name.
