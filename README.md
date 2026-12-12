# pixel-pipeline

**把高分辨率（尤其是 AI 生成的）美术图，变成干净的像素素材。**

English summary below · [Full English README](README.en.md)

AI 生成的「像素风」图通常是假像素：网格不对齐、边缘带抗锯齿噪点、每张图色板各飘各的、角色抠出来一圈白边。pixel-pipeline 是一组经过实际项目打磨的程序化工具，把这类图收拾成可直接进游戏/App 的像素资产：

- **逻辑像素降采样**：BOX 面积平均 + 中值去噪，或众数（mode）降采样保住平坦色块与硬边缘
- **共享色板**：多张参考图拼条做 median-cut 量化，背景与角色共用一套颜色语言；角色的标志色可加权保活
- **无白边精灵处理**：角落色抠图 / 色相带抠图 → 灰底预乘式降采样 → 二值化 Alpha，边缘不发毛
- **基线锁定画布**：角色脚底钉在固定基线、中心对齐，动画帧之间不漂移
- **机械门禁**：基线、高度带、二值 Alpha、色板大小四项自动检查，JSON 输出，CI 可直接拦
- **对比联系表**：新旧版本并排拼图，肉眼验收一眼看清

![demo](docs/demo.png)

## 快速开始

```bash
pip install Pillow
git clone https://github.com/suyuanzyk/pixel-pipeline.git
cd pixel-pipeline
python examples/make_demo.py demo-out   # 合成图跑通全管线，产出对比图
```

三条命令处理你自己的素材：

```bash
# 背景：降到 160x120 逻辑像素并放大预览
python -m pixel_pipeline.cli downsample bg.png bg-logical.png --width 160 --height 120 --method mode --upscale 640 480

# 共享色板：从参考图建 32 色色板并应用到一批图
python -m pixel_pipeline.cli palette ref1.png ref2.png --colors 32 --apply a.png b.png

# 角色：品红背景色相抠图 -> 48px 高 -> 64 画布基线锁定 -> 门禁检查
python -m pixel_pipeline.cli sprite char.png char-pixel.png --hue-key 290 330 --height 48 --canvas 64 64 60 32
```

## 为什么不用现成的「像素化」滤镜

普通像素化滤镜只做一件事：把图变糊再放大。它解决不了生产里真正疼的问题：

| 问题 | 滤镜 | pixel-pipeline |
|---|---|---|
| AI 图的假像素网格 | 原样保留噪点 | 众数降采样重建网格 |
| 一组图颜色各飘各的 | 每张独立量化 | 共享色板，标志色加权 |
| 抠图白边/半透明毛边 | 不处理 | 灰底预乘 + 二值 Alpha |
| 动画帧脚底漂移 | 不处理 | 基线锁定 + 门禁断言 |
| 验收靠肉眼 | 全靠看 | 门禁 JSON + 联系表 |

## 核心能力

1. `downsample` — 逻辑像素降采样（BOX / 众数两种策略）与最近邻放大
2. `palette` — 共享 median-cut 色板构建（支持参考图加权）与应用
3. `sprite` — 角落色/色相带抠图、无白边降采样、基线画布放置、条带平移动画小技巧
4. `gates` — 基线 / 高度带 / 二值 Alpha / 色板大小四项机械检查
5. `contact` — 带标签的对比联系表生成
6. `cli` — 上述全部的命令行入口，门禁不过时退出码非零

## 示例

`examples/make_demo.py` 不依赖任何外部素材：程序合成一张场景图和一个角色（品红背景），跑完整条管线，产出源图、像素版、合成图和对比联系表。先跑它，30 秒看懂整个工具在干什么。

## 测试

```bash
python tests/test_pipeline.py
```

## 许可证

代码采用 MIT 许可证。示例中程序合成的演示图可自由使用；本仓库不包含任何第三方美术资产。

---

## English summary

**pixel-pipeline** turns high-res (often AI-generated) artwork into clean, production-ready pixel assets. It provides logical-pixel downsampling (BOX area-average with de-speckle, or majority-vote mode downsampling that preserves flat regions), shared median-cut palettes with per-reference weighting so identity colors survive quantization, fringe-free sprite processing (corner-color / hue-band keying, grey-composited downsampling, binary alpha), baseline-locked canvas placement, mechanical quality gates (baseline, height band, binary alpha, palette size) with JSON output, and labeled contact sheets for visual review. Pure Python + Pillow, no other dependencies. See [README.en.md](README.en.md) for the full English documentation.
