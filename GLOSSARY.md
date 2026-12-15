---
title: Glossary
---

<div align="center">

**English** | [中文](GLOSSARY.zh-CN.md)

</div>

# Glossary

wiserkit is a behavior-shaping skill framework for Hermes. This glossary covers the attached-local remote-execution domain its skills operate in.

## Language

**attached-local target**:
An agentgateway-proxied MCP entry whose name starts with `attached_local`; it exposes the **MCP method**s of one **remote environment**.
_Avoid_: attached-local (alone, when meaning the entry), mcp target

**attached-locals**:
The family of **attached-local target**s attached to a session.
_Avoid_: locals, sandboxes

**remote environment**:
The machine an **attached-local target** reaches over SSH; the place a task the user names actually runs.
_Avoid_: host, sandbox (when meaning the machine)

**connection-id**:
The identifier of an **attached-local target**: starting with `attached_local_` and ending with `_babecafe`; **MCP method**s are matched by containing it. Several **connection-id**s can reach the same **remote environment**, and after an interruption a new **connection-id** operates the original environment.
_Avoid_: environment ID, env id, target name

**MCP method**:
One callable operation exposed by an **attached-local target**, chosen for a task by its in-session description.
_Avoid_: tool (when meaning a target's operation), mcp tool
