# Agent Sprite Forge — 静态像素图精简版

只保留**生成静态像素图**所需的两套 skill：

| Skill | 用途 | 生成方式 |
| --- | --- | --- |
| [`generate2dsprite`](skills/generate2dsprite/SKILL.md) | 静态主图（master still）、1x 像素精灵、角色批次、姿势、视角、调色板、像素网格还原、逐格修图与 QA | 由 agent 自带的图片工具（如 Codex `image_gen` / Grok 原生工具）画图，脚本做抠图、网格读取和像素化；**不走任何 API 路由或密钥** |
| [`codeart2d`](skills/codeart2d/SKILL.md) | 代码绘制的静态像素图（PixelSpec）与扁平矢量图（portable SVG），带像素 QA | 纯代码渲染，不调用任何图片模型 |

已经彻底删除：视频/动作生成、角色动画与 spritesheet 导出、地图与可玩网页、HD-2D/Blender、API 路由层与
密钥/账单/服务商适配、游戏引擎导出、运行时 JS、展示素材和旧文档。

## 安装

```bash
git clone <this repo>
cd my-agent-sprite-forge
uv pip install -r requirements.txt          # 或 python -m pip install -r requirements.txt
uv run --no-project python tools/install_skills.py --apply --host codex   # claude / grok / agents 亦可
```

- 必需依赖：Python 3.10+、`numpy>=1.26`、`Pillow>=10.1`、`scipy>=1.11`。
- 只有 `codeart2d` 渲染 SVG 时才需要 `requirements-codeart.txt`（resvg-py），PixelSpec 不需要。
- 两个 skill 必须保持并列安装；`shared/` 是共享模块的规范副本，skill 内的是 vendored 副本，
  修改 `shared/` 后运行 `uv run --no-project python tools/vendor_sync.py --write` 同步。

## 怎么用

### 1. AI 生图 → 静态像素精灵（`generate2dsprite`）

```text
Use $generate2dsprite to write a hibit master-still prompt for a fox ranger, side view facing right.
```

1. `master_still.py prompt ...` 写出 `prompt.txt`、`spec.json`、`run.json`。
2. 用你自己的图片工具按 `prompt.txt` 和列出的参考图生成主图。
3. `master_still.py approve --run <dir> --still <chosen.png> --route host_image --output-dir <new>`
   抠图、裁切、按 class 构图输出 `master.png` / `master_rgba.png` / `master.json`。
4. `pixel_look.py ask-redraw --design <master dir> --height 64 --output-dir <ask>` 制作像素标尺并写出
   重绘 prompt；用图片工具生成后，`pixel_look.py redraw --image <take>.png --request <ask> --output-dir <new>`
   得到真正的 1x 像素精灵。
5. 也支持按参考图（`ask-master`/`master`）、同批角色（`ask-cast`/`cast`）、换姿势
   （`ask-pose`/`pose`）、换视角（`ask-view`/`view`）和 lineup 对齐检查。

### 2. 代码绘制静态像素图 / 矢量图（`codeart2d`）

```bash
uv run --no-project python skills/codeart2d/scripts/render_pixelspec.py \
  --spec skills/codeart2d/examples/gem.pixelspec.json \
  --output-dir out/gem-v1 --preview-scale 8 --strict-qc

uv run --no-project python skills/codeart2d/scripts/svg_render.py render \
  --svg skills/codeart2d/examples/potion-icons.svg \
  --palette skills/codeart2d/examples/palette.json \
  --output-dir out/potions-v1 --zoom 4
```

PixelSpec 支持静态图、多帧静态图与调色板变体；`pixel_qa.py` 可生成 1x/2x/4x 评审图并输出 QA 报告。

## 目录

```text
skills/generate2dsprite/   静态主图 + pixel look + finish/palette/pixel_reduce/pixel_edit
skills/codeart2d/          静态 PixelSpec + SVG 渲染 + pixel_qa
shared/                    共享模块与 JSON contracts 的规范副本
tools/                     install_skills.py（安装/漂移检查）、vendor_sync.py（共享副本同步）
tests/                     静态功能的测试与最小 fixtures
requirements*.txt          Python 依赖
```

## 测试

```bash
uv run --no-project --with-requirements requirements-dev.txt python -m pytest -q
```

SVG 渲染相关测试需要 `requirements-codeart.txt` 中的 `resvg-py`，否则自动跳过。
