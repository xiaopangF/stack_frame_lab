# 实验索引

这个目录保存个人实验记录，内容按项目复现实验和结论整理。

| 实验 | 记录文件 | 关注点 |
| --- | --- | --- |
| Exp 1 | `exp1_report.md` | 递归阶乘的栈增长、返回地址、帧指针链 |
| Exp 2 | `exp2_report.md` | 递归 DFS 爆栈、显式栈 DFS、单帧开销估算 |
| Exp 3 | `exp3_report.md` | System V AMD64 栈对齐、SSE `movaps`、强制对齐序言 |
| Exp 4 | `exp4_report.md` | `fib(4)` 当前调用栈、调用树与活动记录 |

## 维护口径

- `README.md` 放综合结论和本机实测摘要。
- `reports/*.md` 放单个实验的命令、关键输出和分析。
- `scripts/*.gdb` 放可复现的 GDB 自动化步骤。

