#!/bin/bash
# =============================================================================
# Stage 3: Data Evolution / 数据演化
# =============================================================================
# 此脚本运行阶段 3：使用 Evol-Instruct 方法进行数据演化
# 
# Usage / 使用方法:
#   bash scripts/run_stage3_evolve.sh           # 前台运行
#   bash scripts/run_stage3_evolve.sh --bg      # 后台运行
#   bash scripts/run_stage3_evolve.sh --status  # 查看状态
#   bash scripts/run_stage3_evolve.sh --logs    # 查看日志
#   bash scripts/run_stage3_evolve.sh --stop    # 停止任务
# =============================================================================

set -e

# Get the project root directory (parent of scripts/)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../" && pwd)"
cd "$SCRIPT_DIR"

# Configuration / 配置
STAGE_NAME="stage3_evolve"
LOG_DIR="logs/${STAGE_NAME}"
PID_FILE="${LOG_DIR}/stage3.pid"
LOG_FILE="${LOG_DIR}/stage3.log"

# Ensure log directory exists
mkdir -p "${LOG_DIR}"

# =============================================================================
# Helper Functions / 辅助函数
# =============================================================================

show_status() {
    echo "========================================"
    echo "Stage 3 Status / 阶段 3 状态"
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

run_stage3() {
    echo "========================================"
    echo "Stage 3: Data Evolution"
    echo "阶段 3：数据演化"
    echo "========================================"
    echo ""
    echo "Configuration / 配置:"
    echo "  Config file: configs/stage3_evolve_config.yaml"
    echo "  API config: configs/api_base.yaml"
    echo "  Log file: ${LOG_FILE}"
    echo "  Output: data/stage3_evolved/evolved_prompts.jsonl"
    echo ""
    
    # Check if Stage 3 is enabled in config
    ENABLED=$(python3 -c "import yaml; c=yaml.safe_load(open('configs/stage3_evolve_config.yaml')); print(c.get('stage3', {}).get('enabled', True))")
    if [ "${ENABLED}" != "True" ]; then
        echo "⚠️  Stage 3 is disabled in configuration, skipping..."
        echo "⚠️  阶段 3 在配置中已禁用，跳过..."
        echo ""
        echo "To enable, edit configs/stage3_evolve_config.yaml:"
        echo "  stage3:"
        echo "    enabled: true"
        echo ""
        exit 0
    fi
    
    # Check input files (Stage 2 output preferred, Stage 1 output as fallback)
    # Check with version directory first, then fallback to base path
    if [ -f "data/stage2_augmented/v1.0/augmented_prompts.jsonl" ]; then
        echo "Input: data/stage2_augmented/v1.0/augmented_prompts.jsonl (Stage 2 output)"
    elif [ -f "data/stage2_augmented/augmented_prompts.jsonl" ]; then
        echo "Input: data/stage2_augmented/augmented_prompts.jsonl (Stage 2 output)"
    elif [ -f "data/stage1_raw/v1.0/raw_prompts.jsonl" ]; then
        echo "Input: data/stage1_raw/v1.0/raw_prompts.jsonl (Stage 1 output, fallback)"
    elif [ -f "data/stage1_raw/raw_prompts.jsonl" ]; then
        echo "Input: data/stage1_raw/raw_prompts.jsonl (Stage 1 output, fallback)"
    else
        echo "❌ Error: No input data found!"
        echo "错误：未找到输入数据！"
        echo ""
        echo "Please run Stage 1 first:"
        echo "请先运行阶段 1:"
        echo "  bash scripts/run_stage1_raw.sh"
        echo ""
        exit 1
    fi
    
    echo ""
    
    # Run the Python script
    echo "Starting Stage 3..."
    python3 src/stage3_evolve/evol_instruct.py \
        --config configs/stage3_evolve_config.yaml \
        --api-config configs/api_base.yaml
    
    echo ""
    echo "========================================"
    echo "Stage 3 completed! / 阶段 3 完成！"
    echo "========================================"
    echo ""
    echo "Output file / 输出文件:"
    echo "  data/stage3_evolved/evolved_prompts.jsonl"
    echo ""
    echo "========================================"
    echo "Full pipeline completed! / 完整流程完成！"
    echo "========================================"
    echo ""
    echo "Summary / 总结:"
    echo "  Stage 1 (Raw): data/stage1_raw/raw_prompts.jsonl"
    echo "  Stage 2 (Augment): data/stage2_augmented/augmented_prompts.jsonl"
    echo "  Stage 3 (Evolve): data/stage3_evolved/evolved_prompts.jsonl"
    echo ""
    echo "Next steps / 下一步:"
    echo "  The generated data can now be used for distillation training"
    echo "  生成的数据现在可以用于蒸馏训练"
    echo ""
}

# =============================================================================
# Main / 主程序
# =============================================================================

# Parse arguments / 解析参数
case "${1:-}" in
    --bg)
        # Run in background / 后台运行
        echo "Starting Stage 3 in background..."
        nohup bash "${BASH_SOURCE[0]}" > "${LOG_FILE}" 2>&1 &
        PID=$!
        echo $! > "${PID_FILE}"
        echo ""
        echo "✅ Stage 3 started in background!"
        echo ""
        echo "PID: ${PID}"
        echo "Log file: ${LOG_FILE}"
        echo ""
        echo "Commands / 命令:"
        echo "  View status / 查看状态：bash scripts/run_stage3_evolve.sh --status"
        echo "  View logs / 查看日志：bash scripts/run_stage3_evolve.sh --logs"
        echo "  Stop task / 停止任务：bash scripts/run_stage3_evolve.sh --stop"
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
        echo "Stage 3: Data Evolution / 数据演化"
        echo ""
        echo "Usage / 使用方法:"
        echo "  bash scripts/run_stage3_evolve.sh           # Run in foreground / 前台运行"
        echo "  bash scripts/run_stage3_evolve.sh --bg      # Run in background / 后台运行"
        echo "  bash scripts/run_stage3_evolve.sh --status  # Show status / 查看状态"
        echo "  bash scripts/run_stage3_evolve.sh --logs    # View logs / 查看日志"
        echo "  bash scripts/run_stage3_evolve.sh --stop    # Stop task / 停止任务"
        echo "  bash scripts/run_stage3_evolve.sh --help    # Show this help / 显示帮助"
        echo ""
        ;;
    *)
        run_stage3
        ;;
esac
