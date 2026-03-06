#!/bin/bash
# =============================================================================
# Stage 1: Raw Data Processing / 原始数据处理
# =============================================================================
# 此脚本运行阶段 1：加载和预处理原始工单数据
# 
# Usage / 使用方法:
#   bash scripts/run_stage1_raw.sh           # 前台运行
#   bash scripts/run_stage1_raw.sh --bg      # 后台运行
#   bash scripts/run_stage1_raw.sh --status  # 查看状态
#   bash scripts/run_stage1_raw.sh --logs    # 查看日志
#   bash scripts/run_stage1_raw.sh --stop    # 停止任务
# =============================================================================

set -e

# Get the project root directory (parent of scripts/)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../" && pwd)"
cd "$SCRIPT_DIR"

# Configuration / 配置
STAGE_NAME="stage1_raw"
LOG_DIR="logs/${STAGE_NAME}"
PID_FILE="${LOG_DIR}/stage1.pid"
LOG_FILE="${LOG_DIR}/stage1.log"

# Ensure log directory exists
mkdir -p "${LOG_DIR}"

# =============================================================================
# Helper Functions / 辅助函数
# =============================================================================

show_status() {
    echo "========================================"
    echo "Stage 1 Status / 阶段 1 状态"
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
        echo "Log file not found / 日志文件不存在: ${LOG_FILE}"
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

run_stage1() {
    echo "========================================"
    echo "Stage 1: Raw Data Processing"
    echo "阶段 1：原始数据处理"
    echo "========================================"
    echo ""
    echo "Configuration / 配置:"
    echo "  Config file: configs/stage1_raw_config.yaml"
    echo "  Log file: ${LOG_FILE}"
    echo "  Output: data/stage1_raw/raw_prompts.jsonl"
    echo ""
    
    # Run the Python script
    echo "Starting Stage 1..."
    python3 src/stage1_raw/load_raw_data.py \
        --config configs/stage1_raw_config.yaml
    
    echo ""
    echo "========================================"
    echo "Stage 1 completed! / 阶段 1 完成！"
    echo "========================================"
    echo ""
    echo "Output file / 输出文件:"
    echo "  data/stage1_raw/raw_prompts.jsonl"
    echo ""
    echo "Next step: Run Stage 2 (Data Augmentation)"
    echo "下一步：运行阶段 2（数据增强）"
    echo "  bash scripts/run_stage2_augment.sh"
    echo ""
}

# =============================================================================
# Main / 主程序
# =============================================================================

# Parse arguments / 解析参数
case "${1:-}" in
    --bg)
        # Run in background / 后台运行
        echo "Starting Stage 1 in background..."
        nohup bash "${BASH_SOURCE[0]}" > "${LOG_FILE}" 2>&1 &
        PID=$!
        echo $! > "${PID_FILE}"
        echo ""
        echo "✅ Stage 1 started in background!"
        echo ""
        echo "PID: ${PID}"
        echo "Log file: ${LOG_FILE}"
        echo ""
        echo "Commands / 命令:"
        echo "  View status / 查看状态：bash scripts/run_stage1_raw.sh --status"
        echo "  View logs / 查看日志：bash scripts/run_stage1_raw.sh --logs"
        echo "  Stop task / 停止任务：bash scripts/run_stage1_raw.sh --stop"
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
        echo "Stage 1: Raw Data Processing / 原始数据处理"
        echo ""
        echo "Usage / 使用方法:"
        echo "  bash scripts/run_stage1_raw.sh           # Run in foreground / 前台运行"
        echo "  bash scripts/run_stage1_raw.sh --bg      # Run in background / 后台运行"
        echo "  bash scripts/run_stage1_raw.sh --status  # Show status / 查看状态"
        echo "  bash scripts/run_stage1_raw.sh --logs    # View logs / 查看日志"
        echo "  bash scripts/run_stage1_raw.sh --stop    # Stop task / 停止任务"
        echo "  bash scripts/run_stage1_raw.sh --help    # Show this help / 显示帮助"
        echo ""
        ;;
    *)
        run_stage1
        ;;
esac
