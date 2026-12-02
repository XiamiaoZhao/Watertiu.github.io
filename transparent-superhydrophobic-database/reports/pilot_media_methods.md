# 首批原图、子图与曲线的处理记录

本轮保存许可明确的开放素材，其许可、出处、作者署名、下载状态与 SHA256 见 `literature/acquisition_manifest.json`。索引中存在图号不表示已经下载该图，也不表示图与样品匹配已经过人工确认。

## 人工涂层试运行

来源：Xu 等，*Materials* 2025, 18, 5601，DOI [10.3390/ma18245601](https://doi.org/10.3390/ma18245601)。原文明确为 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。保存正文 PDF、HTML、SI 原始压缩包及其中 PDF，和 Figure 2、3、4 高清原图。这里只对该来源的原图主张这个许可，不将其扩展到其他文献。

Figure 4 a–c 的 SEM 和 d–f 的 AFM 对应 S20/50、S20/70、S20/90。已生成 6 个矩形子图，完整原图另存，未做增强或重绘。SEM 子图保留 500 nm 比例尺；AFM 保留高度与横向坐标。像素裁剪范围见 `images/crop_manifest.json`。Figure 2 的另外 8 个 SEM/AFM 子图目前只有整图和面板索引，尚未逐一裁切。

Figure 3e 三条彩色曲线在原始 2440 × 2357 像素图上按黑色图框校准：左/右 x=1429/2393 对应 300/800 nm，上/下 y=988/1763 对应 10/0%。按颜色掩码提取每个目标 x 附近像素的 y 中位数，排除图例，以 5 nm 为间隔保存 310–795 nm 范围内实际可识别的点，共 291 个点。不插值、不平滑，不补齐无法识别的点。保存像素位置和像素量化步长；这不是完整误差估计，也不是作者提供的原始仪器数据。

**曲线语义存在原文矛盾**：图注称其为 haze，纵轴却写 `T_regular / T_total (%)`。因此字段命名为 `reported_Tregular_over_Ttotal_ratio`，尚不能作为经过确认的雾度训练目标。另有 Figure 3d 柱高与摘要/结论数值不一致，正文老化后数值也不同；保持各自出处，不拼接为新样品。

复现：在项目根目录运行 `python scripts/pilot_acquire.py` 与 `python scripts/pilot_media.py`，再运行 `python scripts/cli.py build --force`。媒体脚本另需 Pillow、NumPy，Python 依赖写在 `requirements-media.txt`。重新获取必须仍符合来源的访问与再利用条件。所有提取结果仍需人工核对。

## 生物表面与图件使用界限

天然材料的物种相同，不足以证明显微图、光学测量和液滴照片来自同一物理翼或同一处理状态。索引中 `condition_unresolved` 或 `species-level` 候选必须保留这个限定。尚未确认匹配或许可的原图只保存链接和审核事项。

## 训练时的隔离

接触角照片、光学曲线和性能图属于标签证据，不应混入微观结构输入。SEM、AFM 图也须先核对样品、条件、尺度、裁剪范围和许可。当前没有任何“已经人工验证、可直接训练”的多模态条目。
