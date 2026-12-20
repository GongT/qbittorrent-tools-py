#!/usr/bin/env bash
# 开启 (E)errtrace、(e)errexit、(u)nounset 和 pipefail | inherit_errexit - subshell 继承 errexit | extglob nullglob globstar dotglob: 启用扩展模式、空匹配、递归和隐藏文件 | lastpipe: 在管道中最后一个命令在当前shell中执行 | shift_verbose: 参数shift越界报错
set -Eeuo pipefail
shopt -s inherit_errexit extglob nullglob globstar dotglob lastpipe shift_verbose

cd "$(dirname "$(realpath "${BASH_SOURCE[0]}")")/.."

export PYTHONSTARTUP2="${PYTHONSTARTUP:-}"
export PYTHONSTARTUP1="$(pwd)/repl/list.py"
export PYTHONSTARTUP="$(pwd)/repl/my.py"

for I in qbtools/func/*.py; do
	module_name=$(basename "$I" .py)
	if [[ $module_name == "__init__" ]]; then
		echo "from qbtools.func import *"
	else
		echo "from qbtools.func import $module_name"
	fi
done >"${PYTHONSTARTUP1}"

exec python3 -i
