---
name: using-attached-locals
description: 在指定的 attached-local 远程环境中执行任务——提示词点名 attached-local-* 环境要求执行，或报告该环境中的故障时，找到匹配的 MCP target 并从会话内工具描述中挑选方法。
---

# using-attached-locals

[English](SKILL.md)

当提示词指向一个具名远程环境——名字以 `attached-local` 开头的 agentgateway MCP target（示例：`attached-local-sandbox-192.168.1.202-dhyugg`）——通过该 target 的 MCP 方法在那个环境内执行任务。任务命令一律经匹配到的 target 执行；本地 shell 只服务于本 checkout。

## 何时使用

下列场景之一成立时使用：

1. 提示词点名了 `attached-local-*` 环境，要求在其中执行或运行某事。
2. 提示词报告了具名远程环境中的故障（例如其中的 docker 实例行为异常）。

本技能只使用已挂载的 target。接入或摘除环境的请求是 agentgateway 侧的操作：回答它超出本技能的能力范围、属于网关侧的事务。

## 步骤

1. **提取环境名。** 从提示词中取出精确的 `attached-local-…` 字符串。提示词携带该精确字符串即完成。名字不完整或完全没有名字（只说"远程环境"）时停下问人类是哪个环境；绝不猜测。
2. **定位 target。** 用精确名字扫描会话中可用的 MCP 工具——target 的每个方法都携带 target 名。识别出**恰好一个** target 的全部方法即完成。零匹配：告诉人类该 target 本会话未挂载。多个匹配：停下问是哪一个。
3. **按任务形态挑方法。** 读取匹配工具在本会话中呈现的名称与描述：shell 命令和 docker 诊断用命令执行方法，文件访问用文件方法，以此类推。选出描述覆盖该任务的一个方法即完成。会话内的工具描述是唯一事实来源；记在脑子里的工具名不是。
4. **执行并汇报。** 用远程环境的路径与工作目录经所选方法执行，从方法输出核验结果，并把结果归属到该环境名下汇报。
