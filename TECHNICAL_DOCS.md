# 数据生成技术文档

**版本**: v1.0  
**最后更新**: 2026-03-05  
**目标读者**: 技术团队成员（开发者和有技术基础的用户）

---

## 目录

1. [项目概述](#1-项目概述)
2. [设计原则](#2-设计原则)
3. [架构](#3-架构)
4. [三阶段流水线](#4-三阶段流水线)
5. [配置系统](#5-配置系统)
6. [模块详解](#6-模块详解)
7. [使用指南](#7-使用指南)
8. [数据格式规范](#8-数据格式规范)
9. [故障排除](#9-故障排除)
10. [最佳实践](#10-最佳实践)

---

## 1. 项目概述

### 1.1 目的

本项目是一个**三阶段数据生成流水线**，用于将原始工单数据逐步处理为适合蒸馏训练的高质量数据集。通过预处理、增强和演化三个阶段，系统性地提升数据的多样性、复杂度和质量。

### 1.2 核心特性

| 特性 | 描述 |
|---------------|-------------------|
| **三阶段流水线** | 原始→增强→演化，清晰分离，可独立控制 |
| **开关控制** | 每个阶段可通过配置启用/禁用 |
| **后台运行** | 所有任务支持后台执行，带 PID 管理 |
| **实时监控** | 随时通过统一命令查看状态和日志 |
| **配置集中化** | 所有参数在 YAML 文件中，脚本中无硬编码值 |
| **版本控制** | 所有输出包含版本目录（v{major}.{minor}） |
| **详细文档** | 每个参数都有注释说明 |

### 1.3 数据流

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         数据生成流水线                                   │
└─────────────────────────────────────────────────────────────────────────┘

data/raw/work_orders.json
         │
         ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  阶段 1：原始数据处理                                                     │
│  - 加载和清洗原始工单数据                                                │
│  - 长度过滤、去重、语言过滤                                              │
│  输出：data/stage1_raw/v{version}/raw_prompts.jsonl                     │
└─────────────────────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  阶段 2：数据增强                                                         │
│  - 使用叙事特征剖面生成多样化变体                                        │
│  - 维度：情绪、认知、诉求、指责、公共性                                  │
│  输出：data/stage2_augmented/v{version}/augmented_prompts.jsonl         │
└─────────────────────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  阶段 3：数据演化                                                         │
│  - 使用 Evol-Instruct 方法增加复杂度                                     │
│  - 方法：添加约束、深化、具体化等                                        │
│  输出：data/stage3_evolved/v{version}/evolved_prompts.jsonl             │
└─────────────────────────────────────────────────────────────────────────┘
         │
         ▼
distillation/data/processed/ → 训练
```

---

## 2. 设计原则

### 2.1 配置管理

**重要**:

| 原则 | 描述 |
|----------------|-------------------|
| **无 CLI 参数** | bash 脚本中不使用 `--arg=value` 参数 |
| **YAML 集中化** | 所有参数在 YAML 配置文件中 |
| **仅环境变量** | 仅使用环境变量（CUDA_VISIBLE_DEVICES、端口等） |
| **简单执行** | 用户只需运行 `./xxx.sh` |
| **参数注释** | 每个参数都有注释说明其作用 |

### 2.2 版本控制

**格式**: `data/stageX_{name}/v{major}.{minor}/`

**示例**:
```
data/stage1_raw/v1.0/raw_prompts.jsonl
data/stage2_augmented/v1.0/augmented_prompts.jsonl
data/stage3_evolved/v1.0/round1/evolved_prompts.jsonl
```

**规则**:
- 重大修改时递增版本号
- 配置键：每个 stage 配置中的 `version`

### 2.3 代码风格

| 指南 | 描述 |
|----------------|-------------------|
| **多注释** | 详细的行内注释 |
| **可复用函数** | 模块化、可复用的工具函数 |
| **脚手架** | 结构良好的项目布局 |
| **预留接口** | 可扩展的接口设计 |
| **不硬编码** | 不要硬编码所有内容 |

---

## 3. 架构

### 3.1 项目结构

```
data_generation/
├── README.md                        # 项目概述
├── requirements.txt                 # Python 依赖
│
├── configs/                         # 配置文件
│   ├── api_base.yaml                # API 连接设置
│   ├── stage1_raw_config.yaml       # 阶段 1 参数
│   ├── stage2_augment_config.yaml   # 阶段 2 参数
│   └── stage3_evolve_config.yaml    # 阶段 3 参数
│
├── src/                             # 源代码
│   ├── utils/                       # 通用工具库
│   │   ├── __init__.py              # 模块导出
│   │   ├── api_client.py            # API 客户端（含重试）
│   │   ├── data_io.py               # 数据读写操作
│   │   ├── logging_utils.py         # 日志配置
│   │   ├── prompts.py               # 提示词模板
│   │   └── validators.py            # 数据验证
│   │
│   ├── stage1_raw/                  # 阶段 1 实现
│   │   ├── __init__.py
│   │   └── load_raw_data.py         # 原始数据处理
│   │
│   ├── stage2_augment/              # 阶段 2 实现
│   │   ├── __init__.py
│   │   └── data_augmenter.py        # 叙事剖面增强
│   │
│   └── stage3_evolve/               # 阶段 3 实现
│       ├── __init__.py
│       └── evol_instruct.py         # Evol-Instruct 演化
│
├── scripts/                         # Shell 脚本
│   ├── run_stage1_raw.sh            # 阶段 1 运行器
│   ├── run_stage2_augment.sh        # 阶段 2 运行器
│   ├── run_stage3_evolve.sh         # 阶段 3 运行器
│   └── run_full_pipeline.sh         # 完整流程运行器
│
├── data/                            # 数据目录
│   ├── raw/                         # 原始输入
│   │   └── work_orders.json         # 放置工单数据
│   ├── stage1_raw/                  # 阶段 1 输出
│   ├── stage2_augmented/            # 阶段 2 输出
│   └── stage3_evolved/              # 阶段 3 输出
│
└── logs/                            # 日志目录
    ├── pipeline/                    # 流水线日志
    ├── stage1_raw/                  # 阶段 1 日志
    ├── stage2_augment/              # 阶段 2 日志
    └── stage3_evolve/               # 阶段 3 日志
```

### 3.2 模块依赖关系

```
┌─────────────────────────────────────────────────────────────────────────┐
│                              模块依赖关系                                │
└─────────────────────────────────────────────────────────────────────────┘

                    ┌─────────────────────┐
                    │   api_base.yaml     │
                    │   (API 配置)         │
                    └──────────┬──────────┘
                               │
                    ┌──────────▼──────────┐
                    │   utils/api_client  │
                    │   - APIClient       │
                    │   - retry logic     │
                    └──────────┬──────────┘
                               │
        ┌──────────────────────┼──────────────────────┐
        │                      │                      │
┌───────▼────────┐    ┌───────▼────────┐    ┌───────▼────────┐
│  stage1_raw/   │    │ stage2_augment/│    │ stage3_evolve/ │
│ load_raw_data  │    │data_augmenter  │    │ evol_instruct  │
└───────┬────────┘    └───────┬────────┘    └───────┬────────┘
        │                     │                     │
        └─────────────────────┼─────────────────────┘
                              │
                    ┌─────────▼──────────┐
                    │   utils/*          │
                    │   - data_io        │
                    │   - validators     │
                    │   - logging_utils  │
                    │   - prompts        │
                    └────────────────────┘
```

---

## 4. 三阶段流水线

### 4.1 阶段 1：原始数据处理

**目的**: 加载和清洗原始工单数据

**输入**: `data/raw/work_orders.json`

**输出**: `data/stage1_raw/v{version}/raw_prompts.jsonl`

**操作**:

| 操作 | 描述 | 配置参数 |
|----------------|-------------------|---------------------------|
| 长度过滤 | 去除太短/太长的工单 | `filtering.min_length`, `filtering.max_length` |
| 特殊字符移除 | 去除过多特殊字符 | `filtering.remove_special_chars`, `filtering.special_chars_threshold` |
| 去重 | 去除重复内容 | `filtering.remove_duplicates` |
| 空行移除 | 去除过多空行 | `filtering.remove_empty_lines`, `filtering.empty_lines_threshold` |
| 语言过滤 | 按语言过滤（中文） | `filtering.language` |

**采样模式**:

| 模式 | 配置 | 描述 |
|-----------|--------------|-------------------|
| **总数** | `sample_mode: "total"` + `num_samples: N` | 采样 N 条总记录 |
| **按标签** | `sample_mode: "per_label"` + `per_label_samples: {...}` | 每个标签采样 N 条 |

**关键代码位置**: `src/stage1_raw/load_raw_data.py`

### 4.2 阶段 2：数据增强

**目的**: 使用叙事特征剖面生成多样化变体

**输入**: `data/stage1_raw/v{version}/raw_prompts.jsonl`

**输出**: `data/stage2_augmented/v{version}/augmented_prompts.jsonl`

**增强维度**:

| 维度 | 选项 | 描述 |
|----------------|---------------|-------------------|
| **情绪强度** | 平静叙述、略显不满、愤怒焦虑 | 平静、略显不满、愤怒/焦虑 |
| **认知准确性** | 理解准确、模糊误解、明显误解 | 准确、模糊/误解、明显误解 |
| **诉求类型** | 明确诉求、模糊诉求、情绪宣泄 | 明确、模糊、情绪宣泄 |
| **指责强度** | 不点名、隐含指责、明确指责 | 不点名、隐含指责、明确指责 |
| **公共性** | 私人问题、影响他人、群体现象 | 私人、影响他人、群体现象 |

**关键特性**:

- **批量 API 调用**: 并行处理多个样本
- **流式保存**: 每批后异步保存到磁盘
- **质量过滤**: 过滤生成的内容
- **开关控制**: 可通过配置禁用

**关键代码位置**: `src/stage2_augment/data_augmenter.py`

### 4.3 阶段 3：数据演化

**目的**: 使用 Evol-Instruct 方法增加复杂度

**输入**: 阶段 2 输出（或阶段 1 输出）

**输出**: `data/stage3_evolved/v{version}/evolved_prompts.jsonl`

**演化方法**:

| 方法 | 描述 |
|-------------|-------------------|
| **add_constraints** | 添加时间、地点、金额约束 |
| **deepening** | 深化问题深度和广度 |
| **concretizing** | 替换为具体细节 |
| **increase_reasoning** | 增加推理步骤 |
| **complicate_input** | 添加多个相关方、事件 |

**动态长度控制**:

```python
# 在区间内随机采样目标长度
target_length = random.randint(min_chars, max_chars)
target_length_min = max(min_chars, target_length - char_jitter)
target_length_max = max_chars + char_jitter

# 动态调整 max_tokens
max_tokens = target_length + 100
```

**多轮演化**:

- 每轮保存到：`v{version}/round{N}/`
- 最终合并输出：`v{version}/evolved_prompts_all_rounds.jsonl`
- 配置键：`evolution.num_rounds`

**验证**:

- 可选的演化后验证
- 可禁用以加快速度：`validation.enabled: false`
- 配置键：`validation.enabled`, `validation.max_retries`

**关键代码位置**: `src/stage3_evolve/evol_instruct.py`

---

## 5. 配置系统

### 5.1 配置文件

| 文件 | 目的 | 关键参数 |
|-----------|---------------|-------------------------|
| **api_base.yaml** | API 连接设置 | `api.base_url`, `api.model`, `api.timeout`, `concurrency.retry_times` |
| **stage1_raw_config.yaml** | 阶段 1 参数 | `version`, `sample_mode`, `filtering.*` |
| **stage2_augment_config.yaml** | 阶段 2 参数 | `enabled`, `generations_per_sample`, `profiles.*` |
| **stage3_evolve_config.yaml** | 阶段 3 参数 | `enabled`, `methods.enabled_methods`, `evolution.num_rounds` |

### 5.2 API 配置 (`api_base.yaml`)

**重要**: 保持精简 - 仅 API 连接设置

```yaml
api:
  base_url: "http://10.250.2.25:8004/v1"    # API 服务器地址
  api_key: "sk-no-key-needed"               # API 密钥
  model: "qwen3-235b"                       # 模型名称
  timeout: 180                              # 请求超时（秒）
  disable_reasoning: true                   # 禁用思考模式

concurrency:
  retry_times: 3                            # 失败后重试次数
  retry_delay: 0.1                          # 基础重试延迟（秒）
```

**注意**: 生成参数（temperature, top_p, max_tokens）在各阶段配置中

### 5.3 阶段 1 配置 (`stage1_raw_config.yaml`)

```yaml
stage1:
  version: "v1.0"                           # 数据版本

  input_file: "data/raw/output.json"        # 输入文件
  output_file: "data/stage1_raw/raw_prompts.jsonl"  # 输出文件

  sample_mode: "per_label"                  # 采样模式："total" 或 "per_label"
  num_samples: null                         # 总样本数（当 sample_mode: "total"）
  per_label_samples: 30                     # 每标签样本数（当 sample_mode: "per_label"）
  random_sample: true                       # 随机抽样
  seed: 42                                  # 随机种子

  filtering:
    min_length: 5                           # 最小长度
    max_length: 2000                        # 最大长度
    remove_duplicates: true                 # 去重
    remove_special_chars: true              # 去除特殊字符
    special_chars_threshold: 0.3            # 特殊字符阈值
    remove_empty_lines: true                # 去除空行
    empty_lines_threshold: 0.5              # 空行阈值
    language: "zh"                          # 语言过滤
```

### 5.4 阶段 2 配置 (`stage2_augment_config.yaml`)

```yaml
stage2:
  version: "v1.0"
  enabled: false                            # 启用开关

  input_file: "data/stage1_raw/raw_prompts.jsonl"
  output_file: "data/stage2_augmented/augmented_prompts.jsonl"

  generations_per_sample: 5                 # 每样本变体数
  temperature: 0.8                          # 采样温度
  batch_size: 50                            # API 调用批次大小

  profiles:                                 # 叙事特征剖面
    emotion_intensity: [...]                # 情绪选项
    cognitive_accuracy: [...]               # 认知选项
    demand_type: [...]                      # 诉求选项
    blame_intensity: [...]                  # 指责选项
    publicness: [...]                       # 公共性选项

  length:
    min_chars: 20                           # 最小字符数
    max_chars: 512                          # 最大字符数
    char_jitter: 10                         # 长度抖动

  filtering:                                # 质量过滤
    min_length: 5
    max_length: 2000
    remove_duplicates: true
    remove_special_chars: true
    special_chars_threshold: 0.3
```

### 5.5 阶段 3 配置 (`stage3_evolve_config.yaml`)

```yaml
stage3:
  version: "v1.0"
  enabled: true                             # 启用开关

  input_file: "data/stage2_augmented/augmented_prompts.jsonl"
  input_file_fallback: "data/stage1_raw/raw_prompts.jsonl"  # 备选输入
  output_file: "data/stage3_evolved/evolved_prompts.jsonl"

  num_samples: null                         # 处理样本数
  random_sample: false
  seed: 42

  methods:
    enabled_methods:                        # 启用的演化方法
      - add_constraints
      - deepening
      - concretizing
      - increase_reasoning
      - complicate_input

  evolution:
    length:
      min_chars: 10
      max_chars: 512
      char_jitter: 10
    temperature: 1
    max_tokens: 1024                        # 会被动态调整
    num_rounds: 1                           # 演化轮数
    generations_per_sample: 1
    batch_size: 20

  validation:
    enabled: false                          # 启用验证
    max_retries: 3                          # 验证失败后最大重试次数
    temperature: 0.1
    max_tokens: 10

  filtering:                                # 质量过滤
    min_length: 10
    max_length: 2000
    remove_duplicates: true
    remove_special_chars: true
    special_chars_threshold: 0.3
```

---

## 6. 模块详解

### 6.1 工具模块

#### 6.1.1 API 客户端 (`utils/api_client.py`)

**目的**: 统一 API 客户端，含重试逻辑

**关键类**:

| 类 | 描述 |
|----------|-------------------|
| **APIClient** | 主 API 客户端，含重试、批量支持 |
| **APIResponse** | 响应包装器，含内容提取 |

**关键方法**:

```python
class APIClient:
    def chat(self, messages, temperature, max_tokens) -> APIResponse:
        """单次聊天完成，含重试"""

    def chat_simple(self, prompt, temperature, max_tokens) -> Optional[str]:
        """简单聊天接口"""

    def batch(self, prompts, temperature, max_tokens) -> List[Any]:
        """批量聊天完成"""
```

**重试逻辑**:

- 指数退避：`delay * (2 ^ attempt)`
- 第一次重试：0.1 秒，第二次：0.2 秒，第三次：0.4 秒

#### 6.1.2 数据 I/O (`utils/data_io.py`)

**目的**: 数据加载和保存工具

**关键函数**:

| 函数 | 描述 |
|---------------|-------------------|
| `load_jsonl(file_path)` | 加载 JSONL 文件 |
| `save_jsonl(data, file_path)` | 保存到 JSONL 文件 |
| `load_work_orders(input_file, ...)` | 加载工单数据，含采样 |
| `ensure_dir(directory)` | 确保目录存在 |
| `StreamingSaver` | 异步流式保存器 |

**流式保存器特性**:

- 每批后异步保存
- 基于队列的管理
- 线程安全的文件写入

#### 6.1.3 日志工具 (`utils/logging_utils.py`)

**目的**: 统一日志配置

**关键函数**:

| 函数 | 描述 |
|---------------|-------------------|
| `setup_logging(log_file, level, ...)` | 配置日志系统 |
| `get_logger(name)` | 获取日志记录器 |
| `setup_progress(total, desc, ...)` | 配置进度条 |
| `log_statistics(logger, stats, title)` | 记录统计信息 |

#### 6.1.4 验证器 (`utils/validators.py`)

**目的**: 数据质量验证

**关键函数**:

| 函数 | 描述 |
|---------------|-------------------|
| `validate_length(text, min_length, max_length)` | 验证文本长度 |
| `validate_special_chars(text, threshold)` | 验证特殊字符比例 |
| `validate_empty_lines(text, threshold)` | 验证空行比例 |
| `validate_duplicates(text, seen_hashes)` | 检查重复 |
| `validate_language(text, language)` | 验证语言 |

**质量过滤器类**:

```python
class QualityFilter:
    def __init__(self, config):
        """使用过滤配置初始化"""

    def filter(self, text) -> bool:
        """过滤单个文本"""

    def filter_batch(items, text_key) -> List[Dict]:
        """批量过滤"""
```

#### 6.1.5 提示词 (`utils/prompts.py`)

**目的**: 演化提示词模板

**关键模板**:

| 模板 | 目的 |
|---------------|---------------|
| `EVOLUTION_PROMPTS` | 演化方法模板字典 |
| `build_evolution_prompt(content, label, method, ...)` | 构建演化提示 |
| `build_validation_prompt(label, content)` | 构建验证提示 |

### 6.2 阶段模块

#### 6.2.1 阶段 1: `src/stage1_raw/load_raw_data.py`

**主流程**:

```
1. 加载配置
2. 加载工单数据
3. 应用采样（总数或按标签）
4. 预处理文本
5. 应用质量过滤
6. 保存到版本化输出
```

**关键函数**:

```python
def sample_by_label(work_orders, per_label_samples, ...) -> List[Dict]:
    """按标签采样工单"""

def preprocess_text(text) -> str:
    """预处理文本"""

def process_work_orders(work_orders, quality_filter, logger) -> List[Dict]:
    """处理工单数据"""
```

#### 6.2.2 阶段 2: `src/stage2_augment/data_augmenter.py`

**主流程**:

```
1. 加载配置并检查是否启用
2. 加载阶段 1 输出
3. 初始化 API 客户端和数据增强器
4. 对每个样本：
   a. 采样叙事剖面
   b. 构建增强提示
   c. 批量 API 调用
   d. 清理和过滤结果
   e. 异步保存到磁盘
5. 记录统计信息
```

**数据增强器类**:

```python
class DataAugmenter:
    def _sample_profile() -> Dict[str, str]:
        """采样叙事剖面"""

    def _build_prompt(original_text, label, narrative_mode, ...) -> str:
        """构建增强提示"""

    def augment(text, label, num_samples) -> List[str]:
        """使用批量 API 调用增强"""
```

#### 6.2.3 阶段 3: `src/stage3_evolve/evol_instruct.py`

**主流程**:

```
1. 加载配置并检查是否启用
2. 查找输入文件（阶段 2 或回退到阶段 1）
3. 对每轮演化：
   a. 创建轮次输出目录
   b. 对每批：
      - 采样演化方法
      - 动态采样目标长度
      - 构建演化提示
      - 批量 API 调用
      - 验证（如果启用）
      - 质量过滤
      - 异步保存
   c. 保存轮次统计
4. 合并所有轮次（如果 num_rounds > 1）
```

**关键函数**:

```python
def validate_evolved_content(original_label, evolved_content, client, ...) -> bool:
    """验证进化后内容匹配标签"""

def evolve_work_order_batch(items, client, methods, ...) -> List[Optional[str]]:
    """使用批量 API 进化多个工单"""

def evolve_dataset(input_data, client, config, ...) -> List[Dict]:
    """进化整个数据集"""
```

---

## 7. 使用指南

### 7.1 安装

```bash
cd data_generation
pip install -r requirements.txt
```

**依赖**:

| 包 | 目的 |
|------------|---------------|
| `requests` | HTTP 请求 |
| `openai` | OpenAI SDK (langchain-openai) |
| `pyyaml` | YAML 配置解析 |
| `tqdm` | 进度条显示 |
| `numpy`, `pandas` | 可选数据处理 |

### 7.2 快速开始

#### 方案 A：运行完整流程（推荐）

```bash
# 前台
bash scripts/run_full_pipeline.sh

# 后台
bash scripts/run_full_pipeline.sh --bg

# 查看状态
bash scripts/run_full_pipeline.sh --status

# 查看日志
bash scripts/run_full_pipeline.sh --logs

# 停止所有
bash scripts/run_full_pipeline.sh --stop
```

#### 方案 B：分阶段运行

```bash
# 阶段 1：原始数据处理
bash scripts/run_stage1_raw.sh

# 阶段 2：数据增强
bash scripts/run_stage2_augment.sh

# 阶段 3：数据演化
bash scripts/run_stage3_evolve.sh
```

### 7.3 脚本命令

**通用命令格式**:

```bash
# 前台
bash scripts/run_stageX_*.sh

# 后台
bash scripts/run_stageX_*.sh --bg

# 状态
bash scripts/run_stageX_*.sh --status

# 日志
bash scripts/run_stageX_*.sh --logs

# 停止
bash scripts/run_stageX_*.sh --stop

# 帮助
bash scripts/run_stageX_*.sh --help
```

### 7.4 配置工作流

**步骤 1：配置 API**

编辑 `configs/api_base.yaml`:

```yaml
api:
  base_url: "http://your-api-server/v1"
  model: "your-model-name"
  timeout: 180
```

**步骤 2：配置阶段 1**

编辑 `configs/stage1_raw_config.yaml`:

```yaml
stage1:
  version: "v1.0"
  input_file: "data/raw/your_work_orders.json"
  sample_mode: "per_label"
  per_label_samples: 30
```

**步骤 3：配置阶段 2（可选）**

编辑 `configs/stage2_augment_config.yaml`:

```yaml
stage2:
  enabled: true  # 或 false 跳过
  generations_per_sample: 5
  temperature: 0.8
```

**步骤 4：配置阶段 3**

编辑 `configs/stage3_evolve_config.yaml`:

```yaml
stage3:
  enabled: true
  validation:
    enabled: false  # 禁用以加快速度
  evolution:
    num_rounds: 1
```

---

## 8. 数据格式规范

### 8.1 输入格式

**原始工单 (`data/raw/work_orders.json`)**:

```json
[
    {
        "content": "市民来电：西青区赛达大道大卷子工业园东侧...",
        "label": "劳动合同纠纷"
    },
    {
        "content": "市民反映小区垃圾堆积，无人清理...",
        "label": "环境卫生"
    }
]
```

**支持的格式**:

- JSON 数组，包含 `content` 和 `label` 字段
- JSONL 格式（每行一个 JSON 对象）

### 8.2 输出格式

#### 阶段 1 输出

**文件**: `data/stage1_raw/v{version}/raw_prompts.jsonl`

```jsonl
{"prompt": "市民来电：西青区赛达大道大卷子工业园东侧...", "label": "劳动合同纠纷", "source": "raw", "idx": 0}
{"prompt": "市民反映小区垃圾堆积，无人清理...", "label": "环境卫生", "source": "raw", "idx": 1}
```

**字段**:

| 字段 | 类型 | 描述 |
|------------|-----------|-------------------|
| `prompt` | string | 清洗后的工单内容 |
| `label` | string | 工单标签 |
| `source` | string | 始终为 "raw" |
| `idx` | integer | 原始索引 |

#### 阶段 2 输出

**文件**: `data/stage2_augmented/v{version}/augmented_prompts.jsonl`

```jsonl
{"prompt": "我是张三，在西青区赛达大道大卷子工业园东侧的孩子王华北物流基地工作...", "label": "劳动合同纠纷", "source": "augmented", "parent_idx": 0}
```

**字段**:

| 字段 | 类型 | 描述 |
|------------|-----------|-------------------|
| `prompt` | string | 增强后的内容 |
| `label` | string | 工单标签 |
| `source` | string | 始终为 "augmented" |
| `parent_idx` | integer | 阶段 1 中的父样本索引 |

#### 阶段 3 输出

**文件**: `data/stage3_evolved/v{version}/round{N}/evolved_prompts.jsonl`

```jsonl
{"prompt": "市民张三于 2024 年 9 月 19 日至 21 日期间，在西青区赛达大道大卷子工业园东侧的孩子王华北物流基地从事包裹分拣工作...", "label": "劳动合同纠纷", "source": "evolved", "parent_idx": 0, "original_prompt": "原始工单内容..."}
```

**字段**:

| 字段 | 类型 | 描述 |
|------------|-----------|-------------------|
| `prompt` | string | 演化后的内容 |
| `label` | string | 工单标签 |
| `source` | string | 始终为 "evolved" |
| `parent_idx` | integer | 父样本索引 |
| `original_prompt` | string | 演化前的原始内容 |

### 8.3 版本目录结构

```
data/
├── stage1_raw/
│   └── v1.0/                          # 版本目录
│       └── raw_prompts.jsonl
├── stage2_augmented/
│   └── v1.0/                          # 版本目录
│       └── augmented_prompts.jsonl
└── stage3_evolved/
    └── v1.0/                          # 版本目录
        ├── round1/                    # 演化第 1 轮
        │   └── evolved_prompts.jsonl
        └── evolved_prompts_all_rounds.jsonl  # 合并输出
```

---

## 9. 故障排除

### 9.1 常见问题

#### 问题 1：阶段 2/3 被跳过

**症状**: "Stage X is disabled in configuration, skipping..."

**解决方案**:

```yaml
# 编辑配置文件
configs/stage2_augment_config.yaml:
stage2:
  enabled: true  # 从 false 改为 true
```

#### 问题 2：输入文件未找到

**症状**: "Input file not found: ..."

**解决方案**:

1. 检查前一阶段是否完成
2. 验证版本目录是否存在
3. 检查配置中的文件路径

#### 问题 3：API 调用失败

**症状**: "Request failed", "All attempts failed"

**解决方案**:

```bash
# 测试 API 连接
curl http://your-api-server/v1/models

# 增加超时时间
# 编辑 configs/api_base.yaml:
api:
  timeout: 300  # 从 180 增加

# 增加重试次数
concurrency:
  retry_times: 5  # 从 3 增加
```

#### 问题 4：通过率低

**症状**: 许多样本未通过质量过滤

**解决方案**:

```yaml
# 放宽过滤阈值
# 编辑阶段配置:
filtering:
  min_length: 5       # 从较高值降低
  max_length: 2000    # 从较低值增加
  special_chars_threshold: 0.5  # 从 0.3 增加
```

#### 问题 5：处理速度慢

**解决方案**:

```yaml
# 1. 禁用验证（阶段 3）
stage3:
  validation:
    enabled: false

# 2. 减少样本数
stage3:
  num_samples: 500

# 3. 增加批次大小（如果 API 允许）
stage2:
  batch_size: 100  # 从 50 增加
```

### 9.2 日志分析

**查看实时日志**:

```bash
# 特定阶段日志
tail -f logs/stage1_raw/stage1.log
tail -f logs/stage2_augment/stage2.log
tail -f logs/stage3_evolve/stage3.log

# 流水线日志
tail -f logs/pipeline/pipeline.log
```

**关键日志模式**:

| 模式 | 含义 |
|--------------|---------------|
| `Processing X/Y` | 进度：已处理 X/Y |
| `Success rate: XX%` | 成功率 |
| `Validation failed` | 验证失败 |
| `All attempts failed` | 所有重试已用尽 |

### 9.3 进程管理

**检查运行中的进程**:

```bash
# 使用脚本
bash scripts/run_full_pipeline.sh --status

# 或手动
ps aux | grep python3 | grep stage
```

**停止进程**:

```bash
# 使用脚本
bash scripts/run_full_pipeline.sh --stop

# 或手动
kill <PID>
kill -9 <PID>  # 强制终止
```

**清理 PID 文件**:

```bash
rm -f logs/*/stage*.pid
```

---

## 10. 最佳实践

### 10.1 配置管理

**应该**:

- ✅ 将所有参数保留在 YAML 文件中
- ✅ 注释每个参数
- ✅ 使用版本目录
- ✅ 先用小样本测试

**不应该**:

- ❌ 在 Python 或 Bash 中硬编码参数
- ❌ 在 bash 脚本中使用 `--arg=value`
- ❌ 更改时跳过版本递增

### 10.2 数据质量

**建议**:

1. **从阶段 1 开始**
   - 首先验证原始数据质量
   - 检查标签分布

2. **有选择地启用阶段 2**
   - 需要多样性时使用
   - 如果不需要，禁用以加快速度

3. **仔细配置阶段 3**
   - 关键应用启用验证
   - 开发时禁用以加快速度
   - 最初使用 1 轮

### 10.3 性能优化

**追求速度**:

```yaml
# 阶段 2
stage2:
  enabled: false  # 跳过增强

# 阶段 3
stage3:
  validation:
    enabled: false  # 禁用验证
  evolution:
    num_rounds: 1   # 单轮
    batch_size: 50  # 更大批次
```

**追求质量**:

```yaml
# 阶段 2
stage2:
  enabled: true
  generations_per_sample: 10  # 更多变体
  temperature: 1.2            # 更高多样性

# 阶段 3
stage3:
  validation:
    enabled: true
    max_retries: 5
  evolution:
    num_rounds: 2  # 多轮
    methods:
      enabled_methods:
        - add_constraints
        - deepening
        - concretizing
        - increase_reasoning
        - complicate_input
```

### 10.4 版本控制

**版本递增规则**:

| 变更类型 | 版本变更 | 示例 |
|---------------------|------------------------|---------------|
| 小参数调整 | 递增次版本 | v1.0 → v1.1 |
| 新过滤规则 | 递增次版本 | v1.1 → v1.2 |
| 主要流水线变更 | 递增主版本 | v1.x → v2.0 |
| 新演化方法 | 递增主版本 | v1.x → v2.0 |

**文档**:

- 保留 CHANGELOG.md
- 在提交消息中记录版本变更

### 10.5 监控和调试

**运行前**:

1. 检查磁盘空间
2. 验证 API 连接
3. 审查配置参数

**运行中**:

1. 实时监控日志
2. 每 10% 检查进度
3. 注意错误模式

**运行后**:

1. 验证输出文件存在
2. 检查样本数
3. 验证数据质量（抽查）
4. 审查日志中的统计信息

---

## 附录 A：API 参考

### A.1 APIClient 方法

```python
client = APIClient(
    base_url="http://...",
    api_key="...",
    model="qwen3-235b",
    timeout=180,
    disable_reasoning=True,
    retry_times=3,
    retry_delay=0.1
)

# 单次请求
response = client.chat(
    messages=[{"role": "user", "content": "prompt"}],
    temperature=0.8,
    max_tokens=500
)

# 批量请求
responses = client.batch(
    prompts=["prompt1", "prompt2", ...],
    temperature=0.8,
    max_tokens=500
)
```

### A.2 StreamingSaver 用法

```python
with StreamingSaver(output_file) as saver:
    for batch in batches:
        # 处理批次
        results = process(batch)

        # 异步保存
        saver.save(results, blocking=False)

    # 等待所有保存完成
    saver.flush(timeout=300)
```

---

## 附录 B：配置快速参考

### B.1 按目的分类的关键参数

| 目的 | 参数 | 位置 |
|---------------|----------------|---------------|
| **控制速度** | `validation.enabled: false` | stage3_evolve_config.yaml |
| **控制多样性** | `generations_per_sample: N` | stage2_augment_config.yaml |
| **控制质量** | `filtering.*` | 所有阶段配置 |
| **控制采样** | `sample_mode`, `num_samples` | stage1_raw_config.yaml |
| **控制演化** | `evolution.num_rounds` | stage3_evolve_config.yaml |
| **控制 API** | `api.timeout`, `concurrency.retry_times` | api_base.yaml |

---

## 附录 C：故障排除清单

**报告问题前**:

- [ ] 检查日志中的错误消息
- [ ] 验证输入文件存在
- [ ] 测试 API 连接
- [ ] 审查配置参数
- [ ] 尝试更小的样本大小
- [ ] 检查磁盘空间
- [ ] 验证 Python 依赖

---

**文档结束**

---

## 文档历史

| 版本 | 日期 | 作者 | 变更 |
|--------------|-----------|------------|---------------|
| v1.0 | 2026-03-05 | 自动生成 | 初始版本 |
