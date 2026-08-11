from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import pandas as pd
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "reports" / "data"
OUT = ROOT / "reports" / "figures"
SKILL_SCRIPTS = Path.home() / ".codex" / "skills" / "scipilot-figure-skill" / "scripts"
if SKILL_SCRIPTS.exists():
    sys.path.insert(0, str(SKILL_SCRIPTS))

try:
    from export_figure import export_figure
except Exception:  # pragma: no cover
    export_figure = None

PALETTE = {
    "blue": "#0072B2",
    "orange": "#E69F00",
    "green": "#009E73",
    "red": "#D55E00",
    "purple": "#CC79A7",
    "sky": "#56B4E9",
    "gray": "#6B7280",
    "dark": "#1F2937",
}


def setup_style() -> None:
    cjk_candidates = [
        "Noto Sans CJK SC",
        "Source Han Sans SC",
        "Microsoft YaHei",
        "SimHei",
        "SimSun",
        "Arial Unicode MS",
    ]
    available = {f.name for f in fm.fontManager.ttflist}
    chosen = next((font for font in cjk_candidates if font in available), "DejaVu Sans")
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": [chosen, "DejaVu Sans"],
            "axes.unicode_minus": False,
            "figure.dpi": 150,
            "savefig.dpi": 300,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.linewidth": 0.8,
            "axes.labelsize": 9,
            "axes.titlesize": 10,
            "xtick.labelsize": 8,
            "ytick.labelsize": 8,
            "legend.fontsize": 8,
            "lines.linewidth": 1.6,
            "lines.markersize": 5,
        }
    )


def save(fig: plt.Figure, name: str, size: tuple[float, float]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    if export_figure is not None:
        export_figure(
            fig,
            str(OUT / name),
            formats=["png", "svg", "pdf"],
            dpi=300,
            size_inches=size,
            grayscale_preview=True,
            tight=True,
            pad_inches=0.04,
        )
    else:
        fig.set_size_inches(*size)
        for ext in ["png", "svg", "pdf"]:
            fig.savefig(OUT / f"{name}.{ext}", dpi=300, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)


def add_panel_label(ax: plt.Axes, label: str) -> None:
    ax.text(-0.15, 1.08, label, transform=ax.transAxes, fontsize=11, fontweight="bold", va="top")


def fmt_bytes(x: float, _pos=None) -> str:
    if x >= 1024 * 1024:
        return f"{x / (1024 * 1024):.1f} MB"
    if x >= 1024:
        return f"{x / 1024:.0f} KB"
    return f"{x:.0f} B"


def draw_exp1() -> None:
    df = pd.read_csv(DATA / "exp1_stack_frames.csv")
    fig, ax = plt.subplots(figsize=(4.8, 3.2))
    ax.plot(df["level"], df["rbp_offset_bytes"], marker="o", color=PALETTE["blue"], label="rbp 相对下降")
    ax.plot(df["level"], df["rsp_offset_bytes"], marker="s", linestyle="--", color=PALETTE["orange"], label="rsp 相对下降")
    for _, row in df.iterrows():
        ax.annotate(
            row["ret_hex"],
            (row["level"], row["rbp_offset_bytes"]),
            textcoords="offset points",
            xytext=(0, 9),
            ha="center",
            fontsize=7,
            color=PALETTE["dark"],
        )
    ax.set_title("Exp1：fact64 递归帧地址下降")
    ax.set_xlabel("递归层级")
    ax.set_ylabel("相对首帧下降量（字节）")
    ax.set_xticks(df["level"])
    ax.set_ylim(-8, 112)
    ax.grid(axis="y", color="#E5E7EB", linewidth=0.8)
    ax.legend(frameon=False, loc="upper left")
    ax.text(0.98, 0.05, "每层 Δ=48 B", transform=ax.transAxes, ha="right", va="bottom", fontsize=8, color=PALETTE["blue"])
    fig.tight_layout()
    save(fig, "exp1_stack_frame_growth", (4.8, 3.2))


def draw_exp2() -> None:
    df = pd.read_csv(DATA / "exp2_dfs_memory.csv")
    completed = df[df["status"] == "completed"].copy()
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.2), gridspec_kw={"width_ratios": [1, 1.1]})

    ax = axes[0]
    labels = ["递归帧", "显式栈元素"]
    values = [95.98, 8]
    colors = [PALETTE["red"], PALETTE["green"]]
    bars = ax.bar(labels, values, color=colors, width=0.58)
    for bar, value in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, value + 3, f"{value:g} B", ha="center", va="bottom", fontsize=8)
    ax.set_title("单层状态开销")
    ax.set_ylabel("字节 / 层或元素")
    ax.set_ylim(0, 115)
    ax.grid(axis="y", color="#E5E7EB", linewidth=0.8)
    add_panel_label(ax, "a")

    ax = axes[1]
    depth_labels = ["递归 DFS\n已崩溃输入", "迭代 DFS\n已通过输入"]
    depths = [20000, 100000]
    bars = ax.bar(depth_labels, depths, color=[PALETTE["red"], PALETTE["green"]], width=0.58)
    for bar, value, note in zip(bars, depths, ["段错误", "正常完成"]):
        ax.text(bar.get_x() + bar.get_width() / 2, value + 3000, f"{value}\n{note}", ha="center", va="bottom", fontsize=8)
    ax.set_title("1 MB 系统栈限制下的深度结果")
    ax.set_ylabel("链状树深度")
    ax.set_ylim(0, 112000)
    ax.grid(axis="y", color="#E5E7EB", linewidth=0.8)
    add_panel_label(ax, "b")

    fig.suptitle("Exp2：递归 DFS 与显式栈 DFS 的空间边界", y=1.04, fontsize=11, fontweight="bold")
    fig.tight_layout()
    save(fig, "exp2_dfs_memory_boundary", (7.2, 3.2))


def draw_exp3() -> None:
    align = pd.read_csv(DATA / "exp3_rsp_alignment.csv")
    cycles = pd.read_csv(DATA / "exp3_cycles.csv")
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.2))

    ax = axes[0]
    labels = ["原始入口", "函数体内"]
    values = align["rsp_mod16"].tolist()
    bars = ax.bar(labels, values, color=[PALETTE["purple"], PALETTE["blue"]], width=0.58)
    for bar, value in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, value + 0.35, f"0x{int(value):x}", ha="center", va="bottom", fontsize=8)
    ax.axhline(0, color=PALETTE["gray"], linewidth=0.8)
    ax.set_title("rsp 低 4 位")
    ax.set_ylabel("rsp & 0xf")
    ax.set_ylim(0, 10)
    ax.grid(axis="y", color="#E5E7EB", linewidth=0.8)
    add_panel_label(ax, "a")

    ax = axes[1]
    c = cycles[cycles["variant"].isin(["normal", "force_align_arg_pointer"])].copy()
    labels = ["normal", "force_align\narg_pointer"]
    vals = c["cycles_per_call"].astype(float).tolist()
    bars = ax.bar(labels, vals, color=[PALETTE["blue"], PALETTE["orange"]], width=0.58)
    for bar, value in zip(bars, vals):
        ax.text(bar.get_x() + bar.get_width() / 2, value + 0.05, f"{value:.2f}", ha="center", va="bottom", fontsize=8)
    ax.set_title("SSE 调用周期对比")
    ax.set_ylabel("cycles / call")
    ax.set_ylim(6.2, 6.85)
    ax.grid(axis="y", color="#E5E7EB", linewidth=0.8)
    ax.text(0.98, 0.06, "misalign：本机未崩溃", transform=ax.transAxes, ha="right", va="bottom", fontsize=7, color=PALETTE["gray"])
    add_panel_label(ax, "b")

    fig.suptitle("Exp3：x86-64 ABI 对齐与强制对齐成本", y=1.04, fontsize=11, fontweight="bold")
    fig.tight_layout()
    save(fig, "exp3_alignment_and_cycles", (7.2, 3.2))


def draw_exp4() -> None:
    df = pd.read_csv(DATA / "exp4_fib_stack.csv")
    ordered = df.sort_values("frame", ascending=False).copy()
    labels = [f"fib({int(n)})" for n in ordered["n"]]
    offsets = ordered["rbp_offset_bytes"].tolist()
    fig, ax = plt.subplots(figsize=(4.8, 3.2))
    ax.plot(labels, offsets, marker="o", color=PALETTE["green"])
    for label, offset, ret in zip(labels, offsets, ordered["ret_hex"]):
        ax.annotate(ret, (label, offset), textcoords="offset points", xytext=(0, 9), ha="center", fontsize=7)
    ax.set_title("Exp4：fib(4) 当前调用路径的栈帧位置")
    ax.set_xlabel("当前 backtrace 路径（调用者 → 被调用者）")
    ax.set_ylabel("相对 fib(4) 帧下降量（字节）")
    ax.set_ylim(-8, 112)
    ax.grid(axis="y", color="#E5E7EB", linewidth=0.8)
    ax.text(0.02, 0.92, "当前路径：fib(4) → fib(3) → fib(1)", transform=ax.transAxes, fontsize=8, color=PALETTE["dark"])
    fig.tight_layout()
    save(fig, "exp4_fib_live_stack", (4.8, 3.2))


def draw_overview() -> None:
    exp1 = pd.read_csv(DATA / "exp1_stack_frames.csv")
    exp4 = pd.read_csv(DATA / "exp4_fib_stack.csv").sort_values("frame", ascending=False)
    fig, axes = plt.subplots(2, 2, figsize=(7.2, 5.4))

    ax = axes[0, 0]
    ax.plot(exp1["level"], exp1["rbp_offset_bytes"], marker="o", color=PALETTE["blue"])
    ax.set_title("Exp1 fact64 栈帧下降")
    ax.set_xlabel("递归层级")
    ax.set_ylabel("下降量（B）")
    ax.set_xticks(exp1["level"])
    ax.set_ylim(-8, 112)
    ax.grid(axis="y", color="#E5E7EB")
    add_panel_label(ax, "a")

    ax = axes[0, 1]
    bars = ax.bar(["递归帧", "显式栈"], [95.98, 8], color=[PALETTE["red"], PALETTE["green"]], width=0.58)
    for bar, value in zip(bars, [95.98, 8]):
        ax.text(bar.get_x() + bar.get_width() / 2, value + 3, f"{value:g} B", ha="center", fontsize=8)
    ax.set_title("Exp2 单层状态开销")
    ax.set_ylabel("字节")
    ax.set_ylim(0, 115)
    ax.grid(axis="y", color="#E5E7EB")
    add_panel_label(ax, "b")

    ax = axes[1, 0]
    ax.bar(["入口", "函数体"], [8, 0], color=[PALETTE["purple"], PALETTE["blue"]], width=0.58)
    ax.set_title("Exp3 rsp 对齐状态")
    ax.set_ylabel("rsp & 0xf")
    ax.set_ylim(0, 10)
    ax.grid(axis="y", color="#E5E7EB")
    add_panel_label(ax, "c")

    ax = axes[1, 1]
    labels = [f"fib({int(n)})" for n in exp4["n"]]
    ax.plot(labels, exp4["rbp_offset_bytes"], marker="o", color=PALETTE["green"])
    ax.set_title("Exp4 fib 当前路径")
    ax.set_ylabel("下降量（B）")
    ax.set_ylim(-8, 112)
    ax.grid(axis="y", color="#E5E7EB")
    add_panel_label(ax, "d")

    fig.suptitle("四个实验的核心结果数据", y=1.02, fontsize=12, fontweight="bold")
    fig.tight_layout()
    save(fig, "four_experiment_results", (7.2, 5.4))


def main() -> None:
    setup_style()
    draw_exp1()
    draw_exp2()
    draw_exp3()
    draw_exp4()
    draw_overview()


if __name__ == "__main__":
    main()
