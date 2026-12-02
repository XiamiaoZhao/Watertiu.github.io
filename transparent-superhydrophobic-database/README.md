# 透明超疏水材料多模态数据库

项目位置：[Watertiu.github.io / transparent-superhydrophobic-database](https://github.com/XiamiaoZhao/Watertiu.github.io/tree/main/transparent-superhydrophobic-database)，位于默认 `main` 分支。

本项目根据《AI驱动的透明超疏水材料多模态数据库构建》要求建立。当前交付为**真实文献与样品的第一批试运行数据库**，包括原始证据、十张关联长表、SQLite、Excel、样品主表、质量报告与可重复运行程序。本轮不训练模型，不将未审核数据称为可直接训练的数据。

目录与各部分用途见：[存储结构树状图](STORAGE_STRUCTURE.md)。

## 先阅读什么

1. `reports/data_quality_report.md`：本次实际论文、样品、测量、图像与光谱数量以及训练限制。
2. `reports/validation.json`：已执行的完整性检查结果。
3. `reports/manual_review.csv`：歧义、图样匹配、条件缺失等人工审核事项。
4. `schemas/data_dictionary.csv`：全部表字段、类型、单位、缺失值与提取规则。
5. `raw_data/extractions/`：研究提取原始JSON；所有派生数据均从此处构建。

## 目录

| 目录 | 内容 |
|---|---|
| literature | 文献目录、获取状态、已合法获取全文/SI、Crossref原始响应 |
| raw_data | 原始证据JSON、PDF逐页文本、表格/图像与文本候选 |
| processed_data | 十张CSV、SQLite、样品级ML主表与任务候选子集 |
| images/original | 合法取得原图，禁止覆盖 |
| images/processed | 有来源的子图与处理图；未完成裁剪不填写路径 |
| spectra | 真实原始/数字化曲线点及校准记录 |
| scripts | 搜索、导入、清洗、建库、校验和人工校准工具 |
| schemas | 数据字典、关系表结构、输入约定和分类词表 |
| reports | 质量、缺失率、类别分布、人工审核与验证结果 |
| logs | JSONL运行日志与增量构建签名 |

## 数据关系与科学约束

`papers → samples → structures / chemistry / fabrication / optical_properties / wetting_properties / images / spectra`；`provenance`保存字段级来源。`Sample_ID`是基本单元。一篇文献中的不同制备条件或对照样品须有独立`sample_label`，不能把论文最佳性能分别拼接成虚拟样品。

- `Paper_ID`优先按规范化DOI的SHA256摘要构成；缺少DOI才按规范化标题。DOI相同去重，标题相同但DOI不同保留以待复核。
- `Sample_ID`由论文ID与原文样品编号构成。`Measurement_ID`包括原始值、条件与来源，因此不同波长、液体、液滴体积或重复测量不会被覆盖或平均。
- `Figure_ID`表示整图；`Image_ID`标记具体子图、样品映射与表征方式。原始JSON完整保存，`extra_json`不丢失尚未标准化字段。
- 微米与纳米参数用`scale`分开；空间关系和多标签并存。含氟不能代替自由能，表观接触角不能代替平坦表面的本征角。
- 所有新记录均标记`needs_human_review`。原文直接报告为A；经图轴校准数字化为B；图像尺寸分析为C；明确公式计算为D；外部数据库为E；待核推断为F。
- 原数值、原单位、标准数值、标准单位及条件分开保存。范围、`>150`等文本不强行当作精确数值。标准长度nm、面积nm²、力N、表面能mJ/m²、压力Pa、角度degree；百分比保持0–100而不偷换为比例。
- CSV/Excel缺失为`NA`，SQLite为`NULL`，JSON为`null`；不以0填补。空表缺失率为NA。
- 润湿态证据按直接实验/作者推断/整理者推断/不能确定区分；不会根据接触角超过150°自动设为Cassie态。

## 环境与运行

Python建议3.10及以上。核心建库与校验只需要Python标准库。PDF解析是可选能力，需要另行安装PyMuPDF（`fitz`），例如`python -m pip install -r requirements.txt`；不假设所有环境已具备。网络检索使用公开Crossref REST API，不依赖未配置付费账号。Excel由独立的Artifact Tool构建脚本生成。

在本项目根目录运行：

```powershell
python scripts/cli.py init
python scripts/cli.py build --force
python scripts/cli.py validate
```

如果系统未设置Python，使用实际可用的bundled Python：

```powershell
& 'C:/Users/admin/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' scripts/cli.py build --force
& 'C:/Users/admin/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' scripts/cli.py validate
```

Excel需要带`@oai/artifact-tool`的Codex bundled Node环境。先按上面命令建库，再运行以下三个步骤；`--skill-dir`指向当前环境的Spreadsheets技能目录（包含保存后检查工具）。`DATABASE_ARTIFACT_NODE_MODULES`可覆盖bundled Node模块位置。运行时依赖junction、输入快照、预览及检查转储写到项目外的工作区`work/database_workbook`，不会打包为实验数据。

```powershell
python scripts/workbook_input.py
& 'C:/Users/admin/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe' scripts/build_workbook.mjs
python scripts/finalize_workbook.py --skill-dir 'C:/Users/admin/.codex/plugins/cache/openai-primary-runtime/spreadsheets/26.1130.10127/skills/spreadsheets'
```

Excel内有Summary、十张关联表、ML主表、字典、缺失率、人工审核和类别分布，共16页。`extra_json`及超长文本在Excel中显示到`raw_data/workbook_long_fields.jsonl`相应行的明确引用，完整内容同时保留在原始JSON及SQLite；不会为了单元格长度而截断证据。固定来源URL保存为Excel原生超链接。保存后校验会核对主键顺序、冻结表头、数值校验和、摘要计数和超链接目标；已在Artifact Tool计算引擎检查，不把它冒充Microsoft Excel桌面端重开验证。

常规增量运行省略`--force`。原始JSON与程序签名均未变化则跳过建库；输入变化后从保留的全部原始证据重建派生表。PDF按文件SHA256去重并断点跳过已解析文件；检索元数据按DOI去重。日志写入`logs/pipeline.jsonl`，异常会记录并显式报错。程序不是数据库服务器，不支持多个写入进程并发构建；应顺序更新。

## 新增文献与数据

检索只生成待筛选元数据，不会把搜索命中数当作已提取样品数：

```powershell
python scripts/cli.py search 'transparent superhydrophobic coatings' --rows 30
python scripts/cli.py search 'cicada wing optical transparency wettability' --rows 30
```

本地PDF导入、正文/嵌入图像与表格候选解析：

```powershell
python scripts/cli.py import-pdf '合法取得的论文.pdf' --source-url '原文链接' --license-note '实际许可或访问依据'
python scripts/cli.py candidates 'raw_data/pdf_text/实际PDF编号_pages.json'
```

PyMuPDF可提取页面文本、嵌入位图及其支持识别的表格。扫描PDF目前没有OCR；嵌入位图可能是组合图、徽标或重复资产，**不是已经识别的SEM样品图**。文本规则只产生候选片段、可能的样品标签与图号；不会自动接受图样对应或将候选数值写入正式实验表。

已知合法可下载PDF的获取命令：

```powershell
python scripts/cli.py fetch-pdf '合法PDF直链' --license-note '实际许可' --kind supporting_information
```

遇到403、登录墙、HTML响应或网络故障会记录访问失败；不会绕过访问控制。访问权不代表具有再发布或模型训练授权。

人工核对来源后，将证据按`schemas/input_contract.json`约定整理为`{"papers":[...]}`。论文对象支持DOI、标题、作者、年份、期刊、全文/SI状态与`samples`；样品必须有原文`sample_label`。每个样品可包含`measurements`、`structures`、`chemistry`、`fabrication`、`figures`和`spectra`。所有数值应携带`source_locator`、`evidence`、`source_url`、`source_type`，透过率另给`definition`、波长/波段和裸基底归一化状态；接触角给液体及液滴体积。未知字段会完整保留，不因当前schema不认识而丢弃。

```powershell
python scripts/cli.py import-evidence '已核对的证据.json'
python scripts/cli.py build
python scripts/cli.py validate
```

导入程序会保守重置为待审核。本轮无自动“已人工验证”写入接口；确认审核的下一阶段应增加审核人、日期和变更历史，避免仅改状态绕过证据审查。

## 图表与图像定量工具

`digitize`根据操作者提供的轴端点校准与手选像素点转换，支持线性与log10轴；输出带B类来源与校准记录。它不进行无人审核的曲线追踪，也不声称像素读数等于原作者精确数据。

```powershell
python scripts/cli.py digitize '人工轴校准和像素点.json' 'spectra/新曲线.csv'
```

输入包含`x`与`y`对象，各有`pixel0,value0,pixel1,value1,scale`，以及`points:[[pixel_x,pixel_y],...]`。`measure-image`根据人工确定的比例尺和像素尺寸计算物理尺寸，结果为C类，不能冒充原文直接报告：

```powershell
python scripts/cli.py measure-image '人工图像比例尺测量.json' 'raw_data/图像尺寸测量.csv'
```

输入包含`scale_bar_pixels,scale_bar_length,unit,source_image,source_locator,measurements:[{label,pixels},...]`。目前没有自动SEM颗粒分割、AFM形貌重建或可靠的无监督图样匹配实现。

## 机器学习候选主表与防泄漏

`processed_data/ml_master.csv`每个`Sample_ID`一行，候选目标为水静态接触角、550 nm透过率、可见光平均透过率和雾度。只有目标可解析、单位明确且仅有一条独立记录时才进入对应宽表单元；多个条件或多个测量不平均，留NA并列入审核。宽表仍带每个目标的`Measurement_ID`与条件JSON，不能绕开长表直接混训。

`task_subsets/`保留透过率、雾度、接触角、多目标和多模态候选。所有`training_ready=false`，未将不完整输入或未验证标签冒充可用训练集。`split_group=Paper_ID`用于后续按论文分组切分。同论文相似样品不得跨训练、验证与测试集。SEM/TEM/AFM/XPS等结构/化学表征与接触角照片、性能曲线分开；所有图像默认禁止作为模型输入，直到样品映射、许可和人工审核完成。

## 已实现能力与当前边界

已实际实现：公开Crossref检索与元数据去重；合法直链下载与本地PDF导入；PDF文本/嵌入图片/表格候选解析；样品与数值候选审核队列；人工证据JSON保真导入；关系长表、字段来源、单位处理、异常保留、SQLite外键、CSV导出；论文分组候选ML表；质量、缺失率、类别分布、审核与验证报告；增量签名和日志；人工校准的曲线/图像尺寸计算。

未实现或不作保证：付费数据库访问、绕过登录、扫描文献OCR、全自动可靠样品识别、全自动结构/化学提取、无人审核图样匹配、通用曲线追踪或SEM分割、未经验证的精确数字化、自动训练与逆向设计。论文目录是本轮检索结果，不声称穷尽全球文献；20–30篇试运行及100篇以上扩展阶段的完成情况以实际报告为准。

下一轮建议：优先完成当前记录逐条人工审核，扩大同论文对照样品覆盖，补充天然透明生物表面、低雾度和明确光学条件的研究；再使用论文分组评估数据量与条件可比性。本数据库的首要约束是准确、可追溯，不以凑数提高表面完整度。

## 本轮交付补充入口

- `reports/pilot_delivery.md`：实际范围、文件入口、未完成阶段及已知限制。
- `schemas/scientific_features.csv`：120项科学特征的定义、单位和提取标准。
- `reports/pilot_media_methods.md`：原图/子图、曲线校准与语义冲突。
- `DATA_RIGHTS.md`：第三方来源与逐项许可说明。
