# Exp 3：x86-64 栈对齐与 SSE

这个记录验证 System V AMD64 ABI 的栈对齐规则，并观察 `force_align_arg_pointer` 的函数序言。

## 命令

```bash
make exp3-64
./bin/alignment64 probe
./bin/alignment64 normal
./bin/alignment64 misalign
./bin/alignment64 force
./bin/alignment64 bench 1000000
gdb -q -batch -x scripts/exp3_entry_measure.gdb
objdump -d -Mintel bin/alignment64
```

## 本机实测

| 项目 | 结果 |
| --- | --- |
| `abi_probe` 原始入口 | `%rsp=0x7fffffffe248`，`%rsp & 0xf = 0x8` |
| `abi_probe` 函数体内 | `%rsp & 0xf = 0x0` |
| `normal` | 正常返回 |
| `misalign` | 未崩溃 |
| `force` | 正常返回 |
| `bench normal` | 1000000 次，约 `6.59` cycles/call |
| `bench force_align_arg_pointer` | 1000000 次，约 `6.56` cycles/call |

## 图

```text
调用者执行 call 前：
  rsp % 16 == 0
  +------------------+
  | caller stack     |
  +------------------+ <- rsp

callee 原始入口：
  rsp % 16 == 8
  +------------------+
  | return address   |
  +------------------+ <- rsp

callee 序言后：
  push rbp / sub rsp, N / and rsp, -16
  局部对象或后续调用重新满足 16 字节对齐
```

## 反汇编要点

```text
sse_vulnerable:
  push rbp
  mov  rbp,rsp
  sub  rsp,0x40
  movaps XMMWORD PTR [rbp-0x30],xmm0

sse_force_aligned:
  push rbp
  mov  rbp,rsp
  and  rsp,0xfffffffffffffff0
  sub  rsp,0x40
  movaps XMMWORD PTR [rsp+0x10],xmm0
```

## 分析

函数原始入口 `%rsp & 0xf == 8` 是 ABI 的正常状态，因为 `call` 已经压入 8 字节返回地址。函数体内看到 `%rsp & 0xf == 0`，说明序言已经恢复了适合局部对象和后续调用的对齐状态。

本机 `misalign` 未崩溃，原因需要结合反汇编解释：当前生成代码使用 `rbp` 作为局部对象基址，访问点仍可能落在对齐地址上。`force_align_arg_pointer` 的差异很明确，它生成了 `and rsp, 0xfffffffffffffff0`，用于修复不可信入口对齐。
