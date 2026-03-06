#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Data Validators / 数据验证模块
==============================
提供数据质量验证功能

Functions:
    - validate_length: 长度验证
    - validate_special_chars: 特殊字符验证
    - validate_empty_lines: 空行验证
    - validate_duplicates: 重复检测
    - validate_language: 语言检测
    - QualityFilter: 质量过滤器类
"""

import re
from typing import Dict, List, Any, Optional, Set
from collections import Counter


def validate_length(
    text: str,
    min_length: int = 20,
    max_length: int = 2000
) -> bool:
    """
    验证文本长度 / Validate text length
    
    Args:
        text: 待验证文本
        min_length: 最小长度
        max_length: 最大长度
    
    Returns:
        True 如果长度在范围内，否则 False
    """
    return min_length <= len(text) <= max_length


def validate_special_chars(
    text: str,
    threshold: float = 0.3
) -> bool:
    """
    验证特殊字符比例 / Validate special character ratio
    
    Args:
        text: 待验证文本
        threshold: 特殊字符比例阈值
    
    Returns:
        True 如果特殊字符比例不超过阈值，否则 False
    """
    if not text:
        return False
    
    # 特殊字符定义：非字母数字、非空白、非中文、非标点
    special_pattern = r'[^\w\s\u4e00-\u9fff，。！？；：""''、·…—～《》【】（）()\-.,!?;:\'" ]'
    special_chars = len(re.findall(special_pattern, text))
    ratio = special_chars / len(text)
    
    return ratio <= threshold


def validate_empty_lines(
    text: str,
    threshold: float = 0.5
) -> bool:
    """
    验证空行比例 / Validate empty line ratio
    
    Args:
        text: 待验证文本
        threshold: 空行比例阈值
    
    Returns:
        True 如果空行比例不超过阈值，否则 False
    """
    if not text:
        return False
    
    lines = text.split('\n')
    if not lines:
        return True
    
    empty_lines = sum(1 for line in lines if not line.strip())
    ratio = empty_lines / len(lines)
    
    return ratio <= threshold


def validate_duplicates(
    text: str,
    seen_hashes: Set[str]
) -> bool:
    """
    验证是否重复 / Validate duplicates
    
    Args:
        text: 待验证文本
        seen_hashes: 已见过的文本哈希集合
    
    Returns:
        True 如果不重复，否则 False
    """
    import hashlib
    text_hash = hashlib.md5(text.encode('utf-8')).hexdigest()
    
    if text_hash in seen_hashes:
        return False
    
    seen_hashes.add(text_hash)
    return True


def validate_language(
    text: str,
    language: str = "zh"
) -> bool:
    """
    验证语言 / Validate language
    
    Args:
        text: 待验证文本
        language: 期望语言（"zh"=中文，"en"=英文，"auto"=自动）
    
    Returns:
        True 如果语言匹配，否则 False
    """
    if language == "auto":
        return True
    
    # 简单中文检测：检查是否包含中文字符
    if language == "zh":
        chinese_pattern = r'[\u4e00-\u9fff]'
        return bool(re.search(chinese_pattern, text))
    
    # 简单英文检测：检查是否主要是英文字母
    if language == "en":
        english_pattern = r'[a-zA-Z]'
        english_chars = len(re.findall(english_pattern, text))
        total_chars = len(re.sub(r'\s', '', text))
        return total_chars > 0 and (english_chars / total_chars) > 0.5
    
    return True


class QualityFilter:
    """
    质量过滤器 / Quality Filter
    =========================
    综合多个验证条件过滤数据
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化过滤器 / Initialize filter
        
        Args:
            config: 过滤配置字典
        """
        self.config = config or {}
        self.seen_hashes: Set[str] = set()
        
        # 从配置加载参数
        filtering = self.config.get('filtering', {})
        self.min_length = filtering.get('min_length', 20)
        self.max_length = filtering.get('max_length', 2000)
        self.remove_duplicates = filtering.get('remove_duplicates', True)
        self.remove_special_chars = filtering.get('remove_special_chars', True)
        self.special_chars_threshold = filtering.get('special_chars_threshold', 0.3)
        self.remove_empty_lines = filtering.get('remove_empty_lines', True)
        self.empty_lines_threshold = filtering.get('empty_lines_threshold', 0.5)
        self.language = filtering.get('language', 'zh')
    
    def filter(self, text: str) -> bool:
        """
        过滤单个文本 / Filter single text
        
        Args:
            text: 待过滤文本
        
        Returns:
            True 如果通过所有过滤条件，否则 False
        """
        if not text:
            return False
        
        # 长度验证
        if not validate_length(text, self.min_length, self.max_length):
            return False
        
        # 特殊字符验证
        if self.remove_special_chars:
            if not validate_special_chars(text, self.special_chars_threshold):
                return False
        
        # 空行验证
        if self.remove_empty_lines:
            if not validate_empty_lines(text, self.empty_lines_threshold):
                return False
        
        # 重复验证
        if self.remove_duplicates:
            if not validate_duplicates(text, self.seen_hashes):
                return False
        
        # 语言验证
        if not validate_language(text, self.language):
            return False
        
        return True
    
    def filter_batch(
        self,
        items: List[Dict[str, Any]],
        text_key: str = "prompt"
    ) -> List[Dict[str, Any]]:
        """
        批量过滤 / Filter batch
        
        Args:
            items: 待过滤项列表
            text_key: 文本字段名
        
        Returns:
            通过过滤的项列表
        """
        filtered = []
        
        for item in items:
            text = item.get(text_key, "")
            if self.filter(text):
                filtered.append(item)
        
        return filtered
    
    def reset(self) -> None:
        """
        重置过滤器（清空哈希集合）/ Reset filter
        """
        self.seen_hashes.clear()
