"""
模式4: Orchestrator-Workers
场景: 研究助手 — Orchestrator 动态决定要搜集哪些信息，
      Worker 各自负责一个子任务，最后合成完整报告
"""

import os
import json
import asyncio
from openai import AsyncOpenAI

client = AsyncOpenAI(api_key=os.environ["OPENAI_API_KEY"])
MODEL = "gpt-4o"


async def llm_json(prompt: str, system: str) -> dict:
    """调用 LLM，期望返回 JSON"""
    resp = await client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        response_format={"type": "json_object"},
        max_tokens=1024,
    )
    return json.loads(resp.choices[0].message.content)


async def llm_text(prompt: str, system: str = "") -> str:
    """调用 LLM，返回文本"""
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    resp = await client.chat.completions.create(
        model=MODEL, messages=messages, max_tokens=1024
    )
    return resp.choices[0].message.content.strip()


async def orchestrate(research_topic: str) -> dict:
    """
    Orchestrator: 分析任务，动态规划子任务列表
    关键：子任务由 LLM 决定，不是硬编码的
    """
    print(f"\n[Orchestrator] 分析研究主题: {research_topic}")
    
    plan = await llm_json(
        prompt=f"""将以下研究主题分解为3-5个独立的子研究任务。
        
主题: {research_topic}

返回 JSON 格式:
{{
  "subtasks": [
    {{"id": "task_1", "title": "任务标题", "goal": "具体要研究的问题", "worker_role": "这个worker的角色"}},
    ...
  ],
  "synthesis_instruction": "如何将各子任务结果整合为最终报告的说明"
}}""",
        system="你是研究项目规划师，擅长将复杂研究主题分解为清晰的子任务。",
    )
    
    print(f"[Orchestrator] 规划了 {len(plan['subtasks'])} 个子任务:")
    for t in plan['subtasks']:
        print(f"  → {t['id']}: {t['title']}")
    
    return plan


async def worker(subtask: dict) -> dict:
    """Worker: 执行单个子任务"""
    print(f"[Worker {subtask['id']}] 开始: {subtask['title']}")
    
    result = await llm_text(
        prompt=f"请深入研究以下问题，提供详细、有洞察力的分析（200字以内）：\n\n{subtask['goal']}",
        system=f"你是 {subtask['worker_role']}，专注于提供专业深入的分析。",
    )
    
    print(f"[Worker {subtask['id']}] ✓ 完成")
    return {"task_id": subtask["id"], "title": subtask["title"], "result": result}


async def synthesize(topic: str, worker_results: list, instruction: str) -> str:
    """Orchestrator: 合成所有 Worker 的结果"""
    print("\n[Orchestrator] 合成最终报告...")
    
    results_text = "\n\n".join(
        f"## {r['title']}\n{r['result']}" for r in worker_results
    )
    
    report = await llm_text(
        prompt=f"""基于以下各专项研究结果，撰写关于"{topic}"的综合报告。

各专项研究:
{results_text}

合成说明: {instruction}

要求: 报告需结构清晰，融合所有子研究的洞察，提供独到的综合分析。""",
        system="你是资深研究员，擅长综合多方信息写出见解深刻的研究报告。",
    )
    return report


async def orchestrator_workers_pipeline(topic: str) -> str:
    """完整的 Orchestrator-Workers 流程"""
    
    # Step 1: Orchestrator 规划（动态决定子任务）
    plan = await orchestrate(topic)
    
    # Step 2: Workers 并行执行各子任务
    print("\n[Workers] 并行执行所有子任务...")
    worker_results = await asyncio.gather(
        *[worker(subtask) for subtask in plan["subtasks"]]
    )
    
    # Step 3: Orchestrator 合成结果
    final_report = await synthesize(
        topic, list(worker_results), plan["synthesis_instruction"]
    )
    
    print(f"\n{'='*50}")
    print(f"最终报告:\n{final_report}")
    return final_report


if __name__ == "__main__":
    asyncio.run(orchestrator_workers_pipeline("大语言模型对软件开发行业的影响"))