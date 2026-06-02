"""
模式5: Evaluator-Optimizer (评估优化器)
场景: 翻译质量优化 — Generator 翻译文本，
      Evaluator 评估质量并给出改进建议，循环迭代
"""

import os
import json
from openai import OpenAI
from dataclasses import dataclass, field

client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
MODEL = "gpt-4o"


@dataclass
class EvalResult:
    passed: bool
    score: int           # 1-10
    issues: list[str]    # 具体问题列表
    suggestions: list[str]  # 改进建议
    reasoning: str       # 评估理由


def generator(source: str, target_lang: str, feedback: str = "") -> str:
    """Generator: 翻译文本（首次）或根据反馈改进翻译"""
    
    if feedback:
        prompt = f"""改进以下翻译，解决评估者指出的问题：

原文: {source}
当前翻译: [见上一轮]
评估反馈: {feedback}

请提供更好的{target_lang}翻译，直接输出翻译结果，不要解释。"""
    else:
        prompt = f"将以下文本翻译为{target_lang}，保持原文的语气和风格：\n\n{source}"
    
    resp = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": f"你是专业的{target_lang}翻译，追求信达雅。"},
            {"role": "user", "content": prompt},
        ],
        max_tokens=1024,
    )
    return resp.choices[0].message.content.strip()


def evaluator(source: str, translation: str, target_lang: str, pass_threshold: int = 8) -> EvalResult:
    """Evaluator: 评估翻译质量，返回结构化反馈"""
    
    prompt = f"""评估以下翻译的质量。

原文: {source}
翻译 ({target_lang}): {translation}

评估维度（每项1-10分）：
1. 准确性：原文意思是否完整传达
2. 流畅性：译文是否自然流畅
3. 风格：是否保持原文语气和风格
4. 文化适应性：是否考虑目标语言文化习惯

返回 JSON:
{{
  "overall_score": <综合评分 1-10>,
  "passed": =8，否则 false>,
  "issues": ["具体问题1", "具体问题2"],
  "suggestions": ["改进建议1", "改进建议2"],
  "reasoning": "总体评估说明"
}}"""
    
    resp = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": "你是专业翻译质量评估专家，给出客观严格的评估。"},
            {"role": "user", "content": prompt},
        ],
        response_format={"type": "json_object"},
        max_tokens=512,
    )
    
    data = json.loads(resp.choices[0].message.content)
    return EvalResult(
        passed=data["passed"],
        score=data["overall_score"],
        issues=data.get("issues", []),
        suggestions=data.get("suggestions", []),
        reasoning=data.get("reasoning", ""),
    )


def evaluator_optimizer_pipeline(
    source: str,
    target_lang: str,
    max_iterations: int = 3,
    pass_threshold: int = 8,
) -> dict:
    """
    Evaluator-Optimizer 主循环:
    生成 → 评估 → [不达标? → 反馈 → 重新生成] → 达标 → 输出
    """
    history = []
    feedback = ""
    
    for iteration in range(1, max_iterations + 1):
        print(f"\n{'─'*40}")
        print(f"迭代 {iteration}/{max_iterations}")
        
        # Generator: 生成或改进翻译
        translation = generator(source, target_lang, feedback)
        print(f"[Generator] 翻译: {translation}")
        
        # Evaluator: 评估质量
        eval_result = evaluator(source, translation, target_lang, pass_threshold)
        print(f"[Evaluator] 评分: {eval_result.score}/10 | {'✓ 通过' if eval_result.passed else '✗ 需改进'}")
        print(f"[Evaluator] {eval_result.reasoning}")
        
        history.append({
            "iteration": iteration,
            "translation": translation,
            "score": eval_result.score,
            "passed": eval_result.passed,
        })
        
        if eval_result.passed:
            print(f"\n✓ 翻译在第 {iteration} 轮达到质量标准（{eval_result.score}/10）")
            return {"final_translation": translation, "iterations": iteration, "history": history}
        
        # 构建反馈给下一轮 Generator
        feedback = "\n".join([
            f"问题: {', '.join(eval_result.issues)}",
            f"建议: {', '.join(eval_result.suggestions)}",
        ])
        print(f"[Evaluator] 反馈给 Generator: {feedback[:100]}...")
    
    # 达到最大迭代次数，返回最佳结果
    best = max(history, key=lambda x: x["score"])
    print(f"\n⚠ 达到最大迭代次数，返回最高分版本（第{best['iteration']}轮, {best['score']}/10）")
    return {"final_translation": best["translation"], "iterations": max_iterations, "history": history}


if __name__ == "__main__":
    result = evaluator_optimizer_pipeline(
        source="""The heart of the matter is not whether AI will replace humans, 
        but whether humans will adapt quickly enough to thrive alongside it.""",
        target_lang="中文",
        max_iterations=3,
        pass_threshold=8,
    )
    print(f"\n最终翻译:\n{result['final_translation']}")
    print(f"总迭代次数: {result['iterations']}")