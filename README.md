# Stack Frame Lab: 栈帧结构、调用约定与递归/树遍历

本仓库用于“专题三：底层栈帧机制与递归数据结构实践”。实验把计算机组成原理中的运行时栈、调用约定、栈对齐，与数据结构中的递归、显式栈和树遍历放在同一套可执行材料中验证。

建议环境：Linux x86-64、GCC 13+、GDB 14+。Windows 用户建议在 WSL Ubuntu 中运行。

## 本机实测环境

本 README 已填入一次本机实测数据，环境如下：

| 项目 | 实测值 |
| --- | --- |
| OS | WSL Ubuntu 24.04 |
| GCC | gcc 13.3.0 |
| GDB | GNU gdb 15.1 |
| 64 位目标 | 已编译并实测通过 |
| 32 位目标 | 当前缺少 multilib，`make all32` 失败 |
| 32 位失败原因 | `/usr/include/stdio.h: fatal error: bits/libc-header-start.h: No such file or directory` |

32 位实验仍保留在仓库中，因为它最适合教学观察 cdecl 参数压栈、`[ebp+4]` 返回地址和 `[ebp+8]` 第一个参数。若要复测 32 位版本，先在 WSL 中安装：

```bash
sudo apt install gcc-multilib gdb
```

## 目录结构

```text
stack_frame_lab/
  Makefile
  bin/                         # 编译产物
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
    exp1_report.md
    exp2_report.md
    exp3_report.md
    exp4_report.md
    checklist.md
```

## 编译与运行

64 位实验：

```bash
make all
```

32 位实验：

```bash
make all32
```

常用目标：

```bash
make exp1-32 exp1-64
make exp2-64
make exp3-64
make exp4-32 exp4-64
make clean
```

## 总体结论

| 主题 | 结论 | 本机实测支撑 |
| --- | --- | --- |
| 栈增长方向 | 递归深入时，栈地址向低地址移动 | `fact64` 三层递归中 `rbp` 每层减少 `0x30`，`rsp` 每层减少 `0x30` |
| 返回地址 | `call` 把下一条指令地址压入栈，`ret` 取出它恢复控制流 | `fact64` 中递归返回地址为 `0x401196`，回到 `main` 的返回地址为 `0x4011dc` |
| 递归开销 | 递归深度线性消耗线程系统栈 | Exp2 深度 5000 时帧跨度约 `479904` 字节，约 `95.98` 字节/层 |
| 爆栈 | 系统栈限制足够小时，深递归会段错误 | `ulimit -s 1024` 后递归 DFS 深度 20000 触发 `Segmentation fault` |
| 显式栈 | 堆上显式栈能把遍历状态从系统栈移出 | 迭代 DFS 深度 100000 正常完成，`visit_count=5000050000` |
| x86-64 对齐 | System V AMD64 中函数原始入口通常 `%rsp & 0xf == 8` | `abi_probe` 原始入口 `%rsp=0x7fffffffe248`，低 4 位为 `0x8` |
| 函数体对齐 | 函数序言后局部访问点可恢复 16 字节对齐 | `alignment64 probe` 函数体内输出 `%rsp & 0xf=0x0` |
| 强制对齐 | `force_align_arg_pointer` 会生成入口修复代码 | 反汇编中 `sse_force_aligned` 有 `and rsp, 0xfffffffffffffff0` |
| 调用树与调用栈 | 调用树描述全部调用，`bt` 只显示当前未返回路径 | `fib(4)` 断在 `fib(1)` 时栈为 `fib(1) <- fib(3) <- fib(4) <- main` |

## Exp 1：递归阶乘栈帧微距观察

目标：观察递归调用时的栈向下增长、返回地址保存位置和帧指针链。

运行：

```bash
make exp1-64
./bin/fact64 3
gdb -q -batch -x scripts/exp1_fact64_measure.gdb
```

本机输出摘要：

| 停止点 | n | rbp | rsp | 返回地址 `*(rbp+8)` | 与上一层 rbp 差值 |
| --- | --- | --- | --- | --- | --- |
| stop1 | 3 | `0x7fffffffe260` | `0x7fffffffe240` | `0x4011dc` | baseline |
| stop2 | 2 | `0x7fffffffe230` | `0x7fffffffe210` | `0x401196` | `0x30` = 48 B |
| stop3 | 1 | `0x7fffffffe200` | `0x7fffffffe1e0` | `0x401196` | `0x30` = 48 B |

GDB backtrace：

```text
#0 fact(n=1)
#1 fact(n=2) return to 0x401196
#2 fact(n=3) return to 0x401196
#3 main(...) return to 0x4011dc
```

64 位实测栈图：

```text
高地址
main frame
  |
  | call fact(3), return address = 0x4011dc
  v
fact(3) rbp=0x7fffffffe260 rsp=0x7fffffffe240
  [rbp+8] return address = 0x4011dc
  [rbp+0] saved caller rbp
  [rbp-...] local = 3 / padding
  |
  | call fact(2), return address = 0x401196
  v
fact(2) rbp=0x7fffffffe230 rsp=0x7fffffffe210
  [rbp+8] return address = 0x401196
  [rbp+0] saved caller rbp
  [rbp-...] local = 2 / padding
  |
  | call fact(1), return address = 0x401196
  v
fact(1) rbp=0x7fffffffe200 rsp=0x7fffffffe1e0
  [rbp+8] return address = 0x401196
  [rbp+0] saved caller rbp
  [rbp-...] local = 1 / padding
低地址
```

32 位教学对照图：

```text
高地址
        +-------------------------------+
ebp+8   | 第一个参数 n                   |
        +-------------------------------+
ebp+4   | 返回地址 saved eip             | <- ret 使用
        +-------------------------------+
ebp+0   | 保存的 caller ebp              | <- 帧指针链
        +-------------------------------+
ebp-4   | 局部变量 local                 |
        +-------------------------------+
低地址  esp 指向当前帧内更低地址处
```

分析结论：

1. 本机 `fact64` 每深入一层递归，`rbp` 与 `rsp` 都减少 `0x30`，验证栈向低地址增长。
2. `fact(2)` 和 `fact(1)` 的返回地址相同，都是递归调用点 `call fact` 后的下一条指令。
3. `fact(3)` 返回到 `main`，因此返回地址不同。

## Exp 2：递归 DFS 与显式栈 DFS 压力测试

目标：构造深度链状二叉树，对比递归 DFS 与堆上显式栈 DFS 的空间行为。

运行：

```bash
make exp2-64
ulimit -s 1024
./bin/dfs_overflow64 rec 5000
./bin/dfs_overflow64 rec 20000
./bin/dfs_overflow64 iter 100000
```

本机输出摘要：

| 模式 | 栈限制 | 深度 | 结果 | 关键数据 |
| --- | --- | --- | --- | --- |
| rec | 1024 KB | 5000 | 正常完成 | `frame-span=479904` B，约 `95.98` B/层 |
| rec | 1024 KB | 20000 | 段错误 | `Segmentation fault (core dumped)` |
| iter | 1024 KB | 100000 | 正常完成 | `visit_count=5000050000` |

链状树输入：

```text
root
 |
left
 |
left
 |
left
 |
...
```

递归 DFS 的系统栈状态：

```text
高地址
main
 dfs_rec(node1)
  dfs_rec(node2)
   dfs_rec(node3)
    dfs_rec(node4)
     ...
      dfs_rec(nodeN)  <- 深度越大，越接近系统栈上限
低地址
```

迭代 DFS 的堆上显式栈：

```text
heap stack array
+---------+---------+---------+---------+-----+
| Node *  | Node *  | Node *  | Node *  | ... |
+---------+---------+---------+---------+-----+
```

分析结论：

1. 本机递归 DFS 的单层栈帧近似 `95.98` 字节，比单个 `Node *` 的 8 字节大得多。
2. 链状树高度等于节点数，是递归 DFS 的极端压力输入。
3. 迭代版把遍历状态放到堆上显式数组，不再让系统栈随树深度线性增长，因此深度 100000 正常完成。

## Exp 3：x86-64 栈对齐与 SSE

目标：验证 System V AMD64 ABI 的 16 字节对齐规则，并观察故意破坏对齐与强制修复的差异。

运行：

```bash
make exp3-64
./bin/alignment64 probe
./bin/alignment64 normal
./bin/alignment64 misalign
./bin/alignment64 force
./bin/alignment64 bench 1000000
gdb -q -batch -x scripts/exp3_entry_measure.gdb
```

本机输出摘要：

| 项目 | 实测结果 |
| --- | --- |
| 原始函数入口 `abi_probe` | `%rsp=0x7fffffffe248`，`%rsp & 0xf = 0x8` |
| 函数体内 `abi_probe` | `%rsp=0x7fffd67ffdb0`，`%rsp & 0xf = 0x0` |
| `normal` | 正常返回 |
| `misalign` | 本机未崩溃，输出提示需看反汇编 |
| `force` | 正常返回 |
| `bench normal` | 1000000 次，约 `6585893` cycles，约 `6.59` cycles/call |
| `bench force_align_arg_pointer` | 1000000 次，约 `6564490` cycles，约 `6.56` cycles/call |

调用前后对齐关系：

```text
调用者执行 call 前：
  rsp % 16 == 0
  +------------------+
  | caller stack     |
  +------------------+ <- rsp

call 压入 8 字节返回地址后进入 callee：
  rsp % 16 == 8
  +------------------+
  | return address   |
  +------------------+ <- rsp

callee 序言后：
  push rbp / sub rsp, N / and rsp, -16
  让局部对象或后续调用重新满足 16 字节对齐要求
```

反汇编关键片段：

```text
sse_vulnerable:
  push rbp
  mov  rbp,rsp
  sub  rsp,0x40
  ...
  movaps XMMWORD PTR [rbp-0x30],xmm0

sse_force_aligned:
  push rbp
  mov  rbp,rsp
  and  rsp,0xfffffffffffffff0
  sub  rsp,0x40
  ...
  movaps XMMWORD PTR [rsp+0x10],xmm0
```

`movaps` 对齐示意：

```text
16 字节对齐地址：
0x...f0  +----+----+----+----+  movaps 正常

非 16 字节对齐地址：
0x...f8      +----+----+----+----+  movaps 可能 #GP/SIGSEGV
```

分析结论：

1. “调用前 `%rsp` 16 字节对齐”和“函数原始入口 `%rsp & 0xf == 8`”不矛盾，因为 `call` 会额外压入 8 字节返回地址。
2. 本机 `misalign` 未崩溃，不代表破坏 ABI 是安全行为。需要结合实际反汇编解释：`sse_vulnerable` 使用 `rbp` 建址，当前调用路径下 `rbp-0x30` 仍落在对齐地址上。
3. `force_align_arg_pointer` 的证据是 `and rsp, 0xfffffffffffffff0`，它主动把入口栈指针对齐后再访问局部 SSE 对象。
4. `bench` 两组周期数非常接近，本机这次实验没有体现显著性能差距；本实验更强调 ABI 正确性和反汇编证据。

## Exp 4：fib(4) 调用链与活动记录图

目标：用 `fib(4)` 对照“递归调用树”和“当前调用栈”，并绘制活动记录。

运行：

```bash
make exp4-64
./bin/fib64 4
gdb -q -batch -x scripts/exp4_fib64_measure.gdb
```

本机输出摘要：

| frame | 当前函数 | rbp | rsp | 返回地址 `*(rbp+8)` |
| --- | --- | --- | --- | --- |
| 0 | `fib(n=1)` | `0x7fffffffe200` | `0x7fffffffe1e0` | `0x4011af` |
| 1 | `fib(n=3)` | `0x7fffffffe230` | `0x7fffffffe210` | `0x40119f` |
| 2 | `fib(n=4)` | `0x7fffffffe260` | `0x7fffffffe240` | `0x401218` |

GDB backtrace：

```text
#0 fib(n=1)
#1 fib(n=3) at line 17, after fib(n-2)
#2 fib(n=4) at line 16, after fib(n-1)
#3 main(...)
```

`fib(4)` 完整调用树：

```text
fib(4)
+-- fib(3)
|   +-- fib(2)
|   +-- fib(1)
+-- fib(2)
```

断在 `fib(1)` 时的当前调用栈：

```text
高地址
main
 |
fib(4) rbp=0x7fffffffe260 ret=0x401218
 |
fib(3) rbp=0x7fffffffe230 ret=0x40119f
 |
fib(1) rbp=0x7fffffffe200 ret=0x4011af  <- 当前断点
低地址
```

活动记录偏移图：

```text
高地址
        +------------------------------+
rbp+8   | 返回地址 saved rip            |
        +------------------------------+
rbp+0   | 保存的 caller rbp             |
        +------------------------------+
rbp-4   | marker / a / b / result       |
        +------------------------------+
rbp-... | 对齐填充/临时值                |
        +------------------------------+
低地址
```

32 位教学对照偏移：

```text
高地址
        +------------------------------+
ebp+8   | 参数 n                        |
        +------------------------------+
ebp+4   | 返回地址 saved eip             |
        +------------------------------+
ebp+0   | 保存的 caller ebp              |
        +------------------------------+
ebp-4   | marker / a / b / result        |
        +------------------------------+
低地址
```

分析结论：

1. 调用树表示 `fib(4)` 总共会产生哪些调用；调用栈只表示当前尚未返回的一条路径。
2. 本机断在 `fib(1)` 时，当前路径为 `fib(1) <- fib(3) <- fib(4) <- main`。
3. `fib(3)` 的返回地址 `0x40119f` 与 `fib(1)` 的返回地址 `0x4011af` 不同，因为它们分别来自不同的递归调用点。

## 图示索引

| 图编号 | 对应实验 | 图名 | 图中信息 |
| --- | --- | --- | --- |
| 图 1 | Exp 1 | `fact(3)` 三层递归栈帧连续布局 | 地址方向、`rsp/rbp`、返回地址、保存帧指针、局部变量 |
| 图 2 | Exp 2 | 链状树与递归/迭代 DFS 状态对比 | 系统栈帧数量、显式栈元素大小、爆栈深度 |
| 图 3 | Exp 3 | x86-64 调用前后 16 字节对齐变化 | `call` 压入返回地址导致的 8 字节偏移，`and rsp,-16` 修复 |
| 图 4 | Exp 4 | `fib(4)` 调用树与当前调用栈对照 | 已返回节点、当前路径、每层活动记录 |

## 实测数据汇总表

| 实验 | 指标 | 本机测量值 | 结论 |
| --- | --- | --- | --- |
| Exp 1 | `fact(3)` 每层 `rbp/rsp` 差值 | `0x30` = 48 B | 栈向低地址增长 |
| Exp 1 | 递归调用返回地址 | `0x401196` | 返回地址是 `call fact` 后的下一条指令 |
| Exp 2 | 递归 DFS 小深度帧跨度 | 5000 层约 `479904` B | 单层近似 `95.98` B |
| Exp 2 | 递归 DFS 崩溃输入 | 1 MB 栈，深度 20000 | 系统栈耗尽导致段错误 |
| Exp 2 | 迭代 DFS 通过输入 | 1 MB 栈，深度 100000 | 显式栈更可控 |
| Exp 3 | 原始函数入口 `%rsp & 0xf` | `0x8` | 符合 System V AMD64 ABI |
| Exp 3 | 函数体内 `%rsp & 0xf` | `0x0` | 序言后恢复局部对齐 |
| Exp 3 | `misalign` | 未崩溃 | 本机路径未触发异常，需以反汇编解释 |
| Exp 3 | `force_align_arg_pointer` | 正常返回，有 `and rsp,-16` | 可修复不可信入口对齐 |
| Exp 4 | `fib(4)` 当前栈路径 | `fib(1) <- fib(3) <- fib(4) <- main` | `bt` 不是完整调用树 |


