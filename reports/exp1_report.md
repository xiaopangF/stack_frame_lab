# Exp 1：递归阶乘栈帧观察

这个记录聚焦 `fact(3)` 在 64 位环境下的实际栈帧变化，同时保留 32 位偏移作为对照。

## 命令

```bash
make exp1-64
./bin/fact64 3
gdb -q -batch -x scripts/exp1_fact64_measure.gdb
```

32 位环境可用时：

```bash
make exp1-32
gdb -q -x scripts/exp1_fact32.gdb
```

## 本机实测

| 停止点 | n | rbp | rsp | 返回地址 `*(rbp+8)` | 帧间距 |
| --- | --- | --- | --- | --- | --- |
| stop1 | 3 | `0x7fffffffe260` | `0x7fffffffe240` | `0x4011dc` | baseline |
| stop2 | 2 | `0x7fffffffe230` | `0x7fffffffe210` | `0x401196` | `0x30` = 48 B |
| stop3 | 1 | `0x7fffffffe200` | `0x7fffffffe1e0` | `0x401196` | `0x30` = 48 B |

## 图

```text
高地址
main
  |
  | call fact(3), return address = 0x4011dc
  v
fact(3) rbp=0x7fffffffe260 rsp=0x7fffffffe240
  [rbp+8] return address = 0x4011dc
  [rbp+0] saved caller rbp
  [rbp-...] local / padding
  |
  | call fact(2), return address = 0x401196
  v
fact(2) rbp=0x7fffffffe230 rsp=0x7fffffffe210
  [rbp+8] return address = 0x401196
  [rbp+0] saved caller rbp
  [rbp-...] local / padding
  |
  | call fact(1), return address = 0x401196
  v
fact(1) rbp=0x7fffffffe200 rsp=0x7fffffffe1e0
低地址
```

## 分析

`rbp` 和 `rsp` 每深入一层都减少 `0x30`，说明本次编译下每层 `fact` 活动记录跨度为 48 字节。`fact(2)` 与 `fact(1)` 的返回地址相同，都是递归调用点之后的下一条指令；`fact(3)` 返回到 `main`，因此返回地址不同。

x86-32 下参数会落在栈上，典型位置是 `[ebp+8]`；x86-64 System V 下前几个参数走寄存器，返回地址位于 `[rbp+8]`。

