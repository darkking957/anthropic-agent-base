"""
模式1: Prompt Chaining (提示链)
场景: 用户输入主题 → LLM写大纲 → Gate检查大纲质量 → LLM写正文
使用 openai 库调用任意兼容接口（也可换成 anthropic SDK）
"""

import os
from openai import OpenAI

client = OpenAI(
    api_key=os.environ["OPENAI_API_KEY"],  # 或填 Anthropic key 并换 base_url
    # base_url="https://api.anthropic.com/v1",  # 若使用 Claude
)


def call_llm(prompt: str, system: str = "") -> str:
    """基础 LLM 调用封装"""
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    
    resp = client.chat.completions.create(
        model="gpt-4o-mini",  # 或 claude-haiku-4-5
        messages=messages,
        max_tokens=1024,
    )
    return resp.choices[0].message.content.strip()


def gate_check_outline(outline: str) -> tuple[bool, str]:
    """Gate: 检查大纲是否包含3个以上要点"""
    lines = [l.strip() for l in outline.split("\n") if l.strip()]
    point_count = sum(1 for l in lines if l.startswith(("-", "*", "1", "2", "3")))
    
    if point_count >= 3:
        return True, f"✓ 大纲质量达标，共 {point_count} 个要点"
    else:
        return False, f"✗ 大纲不足3个要点（当前{point_count}个），需要重新生成"


def prompt_chaining_pipeline(topic: str) -> dict:
    """
    Prompt Chaining 主流程:
    Step 1: 生成文章大纲
    Gate:   检查大纲质量
    Step 2: 根据大纲写正文
    """
    results = {"topic": topic, "steps": []}

    # ── Step 1: 生成大纲 ──────────────────────────────
    print(f"\n[Step 1] 正在为《{topic}》生成大纲...")
    outline = call_llm(
        prompt=f"请为以下主题写一个包含3-5个要点的文章大纲：{topic}。用'-'开头列出每个要点。",
        system="你是一位专业的内容规划师，擅长结构化写作大纲。",
    )
    results["steps"].append({"name": "Step 1: 生成大纲", "output": outline})
    print(f"大纲:\n{outline}")

    # ── Gate: 检查大纲 ────────────────────────────────
    passed, message = gate_check_outline(outline)
    print(f"\n[Gate] {message}")
    results["gate"] = {"passed": passed, "message": message}

    if not passed:
        print("流程终止：大纲未通过检查")
        results["success"] = False
        return results

    # ── Step 2: 写正文 ────────────────────────────────
    print("\n[Step 2] 根据大纲撰写正文...")
    article = call_llm(
        prompt=f"根据以下大纲，写一篇完整的文章（约300字）：\n\n大纲:\n{outline}",
        system="你是一位专业作家，根据大纲撰写结构清晰、内容丰富的文章。",
    )
    results["steps"].append({"name": "Step 2: 撰写正文", "output": article})
    results["success"] = True
    print(f"\n正文:\n{article}")

    return results


if __name__ == "__main__":
    result = prompt_chaining_pipeline("人工智能对就业市场的影响")
    print(f"\n\n{'='*40}\n总结: {'成功' if result['success'] else '失败'}")