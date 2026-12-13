# Venues (Journal & Conference Presets)

每个期刊/会议是一个独立目录，包含：
- `spec.yaml`（必需）：机器可读的硬规格（单/双栏宽度、最大高度、字号、字体、线宽、DPI、格式、子图标签风格）。
- `guide.md`（推荐）：该期刊/会议的审美习惯、排版细节与审稿避坑要点。
- `recipes/`（可选）：该期刊/会议专属的高质量绘图模板代码或配色脚本。

## 新增期刊/会议

1. 复制 `venues/_template/` 为 `venues/<name>/`。
2. 填写 `spec.yaml` 的官方硬参数（可包含 `variants` 用于子刊或不同会议，如 `neurips` / `icml`）。
3. 在 `guide.md` 补充实战要点。

## 融合外部 Skill（如 Nature skill / CCF-A skill）

将外部 Skill 拆解为三部分吸收，避免把整套繁琐流程塞回 `SKILL.md`：
1. **硬规格（宽/高/字号/DPI/格式）** → 合并进 `venues/<venue>/spec.yaml`。
2. **排版规范与审美避坑** → 合并进 `venues/<venue>/guide.md`。
3. **可复用代码范例与配色** → 放进 `venues/<venue>/recipes/`。
