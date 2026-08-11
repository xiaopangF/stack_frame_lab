# Exp 4：fib(4) 调用链与活动记录

这个记录对照 `fib(4)` 的完整调用树和 GDB 当前调用栈。

## 命令

```bash
make exp4-64
./bin/fib64 4
gdb -q -batch -x scripts/exp4_fib64_measure.gdb
```

32 位环境可用时：

```bash
make exp4-32
gdb -q -x scripts/exp4_fib32.gdb
```

## 本机实测

| frame | 当前函数 | rbp | rsp | 返回地址 `*(rbp+8)` |
| --- | --- | --- | --- | --- |
| 0 | `fib(n=1)` | `0x7fffffffe200` | `0x7fffffffe1e0` | `0x4011af` |
| 1 | `fib(n=3)` | `0x7fffffffe230` | `0x7fffffffe210` | `0x40119f` |
| 2 | `fib(n=4)` | `0x7fffffffe260` | `0x7fffffffe240` | `0x401218` |

## 图

完整调用树：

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
fib(1) rbp=0x7fffffffe200 ret=0x4011af
低地址
```

64 位活动记录偏移：

```text
高地址
        +------------------------------+
rbp+8   | 返回地址 saved rip            |
        +------------------------------+
rbp+0   | 保存的 caller rbp             |
        +------------------------------+
rbp-4   | marker / a / b / result       |
        +------------------------------+
低地址
```

## 分析

`fib(4)` 的调用树包含所有将会发生的调用；GDB `bt` 只显示当前尚未返回的一条路径。本次断在 `fib(1)`，当前路径是 `fib(1) <- fib(3) <- fib(4) <- main`。

`fib(3)` 的返回地址 `0x40119f` 与 `fib(1)` 的返回地址 `0x4011af` 不同，因为它们对应不同递归调用点之后的指令位置。
