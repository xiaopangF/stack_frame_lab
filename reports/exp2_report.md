# Exp 2：递归 DFS 与显式栈 DFS

这个记录用于比较深度链状树在递归遍历和显式栈遍历下的空间行为。

## 命令

```bash
make exp2-64
ulimit -s 1024
./bin/dfs_overflow64 rec 5000
./bin/dfs_overflow64 rec 20000
./bin/dfs_overflow64 iter 100000
```

也可以使用脚本：

```bash
scripts/run_exp2_stack_limit.sh 100000 1024
```

## 本机实测

| 模式 | 栈限制 | 深度 | 结果 | 关键输出 |
| --- | --- | --- | --- | --- |
| rec | 1024 KB | 5000 | 正常完成 | `frame-span=479904` B，约 `95.98` B/层 |
| rec | 1024 KB | 20000 | 段错误 | `Segmentation fault (core dumped)` |
| iter | 1024 KB | 100000 | 正常完成 | `visit_count=5000050000` |

## 图

```text
链状树输入：

root
 |
left
 |
left
 |
left
 |
...

递归 DFS：

高地址
main
 dfs_rec(node1)
  dfs_rec(node2)
   dfs_rec(node3)
    ...
     dfs_rec(nodeN)
低地址

显式栈 DFS：

heap stack array
+---------+---------+---------+-----+
| Node *  | Node *  | Node *  | ... |
+---------+---------+---------+-----+
```

## 分析

递归 DFS 的状态依赖线程系统栈。当前编译选项下，小深度测得单层递归开销约 95.98 字节；当深度提升到 20000 且栈限制为 1 MB 时，系统栈耗尽并段错误。

迭代 DFS 把待访问节点保存到堆上数组，64 位下单个 `Node *` 通常为 8 字节。对于链状树，这种方式避免了函数调用栈随树高线性膨胀，更容易控制内存上限。
