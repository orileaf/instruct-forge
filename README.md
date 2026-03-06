# Data Generation Project / 数据生成项目

## 📖 项目概述 / Overview

**从原始工单数据生成高质量训练数据集**

**Generate high-quality training datasets from raw work order data**

本项目采用**三阶段流水线**设计，将原始工单数据逐步处理为适合蒸馏训练的高质量数据集：

This project uses a **three-stage pipeline** design to process raw work order data into high-quality datasets suitable for distillation training:

```
原始数据 → 阶段 1：预处理 → 阶段 2：数据增强 → 阶段 3：数据演化 → 最终数据集
Raw Data → Stage 1: Preprocess → Stage 2: Augment → Stage 3: Evolve → Final Dataset
```

### 🔑 核心特性 / Key Features

- ✅ **三阶段流水线**：原始 → 增强 → 演化，清晰分离，可独立控制
- ✅ **Three-Stage Pipeline**: Raw → Augment → Evolve, clear separation, independently controllable
- ✅ **开关控制**：每个阶段可独立启用/禁用，灵活配置
- ✅ **Switch Control**: Each stage can be enabled/disabled independently
- ✅ **后台运行**：所有任务支持后台运行，终端关闭后继续执行
- ✅ **Background Running**: All tasks support background execution
- ✅ **实时监控**：随时查看任务状态和日志
- ✅ **Real-time Monitoring**: Check task status and logs anytime
- ✅ **配置集中**：所有参数在 YAML 文件，脚本无硬编码参数
- ✅ **Configuration Centralization**: All parameters in YAML files, no hardcoded parameters in scripts
- ✅ **版本控制**：所有输出包含版本目录 (v{major}.{minor})
- ✅ **Version Control**: All outputs include version directories (v{major}.{minor})

---

## 📁 项目结构 / Project Structure

```
data_generation/
├── README.md                    # 本文件 / This file
├── TECHNICAL_DOCS.md            # 详细技术文档 / Detailed technical documentation
├── requirements.txt             # Python 依赖 / Python dependencies
│
├── configs/                     # 配置文件（所有参数都在这里）
│   │                            # Configuration files (all parameters here)
│   ├── api_base.yaml            # API 基础配置 / API base configuration
│   ├── stage1_raw_config.yaml   # 阶段 1：原始数据配置 / Stage 1: Raw data config
│   ├── stage2_augment_config.yaml # 阶段 2：数据增强配置 / Stage 2: Augment config
│   └── stage3_evolve_config.yaml  # 阶段 3：数据演化配置 / Stage 3: Evolve config
│
├── src/                         # 源代码 / Source code
│   ├── utils/                   # 通用工具库 / Common utilities
│   │   ├── api_client.py        # API 客户端 / API client
│   │   ├── data_io.py           # 数据读写 / Data I/O
│   │   ├── logging_utils.py     # 日志工具 / Logging utilities
│   │   ├── prompts.py           # 提示词模板 / Prompt templates
│   │   └── validators.py        # 数据验证 / Data validators
│   │
│   ├── stage1_raw/              # 阶段 1：原始数据处理 / Stage 1: Raw data processing
│   │   └── load_raw_data.py     # 加载和预处理 / Load and preprocess
│   │
│   ├── stage2_augment/          # 阶段 2：数据增强 / Stage 2: Data augmentation
│   │   └── data_augmenter.py    # 叙事剖面增强 / Narrative profile augmentation
│   │
│   └── stage3_evolve/           # 阶段 3：数据演化 / Stage 3: Data evolution
│       └── evol_instruct.py     # Evol-Instruct 进化 / Evol-Instruct evolution
│
├── scripts/                     # 运行脚本（无参数，直接运行）
│   │                            # Run scripts (no parameters, run directly)
│   ├── run_stage1_raw.sh        # 阶段 1 运行脚本 / Stage 1 runner
│   ├── run_stage2_augment.sh    # 阶段 2 运行脚本 / Stage 2 runner
│   ├── run_stage3_evolve.sh     # 阶段 3 运行脚本 / Stage 3 runner
│   └── run_full_pipeline.sh     # 完整流水线 / Full pipeline runner
│
├── data/                        # 数据目录 / Data directories
│   ├── raw/                     # 原始输入 / Raw input
│   │   └── work_orders.json     # 放置你的工单数据 / Place your work order data
│   │
│   ├── stage1_raw/              # 阶段 1 输出 / Stage 1 output
│   │   └── v1.0/                # 版本目录 / Version directory
│   │
│   ├── stage2_augmented/        # 阶段 2 输出 / Stage 2 output
│   │   └── v1.0/                # 版本目录 / Version directory
│   │
│   └── stage3_evolved/          # 阶段 3 输出 / Stage 3 output
│       └── v1.0/                # 版本目录 / Version directory
│
└── logs/                        # 日志目录 / Log directories
    ├── stage1_raw/
    ├── stage2_augment/
    └── stage3_evolve/
```

---

## 🚀 快速开始 / Quick Start

### 1. 安装依赖 / Install Dependencies

```bash
cd data_generation
pip install -r requirements.txt
```

### 2. 准备数据 / Prepare Data

将你的工单数据放在 `data/raw/work_orders.json`：

Place your work order data at `data/raw/work_orders.json`:

```json
[
    {
        "content": "市民来电：西青区赛达大道大卷子工业园东侧，孩子王华北物流基地，市民于 9 月 19-21 日在此从事分拣工作，没有签订劳动合同，拖欠市民 440 元...",
        "label": "劳动合同纠纷"
    },
    {
        "content": "市民反映小区垃圾堆积，无人清理...",
        "label": "环境卫生"
    }
]
```

### 3. 配置 API / Configure API

编辑 `configs/api_base.yaml`：

Edit `configs/api_base.yaml`:

```yaml
api:
  base_url: "http://10.250.2.25:8004/v1"
  model: "qwen3-235b"
  api_key: "sk-no-key-needed"
  timeout: 180
  disable_reasoning: true
```

### 4. 运行流程 / Run Pipeline

**方案 A：运行完整流程（推荐）**

**Option A: Run full pipeline (recommended)**

```bash
bash scripts/run_full_pipeline.sh
```

**方案 B：分阶段运行**

**Option B: Run individual stages**

```bash
# 阶段 1：原始数据处理 / Stage 1: Raw data processing
bash scripts/run_stage1_raw.sh

# 阶段 2：数据增强 / Stage 2: Data augmentation
bash scripts/run_stage2_augment.sh

# 阶段 3：数据演化 / Stage 3: Data evolution
bash scripts/run_stage3_evolve.sh
```

**方案 C：后台运行（长时间任务）**

**Option C: Background running (for long tasks)**

```bash
# 后台运行完整流程 / Run full pipeline in background
bash scripts/run_full_pipeline.sh --bg

# 查看状态 / Check status
bash scripts/run_full_pipeline.sh --status

# 查看日志 / View logs
bash scripts/run_full_pipeline.sh --logs

# 停止任务 / Stop task
bash scripts/run_full_pipeline.sh --stop
```

---

## ⚙️ 配置说明 / Configuration

### 配置文件 / Configuration Files

| 文件 / File | 用途 / Purpose | 关键参数 / Key Parameters |
|-----------|---------------|-------------------------|
| **api_base.yaml** | API 连接设置 / API connection settings | `api.base_url`, `api.model`, `api.timeout` |
| **stage1_raw_config.yaml** | 阶段 1 参数 / Stage 1 parameters | `version`, `sample_mode`, `filtering.*` |
| **stage2_augment_config.yaml** | 阶段 2 参数 / Stage 2 parameters | `enabled`, `generations_per_sample`, `profiles.*` |
| **stage3_evolve_config.yaml** | 阶段 3 参数 / Stage 3 parameters | `enabled`, `methods.enabled_methods`, `evolution.num_rounds` |

### 关键配置参数 / Key Configuration Parameters

#### Stage 1: 原始数据处理 / Raw Data Processing

```yaml
stage1:
  version: "v1.0"                           # 数据版本号 / Data version
  sample_mode: "per_label"                  # 采样模式："total" 或 "per_label" / Sampling mode
  per_label_samples: 30                     # 每个标签的样本数 / Samples per label
  random_sample: true                       # 是否随机抽样 / Random sampling
  seed: 42                                  # 随机种子 / Random seed
  
  filtering:
    min_length: 5                           # 最小长度 / Min length
    max_length: 2000                        # 最大长度 / Max length
    remove_duplicates: true                 # 去重 / Remove duplicates
    language: "zh"                          # 语言过滤 / Language filter
```

#### Stage 2: 数据增强 / Data Augmentation

```yaml
stage2:
  version: "v1.0"
  enabled: false                            # 是否启用 / Enable switch
  
  generations_per_sample: 5                 # 每个样本生成的变体数 / Variants per sample
  temperature: 0.8                          # 采样温度 / Sampling temperature
  batch_size: 50                            # 批量调用大小 / Batch size
  
  profiles:                                 # 叙事特征剖面 / Narrative profiles
    emotion_intensity: [...]                # 情绪强度 / Emotion intensity
    cognitive_accuracy: [...]               # 认知准确性 / Cognitive accuracy
    demand_type: [...]                      # 诉求类型 / Demand type
    blame_intensity: [...]                  # 指责强度 / Blame intensity
    publicness: [...]                       # 公共性程度 / Publicness
```

#### Stage 3: 数据演化 / Data Evolution

```yaml
stage3:
  version: "v1.0"
  enabled: true                             # 是否启用 / Enable switch
  
  methods:
    enabled_methods:                        # 启用的演化方法 / Enabled evolution methods
      - add_constraints                     # 添加约束 / Add constraints
      - deepening                           # 深化问题 / Deepen problem
      - concretizing                        # 具体化 / Concretize
      - increase_reasoning                  # 增加推理 / Increase reasoning
      - complicate_input                    # 复杂化输入 / Complicate input
  
  evolution:
    num_rounds: 1                           # 演化轮数 / Evolution rounds
    batch_size: 20                          # 批量调用大小 / Batch size
  
  validation:
    enabled: false                          # 是否启用验证 / Enable validation
    max_retries: 3                          # 验证失败后最大重试次数 / Max retries
```

---

## 📊 三阶段详解 / Three Stages Explained

### 阶段 1：原始数据处理 / Stage 1: Raw Data Processing

**目的**：加载原始工单数据，进行清洗和过滤

**Purpose**: Load and clean raw work order data

**输入**：`data/raw/work_orders.json` → **输出**：`data/stage1_raw/v{version}/raw_prompts.jsonl`

**处理步骤**：

**Processing steps**:

1. 加载工单数据 / Load work order data
2. 长度过滤（去除太短/太长的工单）/ Length filtering
3. 特殊字符过滤 / Special character filtering
4. 去重 / Deduplication
5. 语言过滤（中文）/ Language filtering (Chinese)

**运行**：

**Run**:

```bash
bash scripts/run_stage1_raw.sh
```

---

### 阶段 2：数据增强 / Stage 2: Data Augmentation

**目的**：基于叙事特征剖面生成多样化变体

**Purpose**: Generate diverse variants based on narrative feature profiles

**输入**：`data/stage1_raw/v{version}/raw_prompts.jsonl` → **输出**：`data/stage2_augmented/v{version}/augmented_prompts.jsonl`

**增强维度**：

**Augmentation dimensions**:

| 维度 / Dimension | 选项 / Options |
|------|------|
| 情绪强度 / Emotion Intensity | 平静叙述、略显不满、愤怒焦虑 |
| 认知准确性 / Cognitive Accuracy | 理解准确、模糊误解、明显误解 |
| 诉求类型 / Demand Type | 明确诉求、模糊诉求、情绪宣泄 |
| 指责强度 / Blame Intensity | 不点名、隐含指责、明确指责 |
| 公共性程度 / Publicness | 私人问题、影响他人、群体现象 |

**开关控制**：

**Switch control**:

```yaml
configs/stage2_augment_config.yaml:
stage2:
  enabled: true  # false 跳过此阶段 / skip this stage
```

**运行**：

**Run**:

```bash
bash scripts/run_stage2_augment.sh
```

---

### 阶段 3：数据演化 / Stage 3: Data Evolution

**目的**：使用 Evol-Instruct 方法增加数据复杂度

**Purpose**: Increase data complexity using Evol-Instruct methods

**输入**：Stage 2 输出（或 Stage 1 输出） → **输出**：`data/stage3_evolved/v{version}/evolved_prompts.jsonl`

**演化方法**：

**Evolution methods**:

| 方法 / Method | 说明 / Description |
|------|------|
| add_constraints | 添加时间、地点、金额等约束 |
| deepening | 深化问题深度和广度 |
| concretizing | 替换为具体细节 |
| increase_reasoning | 增加推理步骤 |
| complicate_input | 复杂化输入（多相关方、多事件） |

**开关控制**：

**Switch control**:

```yaml
configs/stage3_evolve_config.yaml:
stage3:
  enabled: true  # false 跳过此阶段 / skip this stage
  validation:
    enabled: false  # false 禁用验证（加快速度）/ disable validation (faster)
```

**运行**：

**Run**:

```bash
bash scripts/run_stage3_evolve.sh
```

---

## 🛠️ 脚本命令 / Script Commands

### 通用命令格式 / Universal Command Format

每个阶段脚本都支持以下命令：

Each stage script supports the following commands:

```bash
# 前台运行 / Run in foreground
bash scripts/run_stageX_*.sh

# 后台运行 / Run in background
bash scripts/run_stageX_*.sh --bg

# 查看状态 / Check status
bash scripts/run_stageX_*.sh --status

# 查看日志 / View logs
bash scripts/run_stageX_*.sh --logs

# 停止任务 / Stop task
bash scripts/run_stageX_*.sh --stop

# 查看帮助 / Show help
bash scripts/run_stageX_*.sh --help
```

---

## 🔍 监控和调试 / Monitoring and Debugging

### 查看任务状态 / Check Task Status

```bash
# 查看特定阶段状态 / Check specific stage status
bash scripts/run_stage1_raw.sh --status

# 查看所有阶段状态 / Check all stages status
bash scripts/run_full_pipeline.sh --status
```

### 查看日志 / View Logs

```bash
# 实时查看日志 / View logs in real-time
bash scripts/run_stage1_raw.sh --logs

# 或手动查看 / Or manually check
tail -f logs/stage1_raw/stage1.log
```

### 停止任务 / Stop Task

```bash
# 停止特定阶段 / Stop specific stage
bash scripts/run_stage3_evolve.sh --stop

# 停止所有任务 / Stop all tasks
bash scripts/run_full_pipeline.sh --stop
```

---

## ❓ 常见问题 / FAQ

### Q1: 如何跳过某个阶段？ / How to skip a stage?

编辑对应配置文件，设置 `enabled: false`：

Edit the corresponding config file, set `enabled: false`:

```yaml
# 跳过阶段 2 / Skip Stage 2
configs/stage2_augment_config.yaml:
stage2:
  enabled: false
```

### Q2: 如何只处理部分数据？ / How to process only part of the data?

编辑配置文件，设置 `num_samples`：

Edit the config file, set `num_samples`:

```yaml
configs/stage3_evolve_config.yaml:
stage3:
  num_samples: 1000  # 只处理 1000 条 / Process only 1000 items
  random_sample: true  # 随机抽样 / Random sampling
  seed: 42  # 随机种子（保证可复现）/ Random seed (for reproducibility)
```

### Q3: 如何加快处理速度？ / How to speed up processing?

1. **禁用验证**（阶段 3）/ **Disable validation** (Stage 3):
```yaml
configs/stage3_evolve_config.yaml:
stage3:
  validation:
    enabled: false
```

2. **减少样本数** / **Reduce sample count**:
```yaml
stage3:
  num_samples: 500
```

3. **增加批量大小**（如果 API 允许）/ **Increase batch size** (if API allows):
```yaml
stage2:
  batch_size: 100
```

### Q4: API 调用失败怎么办？ / What to do if API call fails?

1. **检查 API 连接** / **Check API connection**:
```bash
curl http://10.250.2.25:8004/v1/models
```

2. **增加超时时间** / **Increase timeout**:
```yaml
configs/api_base.yaml:
api:
  timeout: 300
```

3. **增加重试次数** / **Increase retry times**:
```yaml
configs/api_base.yaml:
concurrency:
  retry_times: 5
```

---

## 📚 详细文档 / Detailed Documentation

更详细的技术信息，请参阅：

For more detailed technical information, please refer to:

- **[TECHNICAL_DOCS.md](TECHNICAL_DOCS.md)** - 完整技术文档 / Complete technical documentation
  - 架构详解 / Architecture details
  - 模块 API 参考 / Module API reference
  - 数据格式规范 / Data format specification
  - 故障排除指南 / Troubleshooting guide
  - 最佳实践 / Best practices

---

## 📄 许可证 / License

Apache License 2.0

---

## 📝 文档历史 / Document History

| 版本 / Version | 日期 / Date | 变更 / Changes |
|--------------|-----------|---------------|
| v1.0 | 2026-03-05 | 初始版本 / Initial version |
