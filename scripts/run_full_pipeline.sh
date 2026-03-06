#!/bin/bash
# =============================================================================
# Full Pipeline: Run All Stages / 运行完整流程
# =============================================================================
# 此脚本依次运行阶段 1、阶段 2、阶段 3
# 
# Usage / 使用方法:
#   bash scripts/run_full_pipeline.sh           # 前台运行完整流程
#   bash scripts/run_full_pipeline.sh --bg      # 后台运行
#   bash scripts/run_full_pipeline.sh --status  # 查看状态
#   bash scripts/run_full_pipeline.sh --logs    # 查看日志
#   bash scripts/run_full_pipeline.sh --stop    # 停止所有任务
# =============================================================================

set -e

# Get the project root directory (parent of scripts/)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../" && pwd)"
cd "$SCRIPT_DIR"

# Configuration / 配置
LOG_DIR="logs/pipeline"
PID_FILE="${LOG_DIR}/pipeline.pid"
LOG_FILE="${LOG_DIR}/pipeline.log"

# Ensure log directory exists
mkdir -p "${LOG_DIR}"

# =============================================================================
# Helper Functions / 辅助函数
# =============================================================================

show_status() {
    echo "========================================"
    echo "Pipeline Status / 流程状态"
    echo "========================================"
    
    # Check each stage
    for stage in stage1_raw stage2_augment stage3_evolve; do
        echo ""
        echo "Stage: ${stage}"
        STAGE_PID_FILE="logs/${stage}/${stage%_*}.pid"
        if [ -f "${STAGE_PID_FILE}" ]; then
            PID=$(cat "${STAGE_PID_FILE}")
            if ps -p "${PID}" > /dev/null 2>&1; then
                echo "  Status: 🟢 Running (PID: ${PID})"
            else
                echo "  Status: 🔴 Stopped"
            fi
        else
            echo "  Status: ⚪ No task"
        fi
    done
    
    echo ""
    echo "========================================"
}

show_logs() {
    echo "Available log files / 可用日志文件:"
    echo ""
    echo "  Stage 1: logs/stage1_raw/stage1.log"
    echo "  Stage 2: logs/stage2_augment/stage2.log"
    echo "  Stage 3: logs/stage3_evolve/stage3.log"
    echo ""
    echo "View specific log / 查看特定日志:"
    echo "  tail -f logs/stage1_raw/stage1.log"
    echo "  tail -f logs/stage2_augment/stage2.log"
    echo "  tail -f logs/stage3_evolve/stage3.log"
    echo ""
}

stop_all() {
    echo "Stopping all stages..."
    for stage in stage1_raw stage2_augment stage3_evolve; do
        STAGE_PID_FILE="logs/${stage}/${stage%_*}.pid"
        if [ -f "${STAGE_PID_FILE}" ]; then
            PID=$(cat "${STAGE_PID_FILE}")
            if ps -p "${PID}" > /dev/null 2>&1; then
                echo "Stopping ${stage} (PID: ${PID})..."
                kill "${PID}" 2>/dev/null || true
            fi
            rm -f "${STAGE_PID_FILE}"
        fi
    done
    echo "All tasks stopped / 所有任务已停止"
}

run_pipeline() {
    echo "========================================"
    echo "Full Pipeline: Data Generation"
    echo "完整流程：数据生成"
    echo "========================================"
    echo ""
    echo "This will run all 3 stages sequentially:"
    echo "这将依次运行 3 个阶段:"
    echo ""
    echo "  Stage 1: Raw Data Processing / 原始数据处理"
    echo "  Stage 2: Data Augmentation / 数据增强"
    echo "  Stage 3: Data Evolution / 数据演化"
    echo ""
    echo "========================================"
    echo ""
    
    # Stage 1
    echo ">>> Starting Stage 1: Raw Data Processing..."
    bash scripts/run_stage1_raw.sh
    
    # Check if Stage 1 succeeded
    if [ $? -ne 0 ]; then
        echo "❌ Stage 1 failed! / 阶段 1 失败！"
        exit 1
    fi
    
    echo ""
    echo ">>> Stage 1 completed, starting Stage 2..."
    echo ""
    
    # Stage 2
    bash scripts/run_stage2_augment.sh
    
    # Check Stage 2 status (may be disabled)
    STAGE2_STATUS=$?
    if [ ${STAGE2_STATUS} -ne 0 ]; then
        if [ ${STAGE2_STATUS} -eq 1 ]; then
            echo "❌ Stage 2 failed! / 阶段 2 失败！"
            exit 1
        fi
    fi
    
    echo ""
    echo ">>> Stage 2 completed, starting Stage 3..."
    echo ""
    
    # Stage 3
    bash scripts/run_stage3_evolve.sh
    
    # Check if Stage 3 succeeded
    if [ $? -ne 0 ]; then
        echo "❌ Stage 3 failed! / 阶段 3 失败！"
        exit 1
    fi
    
    echo ""
    echo "========================================"
    echo "🎉 Full pipeline completed! / 完整流程完成！"
    echo "========================================"
    echo ""
    echo "Output files / 输出文件:"
    echo "  Stage 1: data/stage1_raw/raw_prompts.jsonl"
    echo "  Stage 2: data/stage2_augmented/augmented_prompts.jsonl"
    echo "  Stage 3: data/stage3_evolved/evolved_prompts.jsonl"
    echo ""
}

# =============================================================================
# Main / 主程序
# =============================================================================

# Parse arguments / 解析参数
case "${1:-}" in
    --bg)
        # Run in background / 后台运行
        echo "Starting full pipeline in background..."
        nohup bash "${BASH_SOURCE[0]}" > "${LOG_FILE}" 2>&1 &
        PID=$!
        echo $! > "${PID_FILE}"
        echo ""
        echo "✅ Pipeline started in background!"
        echo ""
        echo "PID: ${PID}"
        echo "Log file: ${LOG_FILE}"
        echo ""
        echo "Commands / 命令:"
        echo "  View status / 查看状态：bash scripts/run_full_pipeline.sh --status"
        echo "  View logs / 查看日志：bash scripts/run_full_pipeline.sh --logs"
        echo "  Stop all / 停止所有：bash scripts/run_full_pipeline.sh --stop"
        echo ""
        ;;
    --status)
        show_status
        ;;
    --logs)
        show_logs
        ;;
    --stop)
        stop_all
        ;;
    --help|-h)
        echo "Full Pipeline: Data Generation / 数据生成完整流程"
        echo ""
        echo "Usage / 使用方法:"
        echo "  bash scripts/run_full_pipeline.sh           # Run all stages / 运行所有阶段"
        echo "  bash scripts/run_full_pipeline.sh --bg      # Run in background / 后台运行"
        echo "  bash scripts/run_full_pipeline.sh --status  # Show status / 查看状态"
        echo "  bash scripts/run_full_pipeline.sh --logs    # View logs / 查看日志"
        echo "  bash scripts/run_full_pipeline.sh --stop    # Stop all tasks / 停止所有任务"
        echo "  bash scripts/run_full_pipeline.sh --help    # Show this help / 显示帮助"
        echo ""
        echo "Individual stages / 单独阶段:"
        echo "  bash scripts/run_stage1_raw.sh              # Stage 1 only / 只运行阶段 1"
        echo "  bash scripts/run_stage2_augment.sh          # Stage 2 only / 只运行阶段 2"
        echo "  bash scripts/run_stage3_evolve.sh           # Stage 3 only / 只运行阶段 3"
        echo ""
        ;;
    *)
        run_pipeline
        ;;
esac
