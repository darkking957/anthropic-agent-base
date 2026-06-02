"""
模式2: Routing (路由)
场景: 客服系统 — 将用户问题分类并路由到专门处理器
不同类别使用不同系统提示和（可选地）不同模型
"""

import os
from dataclasses import dataclass
from enum import Enum
from openai import OpenAI

client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])


class Category(Enum):
    REFUND    = "refund"       # 退款相关
    TECHNICAL = "technical"    # 技术问题
    GENERAL   = "general"      # 一般咨询
    COMPLAINT = "complaint"    # 投诉


# 每个类别的专门系统提示 ─────────────────────────────
SYSTEM_PROMPTS = {
    Category.REFUND: """你是退款专员。严格遵守退款政策：
    - 30天内可全额退款
    - 超过30天需要主管审批
    - 数字产品一经激活不退款
    始终确认订单号并同情地回应客户。""",
    
    Category.TECHNICAL: """你是技术支持工程师。诊断问题时：
    1. 收集系统信息（版本、操作系统）
    2. 尝试基本排查步骤
    3. 必要时升级到二线支持
    用技术但易懂的语言回答。""",
    
    Category.GENERAL: """你是友好的客服代表。提供简洁、
    有帮助的回答。如果问题超出范围，礼貌地转接专业部门。""",
    
    Category.COMPLAINT: """你是客户关系专家，处理投诉。
    先道歉承认问题，再提出具体解决方案，最后确认客户满意。
    保持专业且富有同情心的语气。""",
}

# 按复杂度选择模型（体现原文"路由到合适模型"的思想）
MODEL_MAP = {
    Category.GENERAL:   "gpt-4o-mini",   # 简单问题用小模型
    Category.REFUND:    "gpt-4o-mini",
    Category.TECHNICAL: "gpt-4o",         # 复杂问题用大模型
    Category.COMPLAINT: "gpt-4o",
}


def classify_query(query: str) -> Category:
    """Router: 用 LLM 对输入分类（也可用规则/关键词）"""
    prompt = f"""将以下客服问题分类为: refund, technical, general, complaint
    
问题: {query}

只输出一个词（refund/technical/general/complaint），不要解释。"""
    
    resp = client.chat.completions.create(
        model="gpt-4o-mini",  # 路由本身用小模型节省成本
        messages=[{"role": "user", "content": prompt}],
        max_tokens=10,
    )
    
    result = resp.choices[0].message.content.strip().lower()
    
    try:
        return Category(result)
    except ValueError:
        return Category.GENERAL  # 默认路由


def handle_query(query: str, category: Category) -> str:
    """专门处理器：使用对应类别的系统提示"""
    model = MODEL_MAP[category]
    system = SYSTEM_PROMPTS[category]
    
    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": query},
        ],
        max_tokens=512,
    )
    return resp.choices[0].message.content.strip()


def routing_pipeline(query: str) -> dict:
    """Routing 主流程"""
    print(f"\n{'='*50}")
    print(f"用户: {query}")
    
    # Step 1: 分类
    category = classify_query(query)
    model = MODEL_MAP[category]
    print(f"[Router] → {category.value} （使用 {model}）")
    
    # Step 2: 路由到专门处理器
    response = handle_query(query, category)
    print(f"[{category.value}] {response}")
    
    return {"query": query, "category": category.value, "response": response}


if __name__ == "__main__":
    test_queries = [
        "我买的课程三周前激活了，能退款吗？",
        "软件在 Mac M2 上崩溃，错误代码 0x8007",
        "你们的营业时间是几点到几点？",
        "等了两周还没收到商品，态度太差了！",
    ]
    
    for q in test_queries:
        routing_pipeline(q)