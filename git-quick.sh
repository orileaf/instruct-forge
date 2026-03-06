#!/bin/bash

# Git 快速命令行脚本
# 用法：./git-quick.sh <命令> [参数]

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

print_info() { echo -e "${BLUE}[INFO]${NC} $1"; }
print_success() { echo -e "${GREEN}[✓]${NC} $1"; }
print_error() { echo -e "${RED}[✗]${NC} $1"; }

usage() {
    echo "用法：$0 <命令> [参数]"
    echo ""
    echo "命令列表:"
    echo "  s, status          - 查看状态"
    echo "  l, log [n]         - 查看日志 (默认 10 条)"
    echo "  a, add             - 添加所有文件"
    echo "  c, commit <msg>    - 提交更改"
    echo "  p, push [branch]   - 推送到远程"
    echo "  pl, pull [branch]  - 拉取远程代码"
    echo "  cp, commit-push <msg> - 一键 commit+push"
    echo "  co, checkout <branch> - 切换分支"
    echo "  cb, create-branch <name> [base] - 创建新分支"
    echo "  db, delete-branch <name> [-f] - 删除分支"
    echo "  m, merge <branch>  - 合并分支"
    echo "  r, revert          - 撤销最后一次提交"
    echo "  rs, reset <target> [--soft|--mixed|--hard] - 重置"
    echo "  t, tag <name> [msg] - 创建标签"
    echo "  tp, tag-push [tag] - 推送标签"
    echo "  d, diff            - 查看差异"
    echo "  st, stash          - 暂存更改"
    echo "  u, undo <n>        - 撤销最近 n 次提交 (--hard 会丢弃更改)"
    echo "  h, help            - 显示帮助"
    echo ""
    echo "示例:"
    echo "  $0 cp \"修复 bug\"     # 一键提交并推送"
    echo "  $0 cb feature-x main  # 基于 main 创建 feature-x 分支"
    echo "  $0 u 3               # 撤销最近 3 次提交"
    exit 1
}

# 撤销最近 n 次提交
undo_commits() {
    local n="${1:-1}"
    local mode="${2:---soft}"
    
    print_info "撤销最近 $n 次提交 ($mode)..."
    git reset $mode HEAD~$n
    print_success "已撤销 $n 次提交"
    git status -s
}

# 主逻辑
if [ $# -lt 1 ]; then
    usage
fi

cmd="$1"
shift

case "$cmd" in
    s|status)
        git status
        ;;
    l|log)
        n="${1:-10}"
        git log --oneline -$n
        ;;
    a|add)
        git add -A
        print_success "已添加所有文件"
        git status -s
        ;;
    c|commit)
        msg="$1"
        if [ -z "$msg" ]; then
            print_error "提交信息不能为空"
            exit 1
        fi
        git commit -m "$msg"
        print_success "提交完成"
        ;;
    p|push)
        branch="${1:-$(git branch --show-current)}"
        git push -u origin "$branch"
        print_success "推送完成"
        ;;
    pl|pull)
        branch="${1:-$(git branch --show-current)}"
        git pull origin "$branch"
        print_success "拉取完成"
        ;;
    cp|commit-push)
        msg="$1"
        if [ -z "$msg" ]; then
            print_error "提交信息不能为空"
            exit 1
        fi
        git add -A
        git commit -m "$msg"
        git push -u origin "$(git branch --show-current)"
        print_success "完成"
        ;;
    co|checkout)
        branch="$1"
        if [ -z "$branch" ]; then
            print_error "分支名不能为空"
            exit 1
        fi
        git checkout "$branch"
        print_success "已切换到 $branch"
        ;;
    cb|create-branch)
        name="$1"
        base="${2:-$(git branch --show-current)}"
        if [ -z "$name" ]; then
            print_error "分支名不能为空"
            exit 1
        fi
        git checkout -b "$name" "$base"
        print_success "已创建分支 $name (基于 $base)"
        ;;
    db|delete-branch)
        name="$1"
        force="${2:-}"
        if [ -z "$name" ]; then
            print_error "分支名不能为空"
            exit 1
        fi
        flag="-d"
        [ "$force" = "-f" ] && flag="-D"
        git branch $flag "$name"
        print_success "已删除分支 $name"
        ;;
    m|merge)
        branch="$1"
        if [ -z "$branch" ]; then
            print_error "分支名不能为空"
            exit 1
        fi
        git merge "$branch"
        print_success "合并完成"
        ;;
    r|revert)
        git reset --soft HEAD~1
        print_success "已撤销最近一次提交"
        git status -s
        ;;
    rs|reset)
        target="$1"
        mode="${2:---mixed}"
        if [ -z "$target" ]; then
            print_error "目标版本不能为空"
            exit 1
        fi
        git reset "$mode" "$target"
        print_success "已重置到 $target"
        ;;
    t|tag)
        name="$1"
        msg="$2"
        if [ -z "$name" ]; then
            print_error "标签名不能为空"
            exit 1
        fi
        if [ -n "$msg" ]; then
            git tag -a "$name" -m "$msg"
        else
            git tag "$name"
        fi
        print_success "已创建标签 $name"
        ;;
    tp|tag-push)
        tag="$1"
        if [ -z "$tag" ]; then
            git push origin --tags
            print_success "已推送所有标签"
        else
            git push origin "$tag"
            print_success "已推送标签 $tag"
        fi
        ;;
    d|diff)
        git diff
        ;;
    st|stash)
        echo "1) 保存暂存  2) 查看列表  3) 恢复  4) 应用  5) 删除"
        read -p "选择: " choice
        case $choice in
            1) git stash save "${2:-}";;
            2) git stash list;;
            3) git stash pop;;
            4) git stash apply;;
            5) git stash drop;;
            *) print_error "无效选择"; exit 1;;
        esac
        ;;
    u|undo)
        n="${1:-1}"
        mode="${2:---soft}"
        undo_commits "$n" "$mode"
        ;;
    h|help)
        usage
        ;;
    *)
        print_error "未知命令：$cmd"
        usage
        ;;
esac
