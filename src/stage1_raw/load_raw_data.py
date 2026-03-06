#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Stage 1: Raw Data Processing / 原始数据处理
===========================================
加载原始工单数据并进行预处理

输入：data/raw/work_orders.json
输出：data/stage1_raw/raw_prompts.jsonl

Usage / 使用方法:
    python src/stage1_raw/load_raw_data.py --config configs/stage1_raw_config.yaml
"""

import os
import sys
import yaml
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional
from tqdm import tqdm

# Add src to path / 添加 src 到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.data_io import load_work_orders, save_jsonl, ensure_dir
from utils.validators import QualityFilter
from utils.logging_utils import setup_logging, get_logger, log_statistics


def load_config(config_path: str) -> Dict[str, Any]:
    """
    加载配置文件 / Load configuration file

    Args:
        config_path: 配置文件路径

    Returns:
        配置字典
    """
    with open(config_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def sample_by_label(
    work_orders: List[Dict[str, Any]],
    per_label_samples: Any,
    random_sample: bool,
    seed: int,
    logger: logging.Logger
) -> List[Dict[str, Any]]:
    """
    Sample work orders by label / 按标签采样工单

    Args:
        work_orders: 工单列表
        per_label_samples: 每个标签的样本数（支持整数或字典）
            - 整数：所有标签使用相同的样本数
            - 字典：key 为标签名，value 为样本数
        random_sample: 是否随机抽样
        seed: 随机种子
        logger: 日志记录器

    Returns:
        采样后的工单列表
    """
    import random
    random.seed(seed)

    # 按标签分组
    label_groups: Dict[str, List[Dict[str, Any]]] = {}
    for wo in work_orders:
        label = wo.get('label', 'unknown')
        if label not in label_groups:
            label_groups[label] = []
        label_groups[label].append(wo)

    # 记录统计信息
    logger.info("Sampling by label / 按标签采样:")
    
    # 支持整数格式：所有标签使用相同样本数
    if isinstance(per_label_samples, int):
        num_samples_per_label = per_label_samples
        logger.info(f"Using uniform sample count: {num_samples_per_label} per label")
        
        sampled = []
        stats = {'total': 0, 'sampled': 0, 'insufficient': 0}

        for label, items in label_groups.items():
            stats['total'] += len(items)
            num_samples = num_samples_per_label

            if num_samples >= len(items):
                # 样本数足够，全部使用
                sampled.extend(items)
                stats['sampled'] += len(items)
                logger.info(f"  {label}: {len(items)} available, using all")
            else:
                # 样本数不足，进行抽样
                if random_sample:
                    sampled_items = random.sample(items, num_samples)
                    logger.info(f"  {label}: {len(items)} available, randomly sampling {num_samples}")
                else:
                    sampled_items = items[:num_samples]
                    logger.info(f"  {label}: {len(items)} available, taking first {num_samples}")
                sampled.extend(sampled_items)
                stats['sampled'] += num_samples
                stats['insufficient'] += 1

        logger.info(f"Total: {stats['total']} work orders, sampled {stats['sampled']}")
        if stats['insufficient'] > 0:
            logger.info(f"  Labels with insufficient data: {stats['insufficient']}")

        return sampled
    
    # 字典格式：不同标签使用不同样本数
    elif isinstance(per_label_samples, dict):
        sampled = []
        stats = {'total': 0, 'sampled': 0, 'insufficient': 0}

        for label, items in label_groups.items():
            stats['total'] += len(items)
            num_samples = per_label_samples.get(label, len(items))

            if num_samples >= len(items):
                # 样本数足够，全部使用
                sampled.extend(items)
                stats['sampled'] += len(items)
                logger.info(f"  {label}: {len(items)} available, using all")
            else:
                # 样本数不足，进行抽样
                if random_sample:
                    sampled_items = random.sample(items, num_samples)
                    logger.info(f"  {label}: {len(items)} available, randomly sampling {num_samples}")
                else:
                    sampled_items = items[:num_samples]
                    logger.info(f"  {label}: {len(items)} available, taking first {num_samples}")
                sampled.extend(sampled_items)
                stats['sampled'] += num_samples
                stats['insufficient'] += 1

        logger.info(f"Total: {stats['total']} work orders, sampled {stats['sampled']}")
        if stats['insufficient'] > 0:
            logger.info(f"  Labels with insufficient data: {stats['insufficient']}")

        return sampled
    
    else:
        logger.warning(f"Invalid per_label_samples type: {type(per_label_samples)}, using all data")
        return work_orders


def preprocess_text(text: str) -> str:
    """
    预处理文本 / Preprocess text
    
    Args:
        text: 原始文本
    
    Returns:
        预处理后的文本
    """
    if not text:
        return ""
    
    # 去除首尾空白
    text = text.strip()
    
    # 去除多余空行（连续空行替换为单个空行）
    import re
    text = re.sub(r'\n\s*\n', '\n\n', text)
    
    return text


def process_work_orders(
    work_orders: List[Dict[str, Any]],
    quality_filter: QualityFilter,
    logger: logging.Logger
) -> List[Dict[str, Any]]:
    """
    处理工单数据 / Process work orders
    
    Args:
        work_orders: 工单列表
        quality_filter: 质量过滤器
        logger: 日志记录器
    
    Returns:
        处理后的工单列表
    """
    processed = []
    stats = {
        'total': len(work_orders),
        'passed': 0,
        'failed_length': 0,
        'failed_special_chars': 0,
        'failed_empty_lines': 0,
        'failed_duplicates': 0,
        'failed_language': 0
    }
    
    logger.info(f"Processing {len(work_orders)} work orders...")
    
    with tqdm(total=len(work_orders), desc="Processing", unit="samples") as pbar:
        for idx, work_order in enumerate(work_orders):
            # 提取内容和标签
            content = work_order.get('content', '')
            label = work_order.get('label', '')
            
            # 预处理
            content = preprocess_text(content)
            
            # 质量过滤
            if not quality_filter.filter(content):
                # 统计失败原因
                if len(content) < quality_filter.min_length or len(content) > quality_filter.max_length:
                    stats['failed_length'] += 1
                elif quality_filter.remove_special_chars and not quality_filter.filter(content):
                    stats['failed_special_chars'] += 1
                elif quality_filter.remove_empty_lines and not quality_filter.filter(content):
                    stats['failed_empty_lines'] += 1
                elif quality_filter.remove_duplicates and content in [p.get('prompt', '') for p in processed]:
                    stats['failed_duplicates'] += 1
                else:
                    stats['failed_language'] += 1
                
                pbar.update(1)
                continue
            
            # 添加到处理结果
            processed_item = {
                'prompt': content,
                'label': label,
                'source': 'raw',
                'idx': idx
            }
            processed.append(processed_item)
            stats['passed'] += 1
            
            pbar.update(1)
    
    # 记录统计
    logger.info(f"Processing completed:")
    logger.info(f"  Total: {stats['total']}")
    logger.info(f"  Passed: {stats['passed']}")
    logger.info(f"  Failed (length): {stats['failed_length']}")
    logger.info(f"  Failed (special chars): {stats['failed_special_chars']}")
    logger.info(f"  Failed (empty lines): {stats['failed_empty_lines']}")
    logger.info(f"  Failed (duplicates): {stats['failed_duplicates']}")
    logger.info(f"  Failed (language): {stats['failed_language']}")
    
    return processed


def main():
    """主函数 / Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Stage 1: Raw Data Processing')
    parser.add_argument(
        '--config', '-c',
        type=str,
        default='configs/stage1_raw_config.yaml',
        help='Path to configuration file'
    )
    
    args = parser.parse_args()
    
    # 加载配置
    logger = logging.getLogger(__name__)
    config = load_config(args.config)
    stage1_config = config.get('stage1', {})
    
    # 设置日志
    logging_config = stage1_config.get('logging', {})
    setup_logging(
        log_file=logging_config.get('log_file', 'logs/stage1_raw/stage1.log'),
        level=logging_config.get('level', 'INFO')
    )
    
    logger.info("=" * 60)
    logger.info("Stage 1: Raw Data Processing / 原始数据处理")
    logger.info("=" * 60)
    
    # 提取配置参数
    input_file = stage1_config.get('input_file', 'data/raw/work_orders.json')
    base_output_file = stage1_config.get('output_file', 'data/stage1_raw/raw_prompts.jsonl')
    version = stage1_config.get('version', 'v1.0')
    logger.info(f"Version: {version} / 版本号：{version}")
    
    # 构建带版本号的输出文件路径
    output_path = Path(base_output_file)
    output_dir = output_path.parent / version
    output_file = str(output_dir / output_path.name)

    # 采样配置
    sample_mode = stage1_config.get('sample_mode', 'total')
    num_samples = stage1_config.get('num_samples')
    per_label_samples = stage1_config.get('per_label_samples')
    random_sample = stage1_config.get('random_sample', False)
    seed = stage1_config.get('seed', 42)

    filtering_config = stage1_config.get('filtering', {})

    # 确保输出目录存在（传入目录路径，不是文件路径）
    ensure_dir(str(output_dir))

    # 检查输入文件
    if not os.path.exists(input_file):
        logger.error(f"Input file not found: {input_file}")
        logger.error("Please place your work order data in data/raw/work_orders.json")
        sys.exit(1)

    # 加载工单数据（先加载全部，再根据模式采样）
    work_orders = load_work_orders(
        input_file,
        num_samples=None,  # 先加载全部
        random_sample=False,
        seed=seed
    )

    if not work_orders:
        logger.error("No work orders loaded!")
        sys.exit(1)

    # 根据采样模式进行采样
    if sample_mode == "per_label" and per_label_samples:
        logger.info(f"Using per-label sampling mode with {per_label_samples} labels configured")
        work_orders = sample_by_label(
            work_orders,
            per_label_samples,
            random_sample,
            seed,
            logger
        )
    elif sample_mode == "total" and num_samples and num_samples < len(work_orders):
        logger.info(f"Using total sampling mode: {num_samples} samples")
        if random_sample:
            import random
            random.seed(seed)
            work_orders = random.sample(work_orders, num_samples)
        else:
            work_orders = work_orders[:num_samples]
    else:
        logger.info(f"Using all {len(work_orders)} samples (no sampling)")
    
    # 初始化质量过滤器
    quality_filter = QualityFilter({'filtering': filtering_config})
    
    # 处理工单
    processed_data = process_work_orders(work_orders, quality_filter, logger)
    
    if not processed_data:
        logger.error("No data passed filtering!")
        sys.exit(1)
    
    # 保存结果
    save_jsonl(processed_data, output_file)
    
    # 打印统计
    print("\n" + "=" * 60)
    print("Stage 1 Processing Statistics / 阶段 1 处理统计")
    print("=" * 60)
    print(f"Input: {input_file}")
    print(f"Output: {output_file}")
    print(f"Total samples: {len(work_orders)}")
    print(f"Processed samples: {len(processed_data)}")
    print(f"Pass rate: {len(processed_data) / len(work_orders) * 100:.1f}%")
    print("=" * 60)
    
    # 标签分布
    label_counts = {}
    for item in processed_data:
        label = item.get('label', 'unknown')
        label_counts[label] = label_counts.get(label, 0) + 1
    
    print(f"\nLabel distribution / 标签分布:")
    for label, count in sorted(label_counts.items(), key=lambda x: -x[1])[:10]:
        print(f"  {label}: {count}")
    print("=" * 60)


if __name__ == "__main__":
    main()
