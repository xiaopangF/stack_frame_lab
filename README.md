# 栈帧机制实测：技术帖配套仓库

这个仓库是栈帧、调用约定、递归爆栈与显式栈改写这篇技术帖的配套代码。它不做概念罗列，而是用几组很小的 C 程序，把函数调用时的 `rsp/rbp` 变化、返回地址、递归深度成本、链状树 DFS 爆栈、x86-64 栈对齐等问题落到可复现的数据、反汇编和结果图上。

核心问题只有一个：递归和函数调用到底在运行时留下了什么状态，这些状态什么时候会成为性能或稳定性边界。

![四个实验的核心结果数据](reports/figures/four_experiment_results.svg)

## 实测环境

| 项目 | 本次记录 |
| --- | --- |
| 系统 | WSL Ubuntu 24.04 |
| 编译器 | GCC 13.3.0 |
| 调试器 | GDB 15.1 |
| 主要目标 | x86-64 Linux |
| 编译选项 | `-g -O0 -fno-omit-frame-pointer -fno-inline -fno-optimize-sibling-calls -no-pie` |

地址值和周期数会受系统、编译器、ASLR、CPU 状态影响；这里更关注稳定关系：帧地址如何变化、返回地址指向哪里、栈对齐如何恢复、递归状态如何占用空间。

## 核心结论

| 现象 | 实测数据 | 解释 |
| --- | --- | --- |
| 递归调用形成线性栈帧链 | `fact64(3)` 中每层 `rbp/rsp` 下降 `0x30`，即 48 B | 递归深度会直接变成线程栈上的活动记录数量 |
| 返回地址能定位调用点 | 递归返回地址为 `0x401196`，回到 `main` 的返回地址为 `0x4011dc` | `call` 压入下一条指令地址，`ret` 依赖它恢复控制流 |
| 递归 DFS 会放大深度压力 | 链状树 5000 层约占 `479904` B，约 `95.98` B/层 | 深度输入会把函数调用元数据放大成线性系统栈风险 |
| 显式栈能绕开系统栈深度限制 | 1 MB 系统栈限制下，迭代 DFS 深度 100000 正常完成 | 遍历状态迁移到堆上后，内存上限更可控 |
| x86-64 函数入口有 8 字节偏移 | `abi_probe` 原始入口 `%rsp & 0xf = 0x8` | 调用前 16 字节对齐，`call` 再压入 8 字节返回地址 |
| 强制对齐能从序言中看出来 | `force_align_arg_pointer` 生成 `and rsp, 0xfffffffffffffff0` | 编译器会在函数入口修复不可信的栈对齐状态 |
| 调用树不等于当前调用栈 | `fib(4)` 断在 `fib(1)` 时路径为 `fib(1) <- fib(3) <- fib(4) <- main` | 已返回的递归节点不会继续存在于当前栈上 |

## 结果数据图

### 1. `fact64` 递归帧地址下降

![fact64 递归帧地址下降](reports/figures/exp1_stack_frame_growth.svg)

`fact64(3)` 的三层调用显示了稳定的帧间距：`rbp` 和 `rsp` 每层减少 48 B。相同递归调用点产生相同返回地址，因此返回地址可以直接用于反推控制流从哪里回来。

### 2. 递归 DFS 与显式栈 DFS 的空间边界

![递归 DFS 与显式栈 DFS 的空间边界](reports/figures/exp2_dfs_memory_boundary.svg)

链状二叉树把 DFS 深度推到节点数量级。递归版把每层状态交给线程栈，当前构建下近似 95.98 B/层；显式栈版只保存待访问节点指针，深度 100000 在 1 MB 系统栈限制下仍能跑完。

### 3. x86-64 ABI 对齐与强制对齐成本

![x86-64 ABI 对齐与强制对齐成本](reports/figures/exp3_alignment_and_cycles.svg)

System V AMD64 ABI 的重点是“调用前 16 字节对齐”，而不是“被调用函数原始入口 16 字节对齐”。`call` 写入 8 字节返回地址后，被调用函数原始入口通常满足 `%rsp & 0xf = 0x8`；函数序言再恢复局部对象和后续调用所需的对齐状态。

### 4. `fib(4)` 当前调用路径

![fib 当前调用路径](reports/figures/exp4_fib_live_stack.svg)

`fib(4)` 的完整调用树包含已经返回和即将执行的节点；GDB 的 `bt` 只展示当前尚未返回的一条路径。这也是分析递归时最容易混淆的点：总调用次数和瞬时栈深度不是一回事。

## 图和数据如何生成

绘图数据在 `reports/data/`，绘图脚本在 `scripts/generate_result_figures.py`。

```bash
python scripts/generate_result_figures.py
```

脚本会为每张图导出：

- `png`：技术帖直接引用
- `svg`：GitHub README 和网页引用
- `pdf`：排版或打印备用
- `_grayscale.png`：灰度预览，检查颜色在无彩色情况下是否仍可区分

## 复现实验命令

编译 64 位目标：

```bash
make all
```

运行栈帧测量：

```bash
./bin/fact64 3
gdb -q -batch -x scripts/exp1_fact64_measure.gdb
```

运行 DFS 压力测试：

```bash
ulimit -s 1024
./bin/dfs_overflow64 rec 5000
./bin/dfs_overflow64 rec 20000
./bin/dfs_overflow64 iter 100000
```

运行栈对齐实验：

```bash
./bin/alignment64 probe
./bin/alignment64 normal
./bin/alignment64 misalign
./bin/alignment64 force
./bin/alignment64 bench 1000000
gdb -q -batch -x scripts/exp3_entry_measure.gdb
objdump -d -Mintel bin/alignment64
```

运行斐波那契调用栈测量：

```bash
./bin/fib64 4
gdb -q -batch -x scripts/exp4_fib64_measure.gdb
```

32 位目标保留给 cdecl 参数压栈观察；如果系统有 multilib 支持，可以运行：

```bash
sudo apt install gcc-multilib gdb
make all32
```

## 仓库结构

```text
stack_frame_lab/
  Makefile
  experiments/
    exp1_factorial/src/fact.c
    exp2_dfs_overflow/src/dfs_overflow.c
    exp3_alignment/src/alignment.c
    exp4_fibonacci/src/fib.c
  scripts/
    generate_result_figures.py
    exp1_fact64_measure.gdb
    exp3_entry_measure.gdb
    exp4_fib64_measure.gdb
    run_exp2_stack_limit.sh
  reports/
    data/*.csv
    figures/*.{png,svg,pdf}
    exp*_report.md
```

## 补充说明

- `misalign` 不一定在每台机器上崩溃，需要结合 `objdump -d -Mintel bin/alignment64` 看实际访存地址是否仍然对齐。
- `bin/` 只保留 `.gitkeep`，可执行文件由本地 `make` 生成。

