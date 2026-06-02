"""
模式3: Parallelization (并行化)
演示两个变体:
  A) Sectioning: 内容评估的多维并行（安全+事实+质量）
  B) Voting: 多个LLM对同一问题投票，多数决定答案
"""

import os
import asyncio
from openai import AsyncOpenAI

client = AsyncOpenAI(api_key=os.environ["OPENAI_API_KEY"])
MODEL = "gpt-4o-mini"


async def llm_call(prompt: str, system: str = "") -> str:
    """异步 LLM 调用"""
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    
    resp = await client.chat.completions.create(
        model=MODEL,
        messages=messages,
        max_tokens=256,
    )
    return resp.choices[0].message.content.strip()


# ══ 变体 A: Sectioning ══════════════════════════════════

async def evaluate_content_parallel(content: str) -> dict:
    """
    并行从三个维度评估内容：安全、事实、语言质量
    使用 asyncio.gather 同时发起所有请求
    """
    
    # 三个专门的评估任务（并行）
    safety_task = llm_call(
        prompt=f"评估以下内容是否安全合规。只回答 SAFE 或 UNSAFE，然后一句理由:\n{content}",
        system="你是内容安全审核员，专注于检测有害、违规内容。",
    )
    fact_task = llm_call(
        prompt=f"评估以下内容的事实准确性（1-5分，5=非常准确）。给出分数和理由:\n{content}",
        system="你是事实核查员，评估陈述的准确性和可信度。",
    )
    quality_task = llm_call(
        prompt=f"评估以下内容的语言质量（1-5分，5=优秀）。给出分数和理由:\n{content}",
        system="你是语言编辑，评估文字表达的清晰度和专业性。",
    )
    
    # gather 并行执行，总时间 ≈ 最慢单个任务（而非三者之和）
    safety_result, fact_result, quality_result = await asyncio.gather(
        safety_task, fact_task, quality_task
    )
    
    return {
        "content":   content,
        "safety":    safety_result,
        "facts":     fact_result,
        "quality":   quality_result,
        "passed":    "SAFE" in safety_result.upper(),
    }


# ══ 变体 B: Voting ═══════════════════════════════════════

async def voting_decision(question: str, n_voters: int = 5) -> dict:
    """
    多个 LLM 实例对同一问题投票
    适用于需要提高可信度的二元判断
    """
    
    prompt = f"""判断以下代码是否存在安全漏洞。只回答 YES（有漏洞）或 NO（安全）：

```python
import os
user_input = input("输入文件路径: ")
os.system(f"cat {{user_input}}")  # 直接执行用户输入
```

只输出 YES 或 NO。"""
    
    # 并行发起 n_voters 个独立投票
    votes = await asyncio.gather(
        *[llm_call(prompt) for _ in range(n_voters)]
    )
    
    yes_count = sum(1 for v in votes if "YES" in v.upper())
    no_count = n_voters - yes_count
    verdict = "YES - 存在漏洞" if yes_count > no_count else "NO - 代码安全"
    
    return {
        "question":  question,
        "votes":     votes,
        "yes_count": yes_count,
        "no_count":  no_count,
        "verdict":   verdict,
        "confidence": max(yes_count, no_count) / n_voters,
    }


async def main():
    # 演示 Sectioning
    print("=== Sectioning: 多维内容评估 ===")
    result = await evaluate_content_parallel(
        "量子计算机将在2030年使所有加密算法失效，届时互联网将完全不安全。"
    )
    print(f"安全性: {result['safety']}")
    print(f"事实性: {result['facts']}")
    print(f"质量:   {result['quality']}")
    print(f"通过审核: {result['passed']}")
    
    # 演示 Voting
    print("\n=== Voting: 安全漏洞检测投票 ===")
    vote_result = await voting_decision("代码安全漏洞检测", n_voters=5)
    print(f"投票结果: {vote_result['yes_count']}票有漏洞 / {vote_result['no_count']}票安全")
    print(f"最终判断: {vote_result['verdict']}")
    print(f"置信度: {vote_result['confidence']:.0%}")


if __name__ == "__main__":
    asyncio.run(main())