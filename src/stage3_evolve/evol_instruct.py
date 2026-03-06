#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Stage 3: Data Evolution / 数据演化
==================================
使用 Evol-Instruct 方法进行数据演化

输入：data/stage2_augmented/augmented_prompts.jsonl (或 stage1 的输出)
输出：data/stage3_evolved/evolved_prompts.jsonl

Usage / 使用方法:
    python src/stage3_evolve/evol_instruct.py --config configs/stage3_evolve_config.yaml
"""

import os
import sys
import yaml
import random
import logging
import time
from pathlib import Path
from typing import Dict, List, Any, Optional
from tqdm import tqdm

# Add src to path / 添加 src 到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.data_io import load_jsonl, save_jsonl, ensure_dir, StreamingSaver
from utils.validators import QualityFilter
from utils.logging_utils import setup_logging, get_logger, log_statistics
from utils.api_client import create_client_from_config, APIClient
from utils.prompts import build_evolution_prompt, build_validation_prompt, get_evolution_methods


def load_config(config_path: str) -> Dict[str, Any]:
    """加载配置文件 / Load configuration file"""
    with open(config_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def validate_evolved_content(
    original_label: str,
    evolved_content: str,
    client: APIClient,
    validation_config: Dict[str, Any],
    logger: logging.Logger
) -> bool:
    """
    Validate that evolved content still matches the original label
    验证进化后的内容仍然匹配原始标签
    
    Args:
        original_label: Original work order label / 原始工单标签
        evolved_content: Evolved work order content / 进化后的工单内容
        client: APIClient instance / APIClient 实例
        validation_config: Validation configuration / 验证配置
        logger: Logger instance / 日志记录器
    
    Returns:
        True if valid, False otherwise / 有效返回 True，否则 False
    """
    validation_prompt = build_validation_prompt(original_label, evolved_content)
    
    temp = validation_config.get('temperature', 0.1)
    max_tokens = validation_config.get('max_tokens', 10)
    
    try:
        result = client.chat(
            messages=[{"role": "user", "content": validation_prompt}],
            temperature=temp,
            max_tokens=max_tokens
        )
        
        if not result.success or result.content is None:
            logger.warning("Empty validation response, assuming valid")
            return True
        
        answer = result.content.strip()
        is_valid = "是" in answer or answer.lower() in ["是", "yes", "y"]
        
        if not is_valid:
            logger.debug(f"Validation failed: {answer}")
        
        return is_valid
        
    except Exception as e:
        logger.warning(f"Validation failed: {e}")
        return True  # Be permissive on validation errors


def evolve_work_order_batch(
    items: List[Dict[str, Any]],
    client: APIClient,
    methods: List[str],
    evolution_config: Dict[str, Any],
    validation_config: Dict[str, Any],
    logger: logging.Logger,
    batch_size: int = 10
) -> List[Optional[str]]:
    """
    Evolve multiple work orders using batch API calls
    使用批量 API 调用进化多个工单

    Args:
        items: List of {content, label} dicts / 包含内容和标签的字典列表
        client: APIClient instance / APIClient 实例
        methods: Available evolution methods / 可用进化方法列表
        evolution_config: Evolution configuration / 进化配置
        validation_config: Validation configuration / 验证配置
        logger: Logger instance / 日志记录器
        batch_size: Batch size for API calls / API 调用的批次大小

    Returns:
        List of evolved contents (None for failures) / 进化后的内容列表（失败为 None）
    """
    length_config = evolution_config.get('length', {})
    min_chars_base = length_config.get('min_chars', 80)
    max_chars_base = length_config.get('max_chars', 600)
    char_jitter = length_config.get('char_jitter', 20)

    temperature = evolution_config.get('temperature', 1.2)
    validate = validation_config.get('enabled', True)
    max_retries = validation_config.get('max_retries', 3)

    results = [None] * len(items)
    
    # Prepare prompts with randomization / 准备带随机化的提示
    prompts_data = []
    for idx, item in enumerate(items):
        content = item.get('prompt', '')
        label = item.get('label', '')
        
        if not content or not label:
            continue
            
        method = random.choice(methods)
        target_length = random.randint(min_chars_base, max_chars_base)
        target_length_min = max(min_chars_base, target_length - char_jitter)
        target_length_max = max_chars_base + char_jitter
        
        prompt = build_evolution_prompt(content, label, method, target_length_min, target_length_max)
        prompts_data.append({
            'idx': idx,
            'prompt': prompt,
            'label': label,
            'original_content': content
        })

    # Process in batches / 分批处理
    total_batches = (len(prompts_data) + batch_size - 1) // batch_size
    for i in range(0, len(prompts_data), batch_size):
        batch_data = prompts_data[i:i + batch_size]
        batch_prompts = [d['prompt'] for d in batch_data]
        batch_num = i // batch_size + 1
        batch_size_actual = len(batch_data)

        logger.info(f"[演化批次] {batch_num}/{total_batches}: 开始处理 {batch_size_actual} 条...")

        try:
            # Batch API call / 批量 API 调用
            responses = client.batch(
                batch_prompts,
                temperature=temperature,
                max_tokens=max_chars_base + 100
            )

            # Process responses / 处理响应
            success_count = 0
            for j, response in enumerate(responses):
                data_item = batch_data[j]
                orig_idx = data_item['idx']
                label = data_item['label']

                try:
                    evolved_content = response.content.strip()

                    # Clean up the response / 清理响应
                    if "改写后的工单" in evolved_content:
                        evolved_content = evolved_content.split("改写后的工单", 1)[-1].strip(":：").strip()

                    # Validate if requested / 如果请求则验证
                    if validate:
                        is_valid = validate_evolved_content(
                            label, evolved_content, client, validation_config, logger
                        )
                        if not is_valid:
                            logger.info(f"  ✗ 批次{batch_num} 第{j+1}条：验证失败 (标签不匹配)")
                            continue

                    results[orig_idx] = evolved_content
                    success_count += 1
                    logger.info(f"  ✓ 批次{batch_num} 第{j+1}/{batch_size_actual}条：演化成功 ({len(evolved_content)}字)")

                except Exception as e:
                    logger.warning(f"  ✗ 批次{batch_num} 第{j+1}条：处理失败 - {e}")

            logger.info(f"[演化批次] {batch_num}/{total_batches}: 完成，成功 {success_count}/{batch_size_actual} 条")

        except Exception as e:
            logger.warning(f"[演化批次] {batch_num}/{total_batches}: 批量处理失败 - {e}")
            # Mark all items in this batch as failed / 标记此批次中所有项目为失败
            for data_item in batch_data:
                orig_idx = data_item['idx']
                label = data_item['label']
                # Try single request with retry as fallback / 尝试单个请求作为回退
                for attempt in range(max_retries):
                    try:
                        result = client.chat(
                            messages=[{"role": "user", "content": data_item['prompt']}],
                            temperature=temperature,
                            max_tokens=max_chars_base + 100
                        )
                        if result.success and result.content:
                            evolved_content = result.content.strip()
                            if "改写后的工单" in evolved_content:
                                evolved_content = evolved_content.split("改写后的工单", 1)[-1].strip(":：").strip()
                            if not validate or validate_evolved_content(label, evolved_content, client, validation_config, logger):
                                results[orig_idx] = evolved_content
                                break
                    except Exception:
                        if attempt >= max_retries - 1:
                            logger.warning(f"All retries failed for sample {orig_idx}")
    
    return results


def evolve_work_order(
    content: str,
    label: str,
    client: APIClient,
    methods: List[str],
    evolution_config: Dict[str, Any],
    validation_config: Dict[str, Any],
    logger: logging.Logger
) -> Optional[str]:
    """
    Evolve a single work order content while keeping label unchanged
    进化单个工单内容，保持标签不变

    Args:
        content: Original work order content / 原始工单内容
        label: Work order label / 工单标签
        client: APIClient instance / APIClient 实例
        methods: Available evolution methods / 可用进化方法列表
        evolution_config: Evolution configuration / 进化配置
        validation_config: Validation configuration / 验证配置
        logger: Logger instance / 日志记录器

    Returns:
        Evolved content or None if failed / 进化后的内容或失败时返回 None
    """
    # Randomly select an evolution method / 随机选择进化方法
    method = random.choice(methods)

    # Sample target length dynamically / 动态采样目标长度
    length_config = evolution_config.get('length', {})
    min_chars = length_config.get('min_chars', 80)
    max_chars = length_config.get('max_chars', 600)
    char_jitter = length_config.get('char_jitter', 20)

    # Sample target length in range [min_chars, max_chars] ± jitter
    target_length = random.randint(min_chars, max_chars)
    target_length_min = max(min_chars, target_length - char_jitter)
    target_length_max = max_chars + char_jitter

    # Build prompt with length control / 构建带长度控制的提示
    prompt = build_evolution_prompt(content, label, method, target_length_min, target_length_max)

    # Get evolution parameters / 获取进化参数
    temperature = evolution_config.get('temperature', 1.2)
    # Dynamic max_tokens: target_length + 100 / 动态 max_tokens
    max_tokens = target_length + 100
    num_rounds = evolution_config.get('num_rounds', 1)

    # Get validation parameters / 获取验证参数
    validate = validation_config.get('enabled', True)
    max_retries = validation_config.get('max_retries', 3)

    current_content = content

    for round_idx in range(num_rounds):
        for attempt in range(max_retries):
            try:
                # Send request / 发送请求
                result = client.chat(
                    messages=[{"role": "user", "content": prompt}],
                    temperature=temperature,
                    max_tokens=max_tokens
                )

                if not result.success or result.content is None:
                    logger.warning(f"Empty content in response (attempt {attempt+1}/{max_retries})")
                    if attempt < max_retries - 1:
                        time.sleep(0.1 * (2 ** attempt))
                        continue
                    else:
                        return None

                evolved_content = result.content.strip()

                # Clean up the response / 清理响应
                if "改写后的工单" in evolved_content:
                    evolved_content = evolved_content.split("改写后的工单", 1)[-1].strip(":：").strip()

                # Validate if requested / 如果请求则验证
                if validate:
                    is_valid = validate_evolved_content(
                        label, evolved_content, client, validation_config, logger
                    )
                    if not is_valid:
                        logger.warning(f"Validation failed for sample, retrying... (attempt {attempt+1}/{max_retries})")
                        if attempt < max_retries - 1:
                            time.sleep(0.1 * (2 ** attempt))
                            continue

                # Update content for next round / 更新内容用于下一轮
                current_content = evolved_content

                # Break on success / 成功则跳出
                break

            except Exception as e:
                logger.warning(f"Evolution failed (attempt {attempt+1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    time.sleep(0.1 * (2 ** attempt))
                else:
                    return None

    return current_content


def evolve_dataset(
    input_data: List[Dict[str, Any]],
    client: APIClient,
    config: Dict[str, Any],
    quality_filter: QualityFilter,
    logger: logging.Logger,
    output_file: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Evolve entire dataset using batch API calls / 使用批量 API 调用进化整个数据集

    Args:
        input_data: Input data list / 输入数据列表
        client: APIClient instance / APIClient 实例
        config: Configuration dict / 配置字典
        quality_filter: Quality filter / 质量过滤器
        logger: Logger instance / 日志记录器
        output_file: Output file path for streaming save / 流式保存的输出文件路径

    Returns:
        List of evolved work orders / 进化后的工单列表
    """
    stage3 = config.get('stage3', {})
    evolution_config = stage3.get('evolution', {})
    validation_config = stage3.get('validation', {})
    methods_config = stage3.get('methods', {})

    # Get enabled methods / 获取启用的方法
    enabled_methods = methods_config.get('enabled_methods', get_evolution_methods())
    batch_size = evolution_config.get('batch_size', 10)

    evolved_data = []
    stats = {
        'total': len(input_data),
        'success': 0,
        'failed': 0,
        'validated': 0
    }

    logger.info(f"Starting evolution for {len(input_data)} samples...")
    logger.info(f"Enabled methods: {enabled_methods}")
    logger.info(f"Validation enabled: {validation_config.get('enabled', True)}")
    logger.info(f"Batch size: {batch_size}")

    # 使用流式保存器
    use_streaming = output_file is not None
    stream_saver = StreamingSaver(output_file) if use_streaming else None

    try:
        with tqdm(total=len(input_data), desc="Evolving", unit="samples") as pbar:
            # Process in batches / 分批处理
            for i in range(0, len(input_data), batch_size):
                batch_items = input_data[i:i + batch_size]

                # Evolve batch / 进化批次
                evolved_contents = evolve_work_order_batch(
                    batch_items,
                    client,
                    enabled_methods,
                    evolution_config,
                    validation_config,
                    logger,
                    batch_size=batch_size
                )

                # Process results / 处理结果
                batch_data = []
                for idx, item in enumerate(batch_items):
                    prompt = item.get('prompt', '')
                    label = item.get('label', '')
                    evolved_content = evolved_contents[idx] if idx < len(evolved_contents) else None

                    if not prompt or not label:
                        stats['failed'] += 1
                        pbar.update(1)
                        continue

                    if evolved_content:
                        # Quality filter / 质量过滤
                        if quality_filter.filter(evolved_content):
                            data_item = {
                                'prompt': evolved_content,
                                'label': label,
                                'source': 'evolved',
                                'parent_idx': i + idx,
                                'original_prompt': prompt
                            }
                            batch_data.append(data_item)
                            evolved_data.append(data_item)
                            stats['success'] += 1

                            if validation_config.get('enabled', True):
                                stats['validated'] += 1
                        else:
                            stats['failed'] += 1
                            logger.debug(f"Failed quality filter: {evolved_content[:50]}...")
                    else:
                        stats['failed'] += 1

                    pbar.update(1)

                # 每个 batch 处理完后异步保存
                if use_streaming and stream_saver and batch_data:
                    stream_saver.save(batch_data, blocking=False)

                # Log progress / 记录进度
                if (i + len(batch_items)) % 50 == 0 or i + len(batch_items) == len(input_data):
                    if use_streaming and stream_saver:
                        save_stats = stream_saver.get_stats()
                        logger.info(f"Progress: {i + len(batch_items)}/{len(input_data)} | "
                                   f"Success: {stats['success']} | "
                                   f"Failed: {stats['failed']} | "
                                   f"Saved: {save_stats['total_saved']}")
                    else:
                        logger.info(f"Progress: {i + len(batch_items)}/{len(input_data)} | "
                                   f"Success: {stats['success']} | "
                                   f"Failed: {stats['failed']}")

        logger.info(f"Evolution completed:")
        logger.info(f"  Total: {stats['total']}")
        logger.info(f"  Success: {stats['success']}")
        logger.info(f"  Failed: {stats['failed']}")
        logger.info(f"  Validated: {stats['validated']}")

    finally:
        # 确保所有数据都保存到磁盘
        if stream_saver:
            stream_saver.flush(timeout=300)

    return evolved_data


def main():
    """主函数 / Main function"""
    import argparse

    parser = argparse.ArgumentParser(description='Stage 3: Data Evolution')
    parser.add_argument(
        '--config', '-c',
        type=str,
        default='configs/stage3_evolve_config.yaml',
        help='Path to configuration file'
    )
    parser.add_argument(
        '--api-config',
        type=str,
        default='configs/api_base.yaml',
        help='Path to API configuration file'
    )

    args = parser.parse_args()

    # 加载配置
    logger = logging.getLogger(__name__)
    config = load_config(args.config)
    stage3 = config.get('stage3', {})

    # 检查是否启用
    if not stage3.get('enabled', True):
        print("Stage 3 is disabled in configuration, skipping...")
        sys.exit(0)

    # 设置日志
    logging_config = stage3.get('logging', {})
    setup_logging(
        log_file=logging_config.get('log_file', 'logs/stage3_evolve/stage3.log'),
        level=logging_config.get('level', 'INFO')
    )

    logger.info("=" * 60)
    logger.info("Stage 3: Data Evolution / 数据演化")
    logger.info("=" * 60)

    # 提取配置参数
    version = stage3.get('version', 'v1.0')
    base_input_file = stage3.get('input_file', 'data/stage2_augmented/augmented_prompts.jsonl')
    base_input_fallback = stage3.get('input_file_fallback', 'data/stage1_raw/raw_prompts.jsonl')
    base_output_file = stage3.get('output_file', 'data/stage3_evolved/evolved_prompts.jsonl')

    # 构建带版本号的输入文件路径（优先查找版本目录）
    def find_input_file(base_file: str, file_type: str) -> str:
        """查找输入文件，优先使用带版本号的路径"""
        input_path = Path(base_file)
        versioned_input_file = str(input_path.parent / version / input_path.name)
        if os.path.exists(versioned_input_file):
            logger.info(f"Found versioned {file_type} input file: {versioned_input_file}")
            return versioned_input_file
        elif os.path.exists(base_file):
            logger.info(f"Using base {file_type} input file: {base_file}")
            return base_file
        else:
            return None

    # 尝试查找主输入文件（Stage 2 输出）
    input_file_to_use = find_input_file(base_input_file, "Stage 2")
    
    # 如果主输入文件不存在，尝试回退到 Stage 1
    if input_file_to_use is None:
        logger.warning(f"Stage 2 output not found: {base_input_file}")
        input_file_to_use = find_input_file(base_input_fallback, "Stage 1")
        if input_file_to_use is None:
            logger.error(f"Fallback input file not found: {base_input_fallback}")
            logger.error("Please run Stage 1 (and optionally Stage 2) first")
            sys.exit(1)

    # 构建带版本号的输出基础目录
    output_path = Path(base_output_file)
    output_base_dir = output_path.parent / version

    num_samples = stage3.get('num_samples')
    random_sample = stage3.get('random_sample', False)
    seed = stage3.get('seed', 42)
    filtering_config = stage3.get('filtering', {})
    evolution_config = stage3.get('evolution', {})
    num_rounds = evolution_config.get('num_rounds', 1)

    logger.info(f"Version: {version} / 版本号：{version}")
    logger.info(f"Output base directory with version: {output_base_dir}")

    # 确保输出基础目录存在
    ensure_dir(str(output_base_dir))

    # 加载输入数据
    input_data = load_jsonl(input_file_to_use)

    if not input_data:
        logger.error("No input data loaded!")
        sys.exit(1)

    # 抽样
    if num_samples and num_samples < len(input_data):
        if random_sample:
            logger.info(f"Randomly sampling {num_samples} samples with seed={seed}")
            random.seed(seed)
            input_data = random.sample(input_data, num_samples)
        else:
            logger.info(f"Taking first {num_samples} samples (sequential)")
            input_data = input_data[:num_samples]

    # 初始化 API 客户端
    client = create_client_from_config(args.api_config)

    # 初始化过滤器
    quality_filter = QualityFilter({'filtering': filtering_config})

    # 多轮演化，每轮保存到独立目录
    current_data = input_data
    round_files = []

    for round_idx in range(1, num_rounds + 1):
        logger.info(f"\n{'=' * 60}")
        logger.info(f"Starting Evolution Round {round_idx}/{num_rounds} / 开始第 {round_idx}/{num_rounds} 轮演化")
        logger.info(f"{'=' * 60}")

        # 构建本轮输出文件路径（带版本号）
        # 如果 base_output_file 是 "data/stage3_evolved/evolved_prompts.jsonl"
        # version 是 "v1.0"，则 round_output_file 为 "data/stage3_evolved/v1.0/round1/evolved_prompts.jsonl"
        round_output_dir = output_base_dir / f"round{round_idx}"
        round_output_file = str(round_output_dir / output_path.name)
        ensure_dir(str(round_output_dir))
        round_files.append(round_output_file)

        # 进化数据（使用流式保存）
        evolved_data = evolve_dataset(current_data, client, config, quality_filter, logger, round_output_file)

        if not evolved_data:
            logger.warning(f"No data passed filtering after evolution round {round_idx}")
            # 流式保存器已处理空文件情况
            # Continue with next round using current data
            continue

        # 打印统计
        print(f"\n{'=' * 60}")
        print(f"Round {round_idx}/{num_rounds} Evolution Statistics / 第 {round_idx}/{num_rounds} 轮演化统计")
        print(f"{'=' * 60}")
        print(f"Input samples: {len(current_data)}")
        print(f"Output samples: {len(evolved_data)}")
        print(f"Success rate: {len(evolved_data) / len(current_data) * 100:.1f}%")
        print(f"Output file: {round_output_file}")
        print(f"{'=' * 60}")

        # 标签分布
        label_counts = {}
        for item in evolved_data:
            label = item.get('label', 'unknown')
            label_counts[label] = label_counts.get(label, 0) + 1

        print(f"\nLabel distribution / 标签分布:")
        for label, count in sorted(label_counts.items(), key=lambda x: -x[1])[:10]:
            print(f"  {label}: {count}")

        # 更新 current_data 为本轮输出，用于下一轮演化
        current_data = evolved_data

    # 如果有多轮，保存合并的最终结果
    if num_rounds > 1:
        final_output_file = str(output_base_dir / "evolved_prompts_all_rounds.jsonl")
        all_rounds_data = []
        for round_file in round_files:
            round_data = load_jsonl(round_file)
            all_rounds_data.extend(round_data)
        save_jsonl(all_rounds_data, final_output_file)
        logger.info(f"All rounds completed. Merged output saved to: {final_output_file}")
        print(f"\n{'=' * 60}")
        print(f"All {num_rounds} rounds completed!")
        print(f"Total merged output: {len(all_rounds_data)} samples")
        print(f"Merged output file: {final_output_file}")
        print(f"{'=' * 60}")
    else:
        logger.info(f"Evolution completed. Output saved to: {round_files[0] if round_files else base_output_file}")


if __name__ == "__main__":
    main()
