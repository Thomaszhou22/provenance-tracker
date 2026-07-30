# Provenance Tracker

<div align="center">

[English](./README.md) | [中文](#中文)

[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/Thomaszhou22/provenance-tracker?style=social)](https://github.com/Thomaszhou22/provenance-tracker/stargazers)
[![OpenClaw](https://img.shields.io/badge/OpenClaw-compatible-blue)](https://openclaw.ai)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-compatible-purple)](https://claude.ai)
[![Cursor](https://img.shields.io/badge/Cursor-compatible-orange)](https://cursor.sh)
[![Platform](https://img.shields.io/badge/platform-all%20agent%20platforms-green)]

</div>

---

<a id="中文"></a>

## 项目简介

AI 助手每天都在自信地陈述事实。但当用户问"这个数据从哪来的？"时，助手答不上来。信息可能来自网页、记忆文件、用户对话、工具输出，或者模型的训练数据，但助手从不说清楚到底是哪个。

Provenance Tracker 解决这个问题。每条事实声明都会加上行内引用编号，每条回复末尾附带来源列表。用户可以清楚看到哪些回答有据可查，哪些只是模型的推断或记忆。

## 功能

- **行内引用** — 在回复的事实声明后追加 `[1]`、`[2]` 编号
- **来源列表** — 每条实质性回复末尾生成可折叠的来源清单
- **12 种来源标签** — 标注每条来源类型：`[user]`、`[web]`、`[file]`、`[exec]`、`[api]`、`[browser]`、`[observation]`、`[memory]`、`[external]`、`[calculation]`、`[inference]`、`[training]`
- **幻觉标记** — 标记仅依赖训练数据、未经外部验证的声明
- **会话分析** — Python 脚本分析会话历史，生成来源报告
- **声明溯源** — 追溯任意具体声明的来源

## 效果演示

### 启用前（没有 Provenance Tracker）

```
用户：sub-tracker 用的什么后端？

助手：sub-tracker 使用 Supabase 作为后端，项目 ID 是
atlcfajejgwfhealkztd，部署在 Vercel 上。技术栈是 React +
TypeScript + Tailwind CSS + Recharts。
```

问题：用户无法判断哪些信息准确，哪些可能过时或编造。

### 启用后（有 Provenance Tracker）

```
用户：sub-tracker 用的什么后端？

助手：sub-tracker 使用 Supabase 作为后端 [1]，项目 ID 是
atlcfajejgwfhealkztd [1]，部署在 Vercel 上 [1]。
技术栈是 React + TypeScript + Tailwind CSS [1] +
Recharts [2]。最后更新大约在 2026 年 4 月 [1]。

---
Sources:
[1] [memory] MEMORY.md, sub-tracker 项目部分
[2] [inference] 根据 MEMORY.md 技术栈描述推断 Recharts
```

### 为什么有用

每条声明都有编号来源。用户可以快速判断：

| 声明 | 来源 | 可信度 |
|------|------|--------|
| Supabase 项目 ID | MEMORY.md | 高（可直接查证） |
| 技术栈 | MEMORY.md | 高 |
| Recharts 使用 | 推断 | 中（可能是旧信息） |

如果助手纯靠训练数据编造了一个数字，来源标签会显示 `[training]`，可信度直接降到最低，用户一眼就能识别。

## 来源类型

| 标签 | 含义 | 可验证性 |
|------|------|----------|
| `[user]` | 用户在对话中提到的 | 最高 |
| `[web]` | 从网页实时抓取 | 高 |
| `[file]` | 从本地文件读取 | 高 |
| `[exec]` | Shell 命令输出，可复现 | 高 |
| `[api]` | 外部 API 返回的结构化数据 | 高 |
| `[browser]` | 通过浏览器快照/截图观察到 | 中高 |
| `[observation]` | 媒体分析（图片、PDF、视频） | 中高 |
| `[memory]` | 来自工作区记忆文件 | 中（可能过时） |
| `[external]` | 不可信的外部内容（邮件、聊天） | 不确定 |
| `[calculation]` | 助手自己计算的 | 较低（可能有误） |
| `[inference]` | 助手从其他来源推断的 | 较低 |
| `[training]` | 模型参数知识 | 最低（无法验证） |

## 安装

### 方式一：克隆到 skills 目录

```bash
git clone https://github.com/Thomaszhou22/provenance-tracker.git ~/.openclaw/skills/provenance-tracker
```

### 方式二：手动安装

```bash
mkdir -p ~/.openclaw/skills/provenance-tracker
cd ~/.openclaw/skills/provenance-tracker
# 将 SKILL.md、scripts/、references/、templates/ 复制到此目录
```

### 验证

重启 gateway，然后问助手一个事实性问题，回复末尾应该会出现 Sources 部分。

```bash
openclaw gateway restart
```

## 使用方法

### 开关模式

Provenance Tracker 有三种模式，随时对话切换：

| 模式 | 激活方式 | 行为 |
|------|----------|------|
| **关闭**（默认） | "provenance off" | 正常回复，不追加引用 |
| **标准** | "provenance on" | 仅在事实性回复中追加引用 |
| **研究** | "provenance research mode" | 所有回复都追加引用，包含来源日志 |

默认是**关闭**，不主动消耗 token，需要时手动开启。

### 示例（标准模式）

```
用户：provenance on

用户：sub-tracker 用的哪个 Supabase 项目？

助手：sub-tracker 使用的 Supabase 项目 ref 是
atlcfajejgwfhealkztd [1]。

---
Sources:
[1] [memory] MEMORY.md, sub-tracker 项目部分
```

随时关闭：

```
用户：provenance off

助手：好的，引用已关闭。
```

### 会话分析

从会话日志生成来源报告：

```bash
python3 scripts/provenance.py \
  --session ~/.openclaw/agents/main/sessions/ \
  --report markdown
```

JSON 格式输出：

```bash
python3 scripts/provenance.py \
  --session session.jsonl \
  --report json \
  -o report.json
```

### 声明溯源

追溯某条具体声明的来源：

```bash
python3 scripts/verify.py \
  --claim "Supabase project atlcfajejgwfhealkztd" \
  --sessions ~/.openclaw/agents/main/sessions/
```

## 示例报告

```
# Provenance Report

生成时间：2026-07-29T03:40:00
识别来源总数：23

## 来源汇总

| 类型    | 数量 |
|---------|------|
| 用户陈述 | 5    |
| 网页    | 8    |
| 记忆    | 3    |
| 文件    | 4    |
| 命令    | 3    |

## 质量标记

- 未发现问题。来源分布健康。
```

## 技术栈

- **Skill 格式**：OpenClaw AgentSkill（SKILL.md）
- **分析脚本**：Python 3.8+（无外部依赖）
- **兼容性**：OpenClaw 2026.x+

## 文件结构

```
provenance-tracker/
├── SKILL.md              # Skill 指令文件（由 agent 加载）
├── README.md             # 英文文档
├── README_CN.md          # 中文文档（本文件）
├── LICENSE               # MIT
├── scripts/
│   ├── provenance.py     # 会话日志分析和报告生成
│   └── verify.py         # 声明溯源工具
├── references/
│   └── source-types.md   # 来源类型规范
└── templates/
    └── provenance-log.md # 每日来源日志模板
```

## 局限性

- 来源追踪依赖助手诚实自报信息来源。Python 脚本可以验证工具调用历史，但无法检测助手从训练数据中悄然生成的声明。
- 分析脚本解析 OpenClaw 会话 JSONL 格式。其他 agent 框架可能需要适配代码。
- 行内引用每条回复增加 token（标准模式约 50-100，研究模式约 100-200）。默认关闭，不主动消耗。说 `provenance off` 随时禁用，无需删除 skill。

## 开源协议

MIT
