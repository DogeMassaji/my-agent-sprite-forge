# Agent Sprite Forge — 静态像素图精简版

只保留**生成静态像素图**所需的两套 skill：

| Skill | 用途 | 生成方式 |
| --- | --- | --- |
| [`generate2dsprite`](skills/generate2dsprite/SKILL.md) | 静态主图（master still）、1x 像素精灵、角色批次、姿势、视角、调色板、像素网格还原、逐格修图与 QA | 由 agent 自带的图片工具（如 Codex `image_gen` / Grok 原生工具）画图，脚本做抠图、网格读取和像素化；**不走任何 API 路由或密钥** |
| [`codeart2d`](skills/codeart2d/SKILL.md) | 代码绘制的静态像素图（PixelSpec）与扁平矢量图（portable SVG），带像素 QA | 纯代码渲染，不调用任何图片模型 |

已经彻底删除：视频/动作生成、角色动画与 spritesheet 导出、地图与可玩网页、HD-2D/Blender、API 路由层与
密钥/账单/服务商适配、游戏引擎导出、运行时 JS、展示素材和旧文档。

## 部署到 DSH 项目（仅项目级，禁止全局）

DSH 会从项目根目录（最近的含 `.git` 的祖先目录，没有仓库时就是当前目录）的 `.dsh/skills` 发现项目级技能。
本仓库提供一个只针对 DSH 的部署脚本，**必须显式指定项目路径**，用 `uv` 把运行依赖装进该项目的
`.dsh/venv`，并把技能复制到 `<项目>/.dsh/skills/`；不会写入 `~/.dsh`、`~/.agents` 或任何全局 Python 环境。

```bash
# 在本仓库根目录执行；<项目路径> 必填
uv run --no-project python tools/deploy_dsh.py /path/to/your/project
```

脚本会：

1. 要求并校验项目路径；拒绝用户家目录、`~/.dsh`、`~/.agents`、`$DSH_HOME`、`$AGENTS_HOME` 等全局位置；
   如果传入的是 git 仓库的子目录，会拒绝并提示应使用的项目根目录。
2. 用 `uv venv` 创建 `<项目>/.dsh/venv`，再用 `uv pip install --python <项目>/.dsh/venv/...`
   安装 `requirements.txt` 和 `requirements-codeart.txt`（可用 `--without-svg` 跳过 resvg-py）。
3. 将 `skills/` 下的技能复制到 `<项目>/.dsh/skills/`；已有同名技能会先备份到
   `<项目>/.dsh/skills-backup-<UTC时间>/`，再替换，并写出 `.agent-sprite-forge.deploy.json`。
   部署副本中的命令示例会自动指向 `<项目>/.dsh/venv` 的解释器，直接按 SKILL.md 执行即可，无需手工激活环境。

可选参数：

```bash
uv run --no-project python tools/deploy_dsh.py /path/to/your/project --skills generate2dsprite
uv run --no-project python tools/deploy_dsh.py /path/to/your/project --without-svg
```

部署完成后在目标项目新开一个 DSH 会话，即可看到 `generate2dsprite` 与 `codeart2d` 技能。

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
tools/                     deploy_dsh.py（DSH 项目级 uv 部署）、install_skills.py、vendor_sync.py
tests/                     静态功能的测试与最小 fixtures
requirements*.txt          Python 依赖
```

## 测试

```bash
uv run --no-project --with-requirements requirements-dev.txt python -m pytest -q
```

SVG 渲染相关测试需要 `requirements-codeart.txt` 中的 `resvg-py`，否则自动跳过。
