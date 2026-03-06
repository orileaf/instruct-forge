#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Stage 2: Data Augmentation / 数据增强
=====================================
基于叙事特征剖面的数据增强

输入：data/stage1_raw/raw_prompts.jsonl
输出：data/stage2_augmented/augmented_prompts.jsonl

Usage / 使用方法:
    python src/stage2_augment/data_augmenter.py --config configs/stage2_augment_config.yaml
"""

import os
import sys
import yaml
import random
import logging
import re
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from tqdm import tqdm

# Add src to path / 添加 src 到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.data_io import load_jsonl, save_jsonl, ensure_dir, StreamingSaver
from utils.validators import QualityFilter
from utils.logging_utils import setup_logging, get_logger
from utils.api_client import create_client_from_config, APIClient


def load_config(config_path: str) -> Dict[str, Any]:
    """加载配置文件 / Load configuration file"""
    with open(config_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


class DataAugmenter:
    """
    Data Augmentation with Narrative Profiles
    基于叙事特征剖面的数据增强器
    """

    def __init__(self, client: APIClient, config: Dict[str, Any]):
        """
        初始化数据增强器

        Args:
            client: API 客户端
            config: 配置字典
        """
        self.client = client
        self.config = config

        # 提取配置
        stage2 = config.get('stage2', {})
        profiles = stage2.get('profiles', {})
        length = stage2.get('length', {})

        # 叙事特征维度
        self.emotion_intensity = profiles.get('emotion_intensity', [
            "第一人称，语气平静，偏叙述事实，很少情绪化词语",
            "第一人称，略显不满，但整体克制",
            "第一人称，明显愤怒或焦虑，使用情绪化表达",
        ])
        self.cognitive_accuracy = profiles.get('cognitive_accuracy', [
            "对政策和流程理解基本准确，能举出适用法律或政策",
            "对部分流程存在模糊或误解",
            "明显误解政策或规则，但自认为正确",
        ])
        self.demand_type = profiles.get('demand_type', [
            "提出明确具体的处理诉求",
            "诉求模糊，只是希望有人管",
            "几乎不提出诉求，只是情绪宣泄",
        ])
        self.blame_intensity = profiles.get('blame_intensity', [
            "不点名指责，只描述问题",
            "隐含指责某个单位或工作人员",
            "明确指责某部门或人员不作为或乱作为",
        ])
        self.publicness = profiles.get('publicness', [
            "完全私人问题，不涉及他人",
            "可能影响少数相关人",
            "涉及群体或普遍现象",
        ])

        # 长度控制
        self.min_chars = length.get('min_chars', 40)
        self.max_chars = length.get('max_chars', 400)
        self.char_jitter = length.get('char_jitter', 10)

        # 生成参数
        self.generations_per_sample = stage2.get('generations_per_sample', 5)
        self.temperature = stage2.get('temperature', 1.2)
        self.batch_size = stage2.get('batch_size', 10)

    def _sample_profile(self) -> Dict[str, str]:
        """Sample a narrative profile / 采样叙事剖面"""
        return {
            "情绪强度": random.choice(self.emotion_intensity),
            "认知准确性": random.choice(self.cognitive_accuracy),
            "诉求类型": random.choice(self.demand_type),
            "指责强度": random.choice(self.blame_intensity),
            "公共性程度": random.choice(self.publicness),
        }

    def _profile_to_text(self, profile: Dict[str, str]) -> str:
        """Convert profile to text description / 将剖面转换为文本描述"""
        return "叙事风格需同时满足以下特征：\n" + "\n".join(
            f"-- {k}：{v}" for k, v in profile.items()
        )

    def _sample_length(self) -> Tuple[int, int]:
        """Sample target length / 采样目标长度"""
        min_c = random.randint(self.min_chars, self.max_chars)
        return min_c, min_c + self.char_jitter

    def _build_prompt(self, original_text: str, label: str,
                      narrative_mode: str, min_chars: int, max_chars: int) -> str:
        """Build augmentation prompt / 构建增强提示"""
        short_orig = original_text[:200] + "..." if len(original_text) > 200 else original_text

        return f"""你是一名政务服务热线接线员，请根据原始工单生成一条高度逼真的新工单：

【任务说明】
- 核心问题本质：{label}
- {narrative_mode}
- 严格按照叙事风格使用"市民"或"我"等叙事视角
- 不要仿照原始工单格式、视角
- 替换所有可变实体：地点、人名、时间、政策、部门、金额、生活场景等
- 长度严格控制在 {min_chars}–{max_chars} 字符之间

【原始工单】
{short_orig}

【新工单】
"""

    def _clean_text(self, text: str) -> str:
        """Clean generated text / 清理生成文本"""
        if not text:
            return ""

        # Remove prefixes like "【新工单】" or "新工单："
        text = re.sub(r"^(【新工单】 | 新工单 [:：]?)\s*", "", text)
        return text.strip().strip('" ""')

    def augment(self, text: str, label: str, num_samples: int = 1) -> List[str]:
        """
        Augment a single sample using batch API calls / 使用批量 API 调用增强单个样本

        Args:
            text: 原始文本
            label: 标签
            num_samples: 生成样本数

        Returns:
            增强后的文本列表
        """
        results = []
        prompts = []

        # Generate all prompts first / 先生成所有提示
        for _ in range(num_samples):
            profile = self._sample_profile()
            narrative_mode = self._profile_to_text(profile)
            min_chars, max_chars = self._sample_length()
            prompt = self._build_prompt(text, label, narrative_mode, min_chars, max_chars)
            prompts.append(prompt)

        # Process in batches / 分批处理
        total_batches = (len(prompts) + self.batch_size - 1) // self.batch_size
        for i in range(0, len(prompts), self.batch_size):
            batch_prompts = prompts[i:i + self.batch_size]
            batch_num = i // self.batch_size + 1
            batch_size_actual = len(batch_prompts)

            logger.info(f"[样本 {label[:10]}] 批次 {batch_num}/{total_batches}: 开始处理 {batch_size_actual} 条...")

            try:
                # Batch API call / 批量 API 调用
                responses = self.client.batch(
                    batch_prompts,
                    temperature=self.temperature,
                    max_tokens=500
                )

                # Extract and clean results / 提取并清理结果
                success_count = 0
                for j, response in enumerate(responses):
                    try:
                        generated_text = self._clean_text(response.content)
                        if generated_text:
                            results.append(generated_text)
                            success_count += 1
                            logger.info(f"  ✓ 批次{batch_num} 第{j+1}/{batch_size_actual}条：生成成功 ({len(generated_text)}字)")
                    except Exception as e:
                        logger.warning(f"  ✗ 批次{batch_num} 第{j+1}条：提取失败 - {e}")

                logger.info(f"[样本 {label[:10]}] 批次 {batch_num}/{total_batches}: 完成，成功 {success_count}/{batch_size_actual} 条")

            except Exception as e:
                logger.warning(f"[样本 {label[:10]}] 批次 {batch_num}/{total_batches}: 批量处理失败 - {e}")

        return results


def augment_dataset(
    input_data: List[Dict[str, Any]],
    augmenter: DataAugmenter,
    quality_filter: QualityFilter,
    config: Dict[str, Any],
    logger: logging.Logger
) -> List[Dict[str, Any]]:
    """
    Augment entire dataset / 增强整个数据集

    Args:
        input_data: 输入数据列表
        augmenter: 数据增强器
        quality_filter: 质量过滤器
        config: 配置字典
        logger: 日志记录器

    Returns:
        增强后的数据列表
    """
    augmented_data = []
    stats = {
        'total': len(input_data),
        'generated': 0,
        'passed': 0,
        'failed': 0
    }

    stage2 = config.get('stage2', {})
    generations_per_sample = stage2.get('generations_per_sample', 5)

    logger.info(f"Starting data augmentation for {len(input_data)} samples...")
    logger.info(f"Generating {generations_per_sample} variants per sample")

    # 使用流式保存器
    output_file = stage2.get('output_file', 'data/stage2_augmented/augmented_prompts.jsonl')
    output_path = Path(output_file)
    version = stage2.get('version', 'v1.0')
    output_dir = output_path.parent / version
    ensure_dir(str(output_dir))
    output_file_with_version = str(output_dir / output_path.name)

    with StreamingSaver(output_file_with_version) as stream_saver:
        with tqdm(total=len(input_data), desc="Augmenting", unit="samples") as pbar:
            for idx, item in enumerate(input_data):
                prompt = item.get('prompt', '')
                label = item.get('label', '')

                if not prompt or not label:
                    pbar.update(1)
                    continue

                # Augment / 增强
                augmented_texts = augmenter.augment(prompt, label, generations_per_sample)
                stats['generated'] += len(augmented_texts)

                # Filter and save / 过滤并保存
                batch_data = []
                for aug_text in augmented_texts:
                    if quality_filter.filter(aug_text):
                        batch_data.append({
                            'prompt': aug_text,
                            'label': label,
                            'source': 'augmented',
                            'parent_idx': idx
                        })
                        stats['passed'] += 1
                    else:
                        stats['failed'] += 1

                # 每个样本处理完后异步保存 batch
                if batch_data:
                    stream_saver.save(batch_data, blocking=False)
                    augmented_data.extend(batch_data)

                pbar.update(1)

                # Log progress / 记录进度
                if (idx + 1) % 50 == 0:
                    save_stats = stream_saver.get_stats()
                    logger.info(f"Progress: {idx+1}/{len(input_data)} | "
                               f"Generated: {stats['generated']} | "
                               f"Passed: {stats['passed']} | "
                               f"Failed: {stats['failed']} | "
                               f"Saved: {save_stats['total_saved']}")

    logger.info(f"Augmentation completed:")
    logger.info(f"  Input samples: {stats['total']}")
    logger.info(f"  Generated: {stats['generated']}")
    logger.info(f"  Passed filter: {stats['passed']}")
    logger.info(f"  Failed filter: {stats['failed']}")

    return augmented_data


def main():
    """主函数 / Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Stage 2: Data Augmentation')
    parser.add_argument(
        '--config', '-c',
        type=str,
        default='configs/stage2_augment_config.yaml',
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
    stage2 = config.get('stage2', {})
    
    # 检查是否启用
    if not stage2.get('enabled', True):
        print("Stage 2 is disabled in configuration, skipping...")
        sys.exit(0)
    
    # 设置日志
    logging_config = stage2.get('logging', {})
    setup_logging(
        log_file=logging_config.get('log_file', 'logs/stage2_augment/stage2.log'),
        level=logging_config.get('level', 'INFO')
    )
    
    logger.info("=" * 60)
    logger.info("Stage 2: Data Augmentation / 数据增强")
    logger.info("=" * 60)

    # 提取配置参数
    version = stage2.get('version', 'v1.0')
    base_input_file = stage2.get('input_file', 'data/stage1_raw/raw_prompts.jsonl')
    base_output_file = stage2.get('output_file', 'data/stage2_augmented/augmented_prompts.jsonl')
    filtering_config = stage2.get('filtering', {})

    # 构建带版本号的输入文件路径（优先查找版本目录）
    input_path = Path(base_input_file)
    versioned_input_file = str(input_path.parent / version / input_path.name)
    if os.path.exists(versioned_input_file):
        input_file = versioned_input_file
        logger.info(f"Found versioned input file: {input_file}")
    else:
        input_file = base_input_file
        logger.info(f"Using base input file: {input_file}")

    # 构建带版本号的输出文件路径
    output_path = Path(base_output_file)
    output_dir = output_path.parent / version
    output_file = str(output_dir / output_path.name)

    logger.info(f"Version: {version} / 版本号：{version}")
    logger.info(f"Output directory with version: {output_dir}")

    # 确保输出目录存在（传入目录路径，不是文件路径）
    ensure_dir(str(output_dir))
    
    # 检查输入文件
    if not os.path.exists(input_file):
        logger.error(f"Input file not found: {input_file}")
        logger.error("Please run Stage 1 first: python src/stage1_raw/load_raw_data.py")
        sys.exit(1)
    
    # 加载输入数据
    input_data = load_jsonl(input_file)
    
    if not input_data:
        logger.error("No input data loaded!")
        sys.exit(1)
    
    # 初始化 API 客户端
    client = create_client_from_config(args.api_config)
    
    # 初始化增强器
    augmenter = DataAugmenter(client, config)
    
    # 初始化过滤器
    quality_filter = QualityFilter({'filtering': filtering_config})
    
    # 增强数据
    augmented_data = augment_dataset(input_data, augmenter, quality_filter, config, logger)

    if not augmented_data:
        logger.warning("No data passed filtering after augmentation")
        # 即使没有数据也保存空文件（流式保存器已处理）
        sys.exit(0)

    # 打印统计
    print("\n" + "=" * 60)
    print("Stage 2 Augmentation Statistics / 阶段 2 增强统计")
    print("=" * 60)
    print(f"Input: {input_file}")
    print(f"Output: {output_file}")
    print(f"Input samples: {len(input_data)}")
    print(f"Output samples: {len(augmented_data)}")
    print(f"Augmentation factor: {len(augmented_data) / len(input_data):.1f}x")
    print("=" * 60)
    
    # 标签分布
    label_counts = {}
    for item in augmented_data:
        label = item.get('label', 'unknown')
        label_counts[label] = label_counts.get(label, 0) + 1
    
    print(f"\nLabel distribution / 标签分布:")
    for label, count in sorted(label_counts.items(), key=lambda x: -x[1])[:10]:
        print(f"  {label}: {count}")
    print("=" * 60)


if __name__ == "__main__":
    main()
