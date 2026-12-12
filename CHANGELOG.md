# Changelog

## v0.1.1 — 脱敏修订

- 示例参数全部换成与任何具体项目无关的通用演示值（逻辑网格、色板色数、精灵高度/画布、色相带）
- `docs/social-preview.png` 与 `docs/demo.png` 改为可复现的程序合成：新增 `scripts/make_social_preview.py`，零外部素材

## v0.1.0 — 首个公开版本

- `downsample`：BOX / 众数两种逻辑像素降采样，中心裁切对齐宽高比，最近邻放大
- `palette`：共享 median-cut 色板（参考图加权），Alpha 保留的应用方式
- `sprite`：角落色 / 色相带抠图、灰底预乘无白边降采样、二值 Alpha、基线画布、条带平移动画
- `gates`：基线 / 高度带 / 二值 Alpha / 色板大小四项检查，JSON 输出
- `contact`：带标签对比联系表
- `cli`：downsample / palette / sprite 三个子命令
- `examples/make_demo.py`：零外部素材的合成演示
- 测试：5 项冒烟测试
