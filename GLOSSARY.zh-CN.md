---
title: 术语表
---

<div align="center">

[English](GLOSSARY.md) | **中文**

</div>

# 术语表

wiserkit 是面向 Hermes 的行为塑形技能框架。本术语表收录其技能所操作的 attached-local 远程执行领域词汇。

## 语言

**attached-local target**：
名字以 `attached_local` 开头、经 agentgateway 代理的 MCP 入口；它暴露一个 **remote environment** 的全部 **MCP method**。
_Avoid_：attached-local（单独使用且意指入口时）、mcp target

**attached-locals**：
会话所挂载的 **attached-local target** 家族。
_Avoid_：locals、sandboxes

**remote environment**：
**attached-local target** 经 SSH 到达的机器；用户点名的任务实际运行之处。
_Avoid_：host、sandbox（意指机器时）

**connection-id**：
**attached-local target** 的标识：以 `attached_local_` 开始、以 `_babecafe` 结尾；**MCP method** 按包含它来匹配。多个 **connection-id** 可到达同一个 **remote environment**，连接中断后新的 **connection-id** 可操作原环境。
_Avoid_：environment ID、env id、target name

**MCP method**：
**attached-local target** 暴露的单个可调用操作，按其会话内描述为任务挑选。
_Avoid_：tool（意指 target 的操作时）、mcp tool
