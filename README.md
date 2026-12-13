# Publication Figure Design (v5 Lean Skill)

轻量、可扩展的科研作图 Skill：**全局底线 + 模块化期刊/会议预设 (`venues/`) + 极简样式注入与成品校验 (`lib/`)**。

## 目录结构

```text
├── SKILL.md                  # Agent 入口：工作流 + 全局视觉底线
├── venues/                   # 可插拔期刊/会议规范（即插即用）
│   ├── _default/             # 通用默认
│   ├── _template/            # 新增期刊模板
│   ├── nature/               # Nature & 子刊
│   ├── acs/                  # ACS 系列
│   ├── rsc/                  # RSC 系列
│   ├── iop/                  # IOP 系列
│   └── ccf-a/                # CCF-A / ML 顶会 (ICML/NeurIPS/ICLR/CVPR)
├── lib/
│   ├── style.py              # apply_venue("nature", cols="double") 一行注入样式
│   └── check_fig.py          # 校验真实渲染图 (PDF/PNG/SVG) 的尺寸、DPI、字体与裁切
├── references/               # 精简实战参考（配色、编码与不确定性、TeX）
└── assets/anti-pattern-atlas/# 正反例对照图
```

## 快速用法

```python
from lib.style import apply_venue, venue_figsize

apply_venue("nature")  # 注入字体、字号、线宽、pdf.fonttype=42 等
fig, ax = plt.subplots(figsize=venue_figsize("nature", cols="double", aspect=0.45))
```

校验生成的成品图：

```powershell
& "D:\Anaconda\envs\piepaper\python.exe" lib/check_fig.py path/to/fig.pdf --venue nature --cols double
```

> 历史完整版（v4 编译器与评测框架）已完整备份在 Git 分支 `archive/v4-compiler` 与标签 `v4-compiler-archive`。
