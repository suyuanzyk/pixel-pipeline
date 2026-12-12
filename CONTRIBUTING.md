# Contributing

感谢你愿意改进 pixel-pipeline。

## 提 Issue

- Bug 请附：输入图尺寸/模式、完整命令、期望与实际输出。能附最小复现图最好。
- 功能建议请先说明生产场景：你在处理什么素材、现有工具差在哪一步。

## 提 PR

1. 改动保持小而聚焦；新算法请补一个冒烟测试（`tests/test_pipeline.py`）。
2. 代码风格：纯函数优先、参数显式传入，不写死路径与尺寸。
3. 提交前跑 `python tests/test_pipeline.py` 与 `python examples/make_demo.py demo-out`。

## 支持范围

本项目由个人维护，Issue 会尽量在数日内回复；深度定制需求不在支持范围内。欢迎 Fork 自行扩展。
