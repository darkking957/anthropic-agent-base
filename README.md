# 🤖 Anthropic Agent Workflows — 五种模式精读与实现

> 基于 Anthropic 官方博文 [Building Effective Agents](https://www.anthropic.com/engineering/building-effective-agents) 的精读笔记与 Python 代码实现。

## 📖 背景

Anthropic 在 2024 年 12 月发布的这篇博文，是目前业界最具参考价值的 Agent 系统设计指南之一。核心观点：

> *"Consistently, the most successful implementations use simple, composable patterns rather than complex frameworks."*

本项目将博文中的五种 Workflow 模式逐一精读、图解，并各自用 Python 实现一个可运行的完整示例。

---

## 🗂️ 项目结构

```
anthropic-agent-base/
├── README.md
├── requirements.txt
├── .gitignore
├── 01Prompt-Chaining.py
├── 02Routing.py
├── 03Parallelization.py
├── 04Orchestrator-Workers.py
└── 05Evaluator-Optimizer.py
```

---

## 🧩 五种模式速览

| 文件 | 模式 | 核心机制 | 适用场景 |
|------|------|----------|----------|
| `01Prompt-Chaining.py` | **Prompt Chaining** | 顺序步骤 + Gate 检查 | 任务可分解为固定子步骤，追求准确性 |
| `02Routing.py` | **Routing** | 分类输入 → 专门处理器 | 输入有明显类别，各类需不同策略 |
| `03Parallelization.py` | **Parallelization** | 并行执行 + 聚合结果 | 独立子任务提速（Sectioning）或多数投票（Voting） |
| `04Orchestrator-Workers.py` | **Orchestrator-Workers** | 动态规划 + 分配 Worker | 子任务数量/类型事先未知的复杂任务 |
| `05Evaluator-Optimizer.py` | **Evaluator-Optimizer** | 生成 → 评估 → 迭代循环 | 有明确质量标准，迭代改进有价值 |

### Workflows vs Agents 的本质区别

- **Workflow**：执行路径在代码中预定义，LLM 在固定节点做决策，适合可预测任务。
- **Agent**：LLM 动态决定下一步，自主控制整个流程，适合开放性任务。

> 💡 生产环境中大多数可靠的 agentic 系统实际上是 Workflow，而非完全自主的 Agent。

---

## ⚡ 快速开始

### 1. 克隆仓库

```bash
git clone https://github.com/YOUR_USERNAME/anthropic-agent-base.git
cd anthropic-agent-base
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置 API Key

```bash
# 使用 OpenAI
export OPENAI_API_KEY="sk-..."

# 或使用 Anthropic（修改各文件中的 client 初始化即可）
export ANTHROPIC_API_KEY="sk-ant-..."
```

### 4. 运行任意示例

```bash
python 01Prompt-Chaining.py
python 02Routing.py
python 03Parallelization.py       # 异步，需 Python 3.10+
python 04Orchestrator-Workers.py  # 异步，需 Python 3.10+
python 05Evaluator-Optimizer.py
```

---

## 📂 各模式详解

### 01 · Prompt Chaining

```
Input → [LLM Step 1] → Gate ✓ → [LLM Step 2] → Output
                              ↓ 失败则中止
```

将任务分解为顺序步骤，每次 LLM 调用处理上一步输出。Gate 是中间的程序化检查点，防止错误传播到下一步。

**示例场景**：输入主题 → 生成大纲 → Gate 检查大纲质量 → 撰写正文

**核心取舍**：用延迟换取更高准确率——每次 LLM 只处理更简单的子任务。

---

### 02 · Routing

```
Input → [Router LLM] → 退款处理 Handler
                     → 技术支持 Handler  → Output
                     → 一般咨询 Handler
```

对输入分类并路由到专门的下游处理器。关键洞察：对某类输入的优化往往损害其他输入的表现，Routing 通过分而治之解决这个问题。

**示例场景**：客服系统按问题类型路由；简单问题用小模型，复杂问题用大模型。

---

### 03 · Parallelization

两种变体：

**Sectioning（分段）**：任务切分为独立子任务并行执行
```
Input → Worker A（安全检查）  ↘
      → Worker B（事实核查）  → Aggregator → Output
      → Worker C（质量评估）  ↗
```

**Voting（投票）**：同一任务多次运行，多数决
```
Input → LLM 实例 1 ↘
      → LLM 实例 2  → 多数投票 → 最终判断
      → LLM 实例 3 ↗
```

**示例场景**：内容多维评估（Sectioning）；代码安全漏洞检测（Voting）。

---

### 04 · Orchestrator-Workers

```
Task → [Orchestrator: 分析 → 规划 → 分配]
                ↓ 动态决定子任务（事先未知）
       Worker A / Worker B / Worker C（并行）
                ↓
       [Orchestrator: 合成 → 输出]
```

与 Parallelization 的关键区别：**子任务不是预定义的**，由 Orchestrator LLM 根据具体输入动态决定。

**示例场景**：研究助手动态规划子研究方向；处理 GitHub issue（涉及哪些文件事先未知）。

---

### 05 · Evaluator-Optimizer

```
Input → [Generator] → [Evaluator] → PASS → Output
              ↑              ↓
              └──── 反馈循环（不达标则继续）
```

生成-评估迭代循环。两个适用信号：① LLM 响应能被明确反馈改善；② LLM 本身能提供那样的反馈。

**示例场景**：文学翻译多轮打磨；代码生成（测试失败 → 反馈 → 重写 → 再测）。

---

## 🔧 依赖说明

`requirements.txt` 内容：

```
openai>=1.0.0
anthropic>=0.20.0
```

切换到 Anthropic SDK 只需修改各文件顶部的 client 初始化：

```python
# 当前（OpenAI）
from openai import OpenAI
client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])

# 改为 Anthropic
import anthropic
client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
```

---

## 📚 延伸阅读

- [Building Effective Agents — Anthropic](https://www.anthropic.com/engineering/building-effective-agents)
- [Anthropic Cookbook — Agent Patterns](https://platform.claude.com/cookbook/patterns-agents-basic-workflows)
- [Effective Context Engineering for AI Agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- [Model Context Protocol (MCP)](https://www.anthropic.com/news/model-context-protocol)

---

## License

MIT
