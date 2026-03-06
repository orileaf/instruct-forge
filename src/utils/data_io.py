#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Data I/O Utilities / 数据读写工具模块
====================================
提供数据加载和保存功能

Functions:
    - load_jsonl: 加载 JSONL 文件
    - save_jsonl: 保存 JSONL 文件
    - load_json: 加载 JSON 文件
    - save_json: 保存 JSON 文件
    - load_work_orders: 加载工单数据
    - ensure_dir: 确保目录存在
    - StreamingSaver: 流式保存器（支持异步保存）
"""

import json
import logging
import threading
import queue
from pathlib import Path
from typing import Dict, List, Optional, Any, Iterator
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger(__name__)


def load_jsonl(file_path: str, encoding: str = 'utf-8') -> List[Dict[str, Any]]:
    """
    加载 JSONL 文件（每行一个 JSON 对象）/ Load JSONL file
    
    Args:
        file_path: JSONL 文件路径
        encoding: 文件编码
    
    Returns:
        字典列表
    
    Raises:
        FileNotFoundError: 文件不存在
    """
    file_path = Path(file_path)
    if not file_path.exists():
        raise FileNotFoundError(f"JSONL file not found: {file_path}")
    
    data = []
    with open(file_path, 'r', encoding=encoding) as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                data.append(json.loads(line))
            except json.JSONDecodeError as e:
                logger.warning(f"Invalid JSON at line {line_num}: {e}")
    
    logger.info(f"Loaded {len(data)} records from {file_path}")
    return data


def save_jsonl(
    data: List[Dict[str, Any]],
    file_path: str,
    encoding: str = 'utf-8',
    ensure_ascii: bool = False,
    append: bool = False
) -> int:
    """
    保存数据到 JSONL 文件 / Save data to JSONL file
    
    Args:
        data: 字典列表
        file_path: 输出文件路径
        encoding: 文件编码
        ensure_ascii: 是否转义非 ASCII 字符
        append: 是否追加到现有文件
    
    Returns:
        写入的记录数
    """
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    
    mode = 'a' if append else 'w'
    count = 0
    
    with open(file_path, mode, encoding=encoding) as f:
        for item in data:
            f.write(json.dumps(item, ensure_ascii=ensure_ascii) + '\n')
            count += 1
    
    logger.info(f"Saved {count} records to {file_path}")
    return count


def iter_jsonl(file_path: str, encoding: str = 'utf-8') -> Iterator[Dict[str, Any]]:
    """
    惰性迭代 JSONL 文件 / Iterate over JSONL file lazily
    
    Args:
        file_path: JSONL 文件路径
        encoding: 文件编码
    
    Yields:
        每行的字典
    """
    file_path = Path(file_path)
    if not file_path.exists():
        raise FileNotFoundError(f"JSONL file not found: {file_path}")
    
    with open(file_path, 'r', encoding=encoding) as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError as e:
                logger.warning(f"Invalid JSON at line {line_num}: {e}")


def load_json(file_path: str, encoding: str = 'utf-8') -> Any:
    """
    加载 JSON 文件 / Load JSON file
    
    Args:
        file_path: JSON 文件路径
        encoding: 文件编码
    
    Returns:
        解析后的 JSON 数据（dict、list 等）
    
    Raises:
        FileNotFoundError: 文件不存在
    """
    file_path = Path(file_path)
    if not file_path.exists():
        raise FileNotFoundError(f"JSON file not found: {file_path}")
    
    with open(file_path, 'r', encoding=encoding) as f:
        return json.load(f)


def save_json(
    data: Any,
    file_path: str,
    encoding: str = 'utf-8',
    ensure_ascii: bool = False,
    indent: int = 2
) -> None:
    """
    保存数据到 JSON 文件 / Save data to JSON file
    
    Args:
        data: 待保存数据
        file_path: 输出文件路径
        encoding: 文件编码
        ensure_ascii: 是否转义非 ASCII 字符
        indent: JSON 缩进
    """
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(file_path, 'w', encoding=encoding) as f:
        json.dump(data, f, ensure_ascii=ensure_ascii, indent=indent)
    
    logger.info(f"Saved JSON to {file_path}")


def load_work_orders(
    input_file: str,
    num_samples: Optional[int] = None,
    random_sample: bool = False,
    seed: int = 42
) -> List[Dict[str, Any]]:
    """
    从 JSON 文件加载工单数据（支持特殊格式）/ Load work orders from JSON file
    
    Args:
        input_file: 输入 JSON 文件路径
        num_samples: 加载样本数（None 表示全部）
        random_sample: 是否随机抽样
        seed: 随机种子
    
    Returns:
        工单列表
    """
    import random
    
    logger.info(f"Loading work orders from {input_file}...")
    
    work_orders = []
    
    # 检查文件扩展名
    file_path = Path(input_file)
    if file_path.suffix == '.jsonl':
        # JSONL 格式
        with open(input_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    item = json.loads(line)
                    if 'content' in item and 'label' in item:
                        work_orders.append(item)
                except json.JSONDecodeError:
                    continue
    else:
        # JSON 格式（可能带括号）
        with open(input_file, 'r', encoding='utf-8') as f:
            content = f.read().strip()
            
            # 尝试直接解析
            try:
                data = json.loads(content)
                if isinstance(data, list):
                    work_orders = [
                        item for item in data
                        if isinstance(item, dict) and 'content' in item and 'label' in item
                    ]
                elif isinstance(data, dict) and 'data' in data:
                    # 嵌套格式
                    data = data['data']
                    work_orders = [
                        item for item in data
                        if isinstance(item, dict) and 'content' in item and 'label' in item
                    ]
            except json.JSONDecodeError:
                # 如果直接解析失败，尝试逐行解析（带括号的格式）
                logger.warning("Direct JSON parse failed, trying line-by-line parsing")
                f.seek(0)
                
                # 跳过开括号
                first_line = f.readline().strip()
                if first_line != '[':
                    f.seek(0)
                
                current_item = None
                for line in f:
                    line = line.strip()
                    if line == ']' or line == '':
                        break
                    
                    if line.startswith('{'):
                        current_item = line
                    elif line.startswith('}'):
                        if current_item:
                            current_item += line
                            try:
                                item = json.loads(current_item.rstrip(','))
                                if 'content' in item and 'label' in item:
                                    work_orders.append(item)
                            except json.JSONDecodeError:
                                pass
                            current_item = None
                    elif current_item:
                        current_item += line
    
    logger.info(f"Loaded {len(work_orders)} work orders from file")
    
    # 抽样
    if num_samples and num_samples < len(work_orders):
        if random_sample:
            logger.info(f"Randomly sampling {num_samples} samples with seed={seed}")
            random.seed(seed)
            work_orders = random.sample(work_orders, num_samples)
        else:
            logger.info(f"Taking first {num_samples} samples (sequential)")
            work_orders = work_orders[:num_samples]
    elif num_samples and num_samples >= len(work_orders):
        logger.info(f"Requested {num_samples} samples but only {len(work_orders)} available, using all")
    
    logger.info(f"Final sample size: {len(work_orders)}")
    return work_orders


def ensure_dir(directory: str) -> Path:
    """
    确保目录存在，不存在则创建 / Ensure directory exists
    
    Args:
        directory: 目录路径
    
    Returns:
        目录的 Path 对象
    """
    path = Path(directory)
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_file_size(file_path: str) -> int:
    """
    获取文件大小（字节）/ Get file size in bytes
    
    Args:
        file_path: 文件路径
    
    Returns:
        文件大小
    """
    return Path(file_path).stat().st_size


def count_lines(file_path: str, encoding: str = 'utf-8') -> int:
    """
    统计文件行数 / Count lines in file

    Args:
        file_path: 文件路径
        encoding: 文件编码

    Returns:
        行数
    """
    file_path = Path(file_path)
    if not file_path.exists():
        return 0

    with open(file_path, 'r', encoding=encoding) as f:
        return sum(1 for _ in f)


class StreamingSaver:
    """
    Streaming Saver with Async Support
    流式保存器（支持异步保存）
    
    特点：
    - 每个 batch 结束后异步保存，不阻塞主流程
    - 使用队列管理待保存数据
    - 使用独立线程进行文件写入
    - 支持追加模式，适合分批保存大数据集
    """

    def __init__(
        self,
        file_path: str,
        encoding: str = 'utf-8',
        ensure_ascii: bool = False,
        max_queue_size: int = 1000,
        num_workers: int = 1,
        clear_on_init: bool = True
    ):
        """
        初始化流式保存器

        Args:
            file_path: 输出文件路径
            encoding: 文件编码
            ensure_ascii: 是否转义非 ASCII 字符
            max_queue_size: 队列最大大小（超过则阻塞）
            num_workers: 保存线程数
            clear_on_init: 初始化时是否清空文件
        """
        self.file_path = Path(file_path)
        self.encoding = encoding
        self.ensure_ascii = ensure_ascii
        self.queue: queue.Queue = queue.Queue(maxsize=max_queue_size)
        self.executor = ThreadPoolExecutor(max_workers=num_workers)
        self._lock = threading.Lock()
        self._total_saved = 0
        self._initialized = False

        # 确保输出目录存在
        self.file_path.parent.mkdir(parents=True, exist_ok=True)

        # 清空或创建文件
        if clear_on_init or not self.file_path.exists():
            with open(self.file_path, 'w', encoding=encoding) as f:
                pass

    def _save_batch(self, batch: List[Dict[str, Any]]) -> int:
        """
        保存一个 batch 到文件 / Save a batch to file

        Args:
            batch: 待保存的数据列表

        Returns:
            保存的记录数
        """
        count = 0
        with self._lock:
            with open(self.file_path, 'a', encoding=self.encoding) as f:
                for item in batch:
                    f.write(json.dumps(item, ensure_ascii=self.ensure_ascii) + '\n')
                    count += 1
            self._total_saved += count

        logger.debug(f"Saved {count} records to {self.file_path} (total: {self._total_saved})")
        return count

    def save(self, batch: List[Dict[str, Any]], blocking: bool = True) -> bool:
        """
        异步保存一个 batch / Save a batch asynchronously

        Args:
            batch: 待保存的数据列表
            blocking: 是否阻塞等待队列有空间

        Returns:
            是否成功提交到队列
        """
        if not batch:
            return False

        try:
            # 将 batch 提交到队列，由后台线程保存
            self.queue.put(batch, block=blocking)
            self.executor.submit(self._worker_save)
            return True
        except queue.Full:
            logger.warning(f"Save queue is full, skipping batch of {len(batch)} records")
            return False

    def _worker_save(self):
        """
        工作线程：从队列取出数据并保存 / Worker thread: fetch from queue and save
        """
        try:
            # 非阻塞获取，避免重复保存
            batch = self.queue.get_nowait()
            self._save_batch(batch)
            self.queue.task_done()
        except queue.Empty:
            pass

    def flush(self, timeout: Optional[float] = None) -> int:
        """
        等待所有待保存数据完成 / Wait for all pending saves to complete

        Args:
            timeout: 超时时间（秒），None 表示无限等待

        Returns:
            总共保存的记录数
        """
        logger.info(f"Flushing {self.queue.qsize()} batches to disk...")
        self.queue.join()
        self.executor.shutdown(wait=True)
        logger.info(f"Flush completed. Total saved: {self._total_saved}")
        return self._total_saved

    def __enter__(self):
        """Context manager entry / 上下文管理器入口"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit / 上下文管理器退出"""
        self.flush(timeout=60)
        return False

    def get_stats(self) -> Dict[str, Any]:
        """
        获取保存统计信息 / Get save statistics

        Returns:
            包含统计信息的字典
        """
        return {
            'total_saved': self._total_saved,
            'queue_size': self.queue.qsize(),
            'file_path': str(self.file_path)
        }
