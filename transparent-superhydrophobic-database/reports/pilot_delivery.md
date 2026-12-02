# 首批试运行交付说明

2026-12-01，按项目要求实际完成数据库框架和首批采集，尚未进入100篇以上扩展和正式训练阶段。

## 实际获得

- 选入 23 篇原始研究，全部 DOI 经 Crossref 元数据核验；19 篇形成材料/样品记录，另 4 篇只保留文献信息或待访问记录。
- 62 条样品、配方或材料状态记录，121 条性能测量；这些记录数不等于已确认的独立物理试件数量。配对状态与耐久序列保留各自测量条件。
- 68 条图像索引；实际保存4张出版原始组合图、6张明确裁剪子图，另有PDF解析得到的11个未匹配嵌入位图候选。图像索引不等于已下载或已匹配原图。
- 3 条数字化曲线、291 个实际识别点，均标 B 类来源。Figure 3e 的纵轴与图注矛盾尚未解决，不能直接视作已确认雾度光谱。
- 10张关联CSV、SQLite数据库、样品主表与5类任务候选子集；Excel另有16个工作表。120项科学特征定义及关系字段字典分别保存。
- 真实执行了Crossref检索与DOI去重、合法PDF导入（14页）、11个图像候选提取及65条文本候选提取、证据导入、单位清洗、建库、外键/取值/防泄漏验证和无变化增量重跑。

## 文件入口

主数据库：`processed_data/database.sqlite`。Excel：`processed_data/transparent_superhydrophobic_database.xlsx`。各关系表CSV位于同目录。原始提取和字段证据见 `raw_data/extractions/`、`processed_data/provenance.csv`；CSV与SQLite保存完整字段，Excel超长字段通过 `raw_data/workbook_long_fields.jsonl` 留存，没有为满足Excel长度限制而截断原始数据。

字段定义见 `schemas/data_dictionary.csv` 和 `schemas/scientific_features.csv`。缺失率、分类分布与人工审核清单见 `reports/`。媒体方法和许可证据见 `reports/pilot_media_methods.md`、`literature/acquisition_manifest.json`。Python程序和Excel复现入口见 `README.md`。

GitHub保存位置：[Watertiu.github.io 默认 main 分支下的项目文件夹](https://github.com/XiamiaoZhao/Watertiu.github.io/tree/main/transparent-superhydrophobic-database)。2026-12-02按用户指定位置迁移；数据内容与首批采集保持一致。

## 必须保留的科学限制

所有提取仍为 `needs_human_review`，人工签署核验和正式训练就绪数量均为0。程序检查通过不等于对每个科学事实作了人工复核。透过率的绝对值、相对裸基底值、波长点值、可见区均值与变化量分开保存；不确定的波段、基底厚度、测试条件使用NA。

文献原文存在的冲突、仅摘要证据、配方比例不清以及图样对应不明均保留并进入待审记录。没有穷尽每篇全部样品或全部图件。部分文献无法获得全文/SI，不绕过访问限制。所保存原文和图片保留各自许可，不统一声明为可自由训练的素材。

自动化的语义样品识别、图样匹配与数值上下文判定目前属于候选辅助；图像定量与图表数字化须经过明确校准和人工审核。扫描PDF的OCR、通用无人审核分割以及完整自动抽取尚未实现。没有虚构模型精度或逆向设计结果。Excel已在生成引擎和保存文件层面验证，未在Microsoft Excel桌面应用中重新打开。

打包和GitHub上传排除运行时依赖链接、Python缓存、旧版Excel长字段拆分中间件和调试转储。其余正式成果均保留。
