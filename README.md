# Stack Frame Lab

A reproducible C/GDB project for measuring stack-frame layout, recursive state growth, explicit-stack traversal, and x86-64 ABI stack alignment.

本项目用小规模、可复现的 C 程序，把函数调用、递归、树遍历和 SIMD 对齐约束落到实际地址、反汇编和运行数据上。核心关注点不是语法示例，而是运行时状态如何在系统栈、堆和寄存器约定之间迁移。

![核心实测结论](reports/images/research_findings.svg)

## Key Findings

| Finding | Measurement | Interpretation |
| --- | --- | --- |
| Recursive calls form a linear frame chain | `fact64(3)` 中每层 `rbp/rsp` 下降 `0x30` = 48 B | 递归深度直接映射为线程栈上的活动记录数量 |
| Return addresses identify call sites | `fact` 递归返回地址为 `0x401196`，回到 `main` 为 `0x4011dc` | `call` 压入下一条指令地址，`ret` 用它恢复控制流 |
| Recursive DFS amplifies depth into stack pressure | 5000 层链状树约 `479904` B，约 `95.98` B/层 | 深度输入会把调用元数据放大成线性系统栈风险 |
| Explicit stack survives deeper traversal | 1 MB 系统栈限制下，迭代 DFS 深度 100000 正常完成 | 遍历状态迁移到堆上后，内存上限更可控 |
| AMD64 callee entry is offset by the return address | `abi_probe` 原始入口 `%rsp & 0xf = 0x8` | 调用前 16 字节对齐，`call` 压入 8 字节返回地址后进入 callee |
| Forced alignment is visible in code generation | `force_align_arg_pointer` 生成 `and rsp, 0xfffffffffffffff0` | 不可信入口栈对齐可由函数序言修复 |
| Backtrace is a live path, not the full recursion tree | `fib(4)` 断在 `fib(1)` 时路径为 `fib(1) <- fib(3) <- fib(4) <- main` | 已返回的调用节点不会继续存在于当前栈上 |

## Figures

### Recursive Frame Chain

![fact64 stack growth](reports/images/stack_growth.svg)

`fact64(3)` 的三层调用显示了稳定的帧间距：`rbp` 和 `rsp` 每层减少 48 B。相同递归调用点产生相同返回地址，说明返回地址可以直接用于定位控制流恢复位置。

### Recursion vs Explicit Stack

![DFS memory cost](reports/images/dfs_memory.svg)

链状二叉树把 DFS 深度推到节点数量级。递归版本把每层状态交给线程栈，当前构建下近似 95.98 B/层；显式栈版本只保存待访问节点指针，深度 100000 在 1 MB 系统栈限制下仍可完成。

### AMD64 Stack Alignment

![AMD64 ABI alignment](reports/images/abi_alignment.svg)

System V AMD64 ABI 的关键点是“调用前 16 字节对齐”，不是“callee 原始入口 16 字节对齐”。`call` 写入 8 字节返回地址后，callee 原始入口通常满足 `%rsp & 0xf = 0x8`；函数序言再恢复局部对象和后续调用所需的对齐状态。

### Call Tree vs Live Stack

![fib stack versus call tree](reports/images/fib_stack_tree.svg)

`fib(4)` 的完整调用树包含已经返回和即将执行的节点；GDB `bt` 只展示当前尚未返回的一条路径。这个差异解释了为什么递归“总调用次数”和“瞬时栈深度”不能混为一谈。

## Reproduce

Environment used for the recorded data:

| Item | Value |
| --- | --- |
| OS | WSL Ubuntu 24.04 |
| GCC | gcc 13.3.0 |
| GDB | GNU gdb 15.1 |
| Primary target | x86-64 Linux |

Build all 64-bit targets:

```bash
make all
```

Run the measurement scripts:

```bash
./bin/fact64 3
gdb -q -batch -x scripts/exp1_fact64_measure.gdb

ulimit -s 1024
./bin/dfs_overflow64 rec 5000
./bin/dfs_overflow64 rec 20000
./bin/dfs_overflow64 iter 100000

./bin/alignment64 probe
./bin/alignment64 normal
./bin/alignment64 misalign
./bin/alignment64 force
./bin/alignment64 bench 1000000
gdb -q -batch -x scripts/exp3_entry_measure.gdb

./bin/fib64 4
gdb -q -batch -x scripts/exp4_fib64_measure.gdb
```

32-bit targets are kept for cdecl-style stack inspection when multilib support is available:

```bash
sudo apt install gcc-multilib gdb
make all32
```

## Repository Layout

```text
stack_frame_lab/
  Makefile
  experiments/
    exp1_factorial/src/fact.c
    exp2_dfs_overflow/src/dfs_overflow.c
    exp3_alignment/src/alignment.c
    exp4_fibonacci/src/fib.c
  scripts/
    exp1_fact32.gdb
    exp1_fact64_measure.gdb
    exp3_alignment.gdb
    exp3_entry_measure.gdb
    exp4_fib32.gdb
    exp4_fib64_measure.gdb
    run_exp2_stack_limit.sh
  reports/
    images/*.svg
    exp*_report.md
```

## Notes

- Address values are build- and environment-dependent. The relationships between frame addresses, return addresses, and alignment states are the stable part.
- The `misalign` run may or may not crash on a given build. Interpret it together with `objdump -d -Mintel bin/alignment64`.
- `bin/` is intentionally ignored except for `.gitkeep`; generated binaries should be rebuilt locally.
