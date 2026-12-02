# 透明超疏水材料数据库存储结构

项目位于 [Watertiu.github.io 的 main 分支](https://github.com/XiamiaoZhao/Watertiu.github.io/tree/main/transparent-superhydrophobic-database) 下的 `transparent-superhydrophobic-database/` 文件夹。以下说明文献、原始提取记录、标准化数据库、图像与曲线、程序及审核文件分别保存在哪里，以及它们如何通过样品编号关联。

## 目录树

同类图片和辅助文件合并展示。文件名与目录名保留仓库中的实际写法。

```text
transparent-superhydrophobic-database/
│
├── README.md                         项目说明、使用方法、更新步骤
├── STORAGE_STRUCTURE.md              当前这份目录树和存储说明
├── DATA_RIGHTS.md                     文献及图片的版权、许可说明
├── requirements.txt                  Python程序依赖
├── requirements-media.txt            图片处理需要的额外依赖
├── .gitignore                        运行缓存和依赖目录的排除规则
│
├── literature/                       【文献及获取记录】
│   ├── fulltext/                     已取得的论文全文PDF、HTML
│   ├── supporting/                   补充材料及其原始压缩包
│   ├── crossref_metadata.csv         检索得到的候选文献目录
│   ├── crossref_metadata.json        同一候选目录的JSON形式
│   ├── crossref_verified_metadata.json
│   │                                 已选文献的DOI、作者等核验信息
│   ├── acquisition_manifest.json     下载地址、许可、文件校验值
│   ├── search_*.json                 文献检索的原始响应
│   └── PDF_*.pdf                     解析程序按文件哈希编号保存的PDF
│
├── raw_data/                         【原始提取记录】
│   ├── extractions/
│   │   ├── research_bio.json         天然生物表面及仿生材料
│   │   ├── research_coatings.json    人工涂层、玻璃、聚合物等
│   │   ├── research_root.json        本轮重点核对的双粒径SiO₂论文
│   │   └── research_latest.json      最新研究的文献记录
│   ├── pdf_text/                     PDF逐页文本、图片及表格候选
│   ├── candidates/                   自动发现、等待核对的提取线索
│   ├── extraction_run_metadata.json  本次提取的方法和运行说明
│   └── workbook_long_fields.jsonl    Excel放不下的完整长字段
│
├── processed_data/                   【标准化数据库】
│   ├── papers.csv                    论文标题、作者、DOI、访问状态
│   ├── samples.csv                   样品名称、基底、材料、处理条件
│   ├── structures.csv                尺寸、粒径、粗糙度等结构参数
│   ├── chemistry.csv                 组成、含氟情况、改性试剂等
│   ├── fabrication.csv               制备方式和加工参数
│   ├── optical_properties.csv        透过率、雾度、反射率等光学性能
│   ├── wetting_properties.csv        接触角、滑动角等浸润性能
│   ├── images.csv                    图片索引及样品、图号、路径、许可
│   ├── spectra.csv                   曲线索引及样品、类型、文件路径
│   ├── provenance.csv                数据原值、出处、图号和原文证据
│   │
│   ├── database.sqlite               包含关联数据表的SQLite数据库
│   ├── transparent_superhydrophobic_database.xlsx
│   │                                 方便人工浏览的Excel整合版
│   ├── ml_master.csv                 按样品组织的机器学习候选主表
│   └── task_subsets/                 按预测任务分出的待审候选数据
│       ├── transmittance.csv         透过率
│       ├── haze.csv                  雾度
│       ├── contact_angle.csv         接触角
│       ├── multiobjective.csv        多目标联合预测
│       └── multimodal.csv            图像与数值联合使用
│
├── images/                           【实际图片文件】
│   ├── original/                     完整原图、PDF提取的位图候选
│   ├── processed/                    从组合图裁剪出的独立子图
│   └── crop_manifest.json            裁剪坐标及原图与子图对应关系
│
├── spectra/                          【实际曲线数值文件】
│   ├── digitized/                    从图中数字化得到的坐标点CSV
│   └── digitization_manifest.json    坐标轴校准、提取方法和限制
│
├── schemas/                          【字段定义与录入规则】
│   ├── data_dictionary.csv           数据表中每个字段的解释
│   ├── scientific_features.csv       科学特征的定义、单位、提取标准
│   ├── controlled_vocabulary.json    统一的结构、材料、性能分类名称
│   ├── relational_schema.json        表结构、主键和关联关系
│   └── input_contract.json           新数据应采用的输入格式
│
├── scripts/                          【可重复运行的处理程序】
│   ├── cli.py                        统一操作入口
│   ├── acquisition.py                文献检索、PDF导入、候选提取
│   ├── pipeline.py                   标准化、建库、主表和报告生成
│   ├── common.py                     编号、单位及读写辅助功能
│   ├── schema.py                     数据表结构及字段字典生成
│   ├── analysis_tools.py             校准点转换、图片尺度测量
│   ├── validate.py                   数据完整性和异常检查
│   ├── pilot_acquire.py              首批示范文献及图片获取
│   ├── pilot_media.py                首批子图裁剪和曲线数字化
│   ├── workbook_input.py             整理Excel导出的输入和长字段
│   ├── build_workbook.mjs            生成Excel工作簿
│   └── finalize_workbook.py          Excel格式处理及保存检查
│
├── reports/                          【质量、缺失与审核报告】
│   ├── pilot_delivery.md             本轮交付范围和已知限制
│   ├── delivery_summary.json         本轮交付概况的结构化记录
│   ├── data_quality_report.md        数据数量、覆盖及训练准备评估
│   ├── quality_summary.json          数据质量概况的结构化记录
│   ├── missingness.csv               各字段缺失情况
│   ├── manual_review.csv             需要人工核对的问题清单
│   ├── category_distribution.csv     材料及结构类别分布
│   ├── pilot_media_methods.md        图片和曲线的处理方法
│   ├── excel_long_fields.json        Excel超长字段的外置索引
│   ├── validation.json               数据库检查结果
│   ├── workbook_validation.json      Excel检查结果
│   └── files_sha256.csv              文件完整性校验清单
│
└── logs/                             【运行记录】
    ├── pipeline.jsonl                每次操作、结果和异常日志
    └── build_manifest.json           判断输入是否变化及是否需要重建
```

## 数据关联

基本关联单位是 `Sample_ID`。它表示原文中的样品、配方或材料条件记录，数量不能直接当成已确认的独立物理试件数。

```text
论文 Paper_ID
└── 样品或配方 Sample_ID
    ├── 微纳结构记录
    ├── 表面化学记录
    ├── 制备工艺记录
    ├── 性能测量 Measurement_ID —— 不同波长、液滴、状态分别记录
    ├── 图片 Image_ID           —— 关联原图、子图及对应样品
    └── 曲线 Spectrum_ID        —— 关联实际坐标点文件

上述记录的来源证据 → provenance.csv
```

`Figure_ID`标识原论文中的整幅图；`Image_ID`标识具体子图与样品、条件及表征方式的关联记录。因此，多个图像索引可能共享同一个原图文件。

## 各类数据的关系

**文献与提取记录**：`literature/`保存文献目录、获取状态及实际取得的原文；`raw_data/pdf_text/`保存PDF解析结果。检索命中或存在论文记录，不代表已经取得全文和补充材料。原文表格候选文件也可能为空。`research_root.json`是Xu等发表于Materials的双粒径SiO₂论文的提取批次文件，不是全库总表或项目配置。

**原始记录与整理结果**：`raw_data/extractions/`保留提取证据，`processed_data/`保存标准化后的数据。CSV、SQLite和Excel来自同一批输入，是不同读取或存储形式，不是三份独立实验证据。Excel超长字段通过`raw_data/workbook_long_fields.jsonl`完整保存。

**图片文件与图片索引**：`images/`保存像素文件，`processed_data/images.csv`说明图片属于哪篇论文、哪个样品及哪个子图。索引条数不等于实际图片数量，未确认的样品匹配和许可需继续审核。例如，`images/processed/ma18245601_fig4_a.png`是Figure 4a的SEM子图，对应S20/50，完整组合图在`images/original/ma18245601_fig4.png`。

**曲线文件与曲线索引**：`spectra/digitized/`保存坐标点，`processed_data/spectra.csv`保存关联信息。首批三条曲线为B类图片数字化结果，共291个点，不是作者提供的原始仪器光谱。原图的雾度图注与纵轴`T_regular / T_total (%)`存在定义矛盾，仍需核对；曲线目前通过`Sample_ID`关联，`Measurement_ID`为缺失值。

**机器学习候选数据**：`ml_master.csv`按样品组织信息，`task_subsets/`按预测任务分组。当前记录均待人工审核，`training_ready`为false；多目标候选子集当前为空。使用时仍需核对测量定义、测试条件、图样匹配和许可，再按论文分组划分训练与测试数据。

## 阅读入口

日常浏览先打开[Excel整合版](processed_data/transparent_superhydrophobic_database.xlsx)。核查某个数值时，通过`Sample_ID → 性能表 → provenance.csv → 原论文或原图`找回证据。各字段含义见[数据字典](schemas/data_dictionary.csv)，待解决问题见[人工审核清单](reports/manual_review.csv)，更新程序的运行方法见[README](README.md)。
