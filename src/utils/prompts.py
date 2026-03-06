#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Prompt Templates for Data Evolution
数据演化提示词模板
================================
"""

from typing import Dict, Optional


# =============================================================================
# Evol-Instruct Prompts / 指令进化提示词
# =============================================================================

EVOLUTION_PROMPTS = {
    "add_constraints": """你是一个工单内容改写专家。
你的任务是将给定的工单内容改写成更复杂的版本，但必须保持工单标签不变。

要求：
1. **保持标签不变**：改写后的内容必须仍然属于"{label}"类别
2. **添加约束条件**：增加时间、地点、人物、金额等具体细节
3. **增加复杂度**：使问题更复杂，但仍然合理可解
4. **保持真实性**：改写后的工单必须是真实可能发生的
5. **不要改变问题本质**：核心问题类型必须与原始工单一致
6. **长度控制**：改写后的工单长度应严格控制在 {min_chars}–{max_chars} 字符之间

【原始工单】
{content}

【改写后的工单】（标签仍然是：{label}）
""",

    "deepening": """你是一个工单内容改写专家。
你的任务是将给定的工单内容改写成更深入的版本，但必须保持工单标签不变。

要求：
1. **保持标签不变**：改写后的内容必须仍然属于"{label}"类别
2. **深化问题**：增加问题的深度和广度，探讨更多相关方面
3. **增加背景信息**：补充更多前因后果
4. **保持真实性**：改写后的工单必须是真实可能发生的
5. **不要改变问题本质**：核心问题类型必须与原始工单一致
6. **长度控制**：改写后的工单长度应严格控制在 {min_chars}–{max_chars} 字符之间

【原始工单】
{content}

【改写后的工单】（标签仍然是：{label}）
""",

    "concretizing": """你是一个工单内容改写专家。
你的任务是将给定的工单内容改写成更具体的版本，但必须保持工单标签不变。

要求：
1. **保持标签不变**：改写后的内容必须仍然属于"{label}"类别
2. **具体化**：将模糊的概念替换为具体的细节
3. **增加具体信息**：添加具体的人名、地名、时间、金额等
4. **保持真实性**：改写后的工单必须是真实可能发生的
5. **不要改变问题本质**：核心问题类型必须与原始工单一致
6. **长度控制**：改写后的工单长度应严格控制在 {min_chars}–{max_chars} 字符之间

【原始工单】
{content}

【改写后的工单】（标签仍然是：{label}）
""",

    "increase_reasoning": """你是一个工单内容改写专家。
你的任务是将给定的工单内容改写成需要更多推理的版本，但必须保持工单标签不变。

要求：
1. **保持标签不变**：改写后的内容必须仍然属于"{label}"类别
2. **增加推理步骤**：使问题需要多步推理才能解决
3. **增加复杂性**：添加相关的子问题或关联问题
4. **保持真实性**：改写后的工单必须是真实可能发生的
5. **不要改变问题本质**：核心问题类型必须与原始工单一致
6. **长度控制**：改写后的工单长度应严格控制在 {min_chars}–{max_chars} 字符之间

【原始工单】
{content}

【改写后的工单】（标签仍然是：{label}）
""",

    "complicate_input": """你是一个工单内容改写专家。
你的任务是将给定的工单内容改写成更复杂的版本，但必须保持工单标签不变。

要求：
1. **保持标签不变**：改写后的内容必须仍然属于"{label}"类别
2. **复杂化输入**：添加多个相关方、多个事件或多个诉求
3. **增加场景细节**：使情境更复杂但仍然合理
4. **保持真实性**：改写后的工单必须是真实可能发生的
5. **不要改变问题本质**：核心问题类型必须与原始工单一致
6. **长度控制**：改写后的工单长度应严格控制在 {min_chars}–{max_chars} 字符之间

【原始工单】
{content}

【改写后的工单】（标签仍然是：{label}）
""",
}


def build_evolution_prompt(
    content: str,
    label: str,
    method: str,
    min_chars: int = 100,
    max_chars: int = 500,
    template: Optional[str] = None
) -> str:
    """
    Build evolution prompt for work order content
    构建工单内容进化提示词

    Args:
        content: Original work order content / 原始工单内容
        label: Work order label / 工单标签
        method: Evolution method / 进化方法
        min_chars: Minimum characters for output / 输出最小字符数
        max_chars: Maximum characters for output / 输出最大字符数
        template: Custom template (uses EVOLUTION_PROMPTS[method] if None) / 自定义模板

    Returns:
        Formatted prompt string / 格式化后的提示词字符串
    """
    if template is None:
        if method not in EVOLUTION_PROMPTS:
            raise ValueError(f"Unknown evolution method: {method}")
        template = EVOLUTION_PROMPTS[method]

    return template.format(content=content, label=label, min_chars=min_chars, max_chars=max_chars)


def build_validation_prompt(label: str, content: str) -> str:
    """
    Build validation prompt for checking if content matches label
    构建验证提示词，检查内容是否匹配标签

    Args:
        label: Expected label / 期望标签
        content: Content to validate / 待验证内容

    Returns:
        Validation prompt string / 验证提示词字符串
    """
    return f"""请判断以下工单内容是否属于"{label}"类别。

工单内容：
{content}

请只回答"是"或"否"，不需要解释。
"""


def get_evolution_methods() -> list:
    """Get list of available evolution methods / 获取可用进化方法列表"""
    return list(EVOLUTION_PROMPTS.keys())
