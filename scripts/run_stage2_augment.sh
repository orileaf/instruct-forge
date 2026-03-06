#!/bin/bash
# =============================================================================
# Stage 2: Data Augmentation / 数据增强
# =============================================================================
# 此脚本运行阶段 2：基于叙事特征剖面的数据增强
# 
# Usage / 使用方法:
#   bash scripts/run_stage2_augment.sh           # 前台运行
#   bash scripts/run_stage2_augment.sh --bg      # 后台运行
#   bash scripts/run_stage2_augment.sh --status  # 查看状态
#   bash scripts/run_stage2_augment.sh --logs    # 查看日志
#   bash scripts/run_stage2_augment.sh --stop    # 停止任务
# =============================================================================

set -e

# Get the project root directory (parent of scripts/)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../" && pwd)"
cd "$SCRIPT_DIR"

# Configuration / 配置
STAGE_NAME="stage2_augment"
LOG_DIR="logs/${STAGE_NAME}"
PID_FILE="${LOG_DIR}/stage2.pid"
LOG_FILE="${LOG_DIR}/stage2.log"

# Ensure log directory exists
mkdir -p "${LOG_DIR}"

# =============================================================================
# Helper Functions / 辅助函数
# =============================================================================

show_status() {
    echo "========================================"
    echo "Stage 2 Status / 阶段 2 状态"
    echo "========================================"
    
    if [ -f "${PID_FILE}" ]; then
        PID=$(cat "${PID_FILE}")
        if ps -p "${PID}" > /dev/null 2>&1; then
            echo "Status: 🟢 Running / 运行中"
            echo "PID: ${PID}"
            echo ""
            echo "Process info / 进程信息:"
            ps -p "${PID}" -o pid,stat,time,command 2>/dev/null || true
        else
            echo "Status: 🔴 Stopped / 已停止"
            echo "PID file exists but process not running"
            echo "PID 文件存在但进程未运行"
        fi
    else
        echo "Status: ⚪ No running task / 无运行任务"
    fi
    
    echo ""
    echo "Log file / 日志文件:"
    echo "  ${LOG_FILE}"
    
    if [ -f "${LOG_FILE}" ]; then
        echo ""
        echo "Last 10 lines of log / 最后 10 行日志:"
        tail -10 "${LOG_FILE}" 2>/dev/null || true
    fi
    
    echo "========================================"
}

show_logs() {
    if [ -f "${LOG_FILE}" ]; then
        echo "Viewing logs (press Ctrl+C to exit) / 查看日志（按 Ctrl+C 退出）:"
        echo ""
        tail -f "${LOG_FILE}"
    else
        echo "Log file not found / 日志文件不存在：${LOG_FILE}"
    fi
}

stop_task() {
    if [ -f "${PID_FILE}" ]; then
        PID=$(cat "${PID_FILE}")
        if ps -p "${PID}" > /dev/null 2>&1; then
            echo "Stopping task (PID: ${PID})..."
            kill "${PID}" 2>/dev/null || true
            sleep 2
            if ps -p "${PID}" > /dev/null 2>&1; then
                echo "Force stopping..."
                kill -9 "${PID}" 2>/dev/null || true
            fi
            echo "Task stopped / 任务已停止"
        else
            echo "Task not running / 任务未运行"
        fi
        rm -f "${PID_FILE}"
    else
        echo "No running task found / 未找到运行中的任务"
    fi
}

run_stage2() {
    echo "========================================"
    echo "Stage 2: Data Augmentation"
    echo "阶段 2：数据增强"
    echo "========================================"
    echo ""
    echo "Configuration / 配置:"
    echo "  Config file: configs/stage2_augment_config.yaml"
    echo "  API config: configs/api_base.yaml"
    echo "  Log file: ${LOG_FILE}"
    echo "  Output: data/stage2_augmented/augmented_prompts.jsonl"
    echo ""
    
    # Check if Stage 1 output exists (with version directory)
    # First check the latest version, then fallback to base path
    if [ -f "data/stage1_raw/v1.0/raw_prompts.jsonl" ]; then
        STAGE1_OUTPUT="data/stage1_raw/v1.0/raw_prompts.jsonl"
    elif [ -f "data/stage1_raw/raw_prompts.jsonl" ]; then
        STAGE1_OUTPUT="data/stage1_raw/raw_prompts.jsonl"
    else
        echo "❌ Error: Stage 1 output not found!"
        echo "错误：阶段 1 输出不存在！"
        echo ""
        echo "Please run Stage 1 first:"
        echo "请先运行阶段 1:"
        echo "  bash scripts/run_stage1_raw.sh"
        echo ""
        exit 1
    fi
    
    echo "✓ Found Stage 1 output: ${STAGE1_OUTPUT}"
    
    # Check if Stage 2 is enabled in config
    ENABLED=$(python3 -c "import yaml; c=yaml.safe_load(open('configs/stage2_augment_config.yaml')); print(c.get('stage2', {}).get('enabled', True))")
    if [ "${ENABLED}" != "True" ]; then
        echo "⚠️  Stage 2 is disabled in configuration, skipping..."
        echo "⚠️  阶段 2 在配置中已禁用，跳过..."
        echo ""
        echo "To enable, edit configs/stage2_augment_config.yaml:"
        echo "  stage2:"
        echo "    enabled: true"
        echo ""
        exit 0
    fi
    
    # Run the Python script
    echo "Starting Stage 2..."
    python3 src/stage2_augment/data_augmenter.py \
        --config configs/stage2_augment_config.yaml \
        --api-config configs/api_base.yaml
    
    echo ""
    echo "========================================"
    echo "Stage 2 completed! / 阶段 2 完成！"
    echo "========================================"
    echo ""
    echo "Output file / 输出文件:"
    echo "  data/stage2_augmented/augmented_prompts.jsonl"
    echo ""
    echo "Next step: Run Stage 3 (Data Evolution)"
    echo "下一步：运行阶段 3（数据演化）"
    echo "  bash scripts/run_stage3_evolve.sh"
    echo ""
}

# =============================================================================
# Main / 主程序
# =============================================================================

# Parse arguments / 解析参数
case "${1:-}" in
    --bg)
        # Run in background / 后台运行
        echo "Starting Stage 2 in background..."
        nohup bash "${BASH_SOURCE[0]}" > "${LOG_FILE}" 2>&1 &
        PID=$!
        echo $! > "${PID_FILE}"
        echo ""
        echo "✅ Stage 2 started in background!"
        echo ""
        echo "PID: ${PID}"
        echo "Log file: ${LOG_FILE}"
        echo ""
        echo "Commands / 命令:"
        echo "  View status / 查看状态：bash scripts/run_stage2_augment.sh --status"
        echo "  View logs / 查看日志：bash scripts/run_stage2_augment.sh --logs"
        echo "  Stop task / 停止任务：bash scripts/run_stage2_augment.sh --stop"
        echo ""
        ;;
    --status)
        show_status
        ;;
    --logs)
        show_logs
        ;;
    --stop)
        stop_task
        ;;
    --help|-h)
        echo "Stage 2: Data Augmentation / 数据增强"
        echo ""
        echo "Usage / 使用方法:"
        echo "  bash scripts/run_stage2_augment.sh           # Run in foreground / 前台运行"
        echo "  bash scripts/run_stage2_augment.sh --bg      # Run in background / 后台运行"
        echo "  bash scripts/run_stage2_augment.sh --status  # Show status / 查看状态"
        echo "  bash scripts/run_stage2_augment.sh --logs    # View logs / 查看日志"
        echo "  bash scripts/run_stage2_augment.sh --stop    # Stop task / 停止任务"
        echo "  bash scripts/run_stage2_augment.sh --help    # Show this help / 显示帮助"
        echo ""
        ;;
    *)
        run_stage2
        ;;
esac
