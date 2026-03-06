#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Logging Utilities / 日志工具模块
================================
提供统一的日志配置和进度显示功能

Functions:
    - setup_logging: 配置日志系统
    - get_logger: 获取日志记录器
    - setup_progress: 配置进度条显示
"""

import logging
import sys
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime


def setup_logging(
    log_file: Optional[str] = None,
    level: str = "INFO",
    format_str: Optional[str] = None,
    console_output: bool = True
) -> None:
    """
    配置日志系统 / Setup logging configuration
    
    Args:
        log_file: 日志文件路径（None 表示只输出到控制台）
        level: 日志级别（DEBUG, INFO, WARNING, ERROR, CRITICAL）
        format_str: 日志格式字符串（None 使用默认格式）
        console_output: 是否输出到控制台
    """
    # 默认日志格式
    if format_str is None:
        format_str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # 创建日志目录
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
    
    # 配置根日志记录器
    handlers = []
    
    # 控制台处理器
    if console_output:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(getattr(logging, level.upper()))
        console_handler.setFormatter(logging.Formatter(format_str))
        handlers.append(console_handler)
    
    # 文件处理器
    if log_file:
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(getattr(logging, level.upper()))
        file_handler.setFormatter(logging.Formatter(format_str))
        handlers.append(file_handler)
    
    # 配置根记录器
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format=format_str,
        handlers=handlers,
        force=True  # 覆盖现有配置
    )


def get_logger(name: str) -> logging.Logger:
    """
    获取日志记录器 / Get logger instance
    
    Args:
        name: 记录器名称（通常是模块名）
    
    Returns:
        日志记录器实例
    """
    return logging.getLogger(name)


def setup_progress(
    total: int,
    desc: str = "Processing",
    unit: str = "it",
    disable: bool = False
) -> Any:
    """
    配置进度条 / Setup progress bar
    
    Args:
        total: 总迭代次数
        desc: 进度条描述
        unit: 单位（"it" 表示迭代，"samples" 表示样本）
        disable: 是否禁用进度条
    
    Returns:
        tqdm 进度条对象
    """
    try:
        from tqdm import tqdm
        return tqdm(
            total=total,
            desc=desc,
            unit=unit,
            disable=disable,
            file=sys.stdout
        )
    except ImportError:
        # 如果没有安装 tqdm，返回一个简单的计数器
        print(f"{desc}: 0/{total}")
        return None


def update_progress(progress: Any, n: int = 1, postfix: Optional[Dict] = None) -> None:
    """
    更新进度条 / Update progress bar
    
    Args:
        progress: tqdm 进度条对象
        n: 更新的步数
        postfix: 附加信息字典（显示在进度条后面）
    """
    if progress is not None:
        progress.update(n)
        if postfix:
            progress.set_postfix(postfix)


def log_statistics(
    logger: logging.Logger,
    stats: Dict[str, Any],
    title: str = "Statistics"
) -> None:
    """
    记录统计信息 / Log statistics
    
    Args:
        logger: 日志记录器
        stats: 统计信息字典
        title: 统计信息标题
    """
    logger.info("=" * 60)
    logger.info(f"{title}")
    logger.info("=" * 60)
    for key, value in stats.items():
        logger.info(f"  {key}: {value}")
    logger.info("=" * 60)


def get_timestamp() -> str:
    """
    获取当前时间戳字符串 / Get current timestamp string
    
    Returns:
        格式化的时间戳字符串（YYYYMMDD_HHMMSS）
    """
    return datetime.now().strftime("%Y%m%d_%H%M%S")
