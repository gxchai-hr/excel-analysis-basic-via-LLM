# Excel数据分析工具 (Excel Analysis Tool)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python Version](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/)
[![GitHub release](https://img.shields.io/github/release/gxchai-hr/excel-analysis-basic-via-LLM.svg)](https://github.com/gxchai-hr/excel-analysis-basic-via-LLM/releases)

一个基于本地LLM（大语言模型）的Excel/CSV数据分析工具，能够自动理解数据结构、智能生成分析报告，让数据分析变得简单高效。

## 📋 目录

- [功能特性](#功能特性)
- [界面截图](#界面截图)
- [快速开始](#快速开始)
- [详细使用指南](#详细使用指南)
- [LLM配置说明](#llm配置说明)
- [报告示例](#报告示例)
- [技术架构](#技术架构)
- [贡献指南](#贡献指南)
- [许可证](#许可证)
- [常见问题](#常见问题)

## ✨ 功能特性

### 核心功能
- 📂 **多格式支持** - 支持 `.xlsx`、`.xls`、`.csv` 文件导入
- 🤖 **LLM智能分析** - 通过本地LLM（LM Studio）或在线API进行深度分析
- 🔍 **自动数据理解** - 自动识别字段类型、数据分布、潜在关系
- 📊 **多维分析** - 描述性统计、相关性分析、趋势分析、排名分析
- 🧹 **数据质量检查** - 自动检测缺失值、异常值、重复记录、数据一致性
- 📝 **智能报告生成** - 自动生成Markdown格式的分析报告，包含文字结论和佐证表格

### 特色功能
- 🎯 **分析方向建议** - LLM根据数据结构自动推荐分析方向
- 💬 **自然语言交互** - 支持用户输入补充说明，定制分析重点
- 🔄 **实时预览** - 分析过程中实时显示进度和预览结果
- 🎨 **现代UI设计** - 基于CustomTkinter的美观界面，支持高DPI缩放
- ⚙️ **灵活配置** - 支持温度、最大Token、超时时间等参数调整

## 📸 界面截图

### 主界面
![主界面](screenshots/main_ui.png)

*（截图待添加 - 运行程序后，按PrintScreen键截图，保存到`screenshots`文件夹）*

### LLM设置对话框
![LLM设置](screenshots/llm_settings.png)

### 分析报告预览
![分析报告](screenshots/report_preview.png)

## 🚀 快速开始

### 方式一：直接运行源码（推荐开发者）

```bash
# 1. 克隆仓库
git clone https://github.com/gxchai-hr/excel-analysis-basic-via-LLM.git
cd excel-analysis-basic-via-LLM

# 2. 创建虚拟环境（可选但推荐）
python -m venv venv

# 3. 激活虚拟环境
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# 4. 安装依赖
pip install -r requirements.txt

# 5. 运行程序
python main.py
```

### 方式二：使用打包后的exe（推荐普通用户）

1. 前往 [Releases](https://github.com/gxchai-hr/excel-analysis-basic-via-LLM/releases) 页面下载最新版本的exe
2. 双击 `Excel数据分析工具.exe` 运行

### 方式三：自行打包exe

```bash
cd "C:\Users\gxcha\Desktop\excel分析器"
venv\Scripts\activate
pyinstaller excel_analyzer.spec
```

打包完成后，exe位于 `dist\Excel数据分析工具.exe`

## 📖 详细使用指南

### 第一步：配置LLM（首次使用必须）

1. **使用本地LLM（推荐）**
   - 下载并安装 [LM Studio](https://lmstudio.ai/)
   - 在LM Studio中下载并加载模型（推荐：Qwen2.5-7B-Instruct、Llama3.1-8B-Instruct）
   - 在LM Studio设置中开启 **"API Server"**（默认端口：1234）
   - 在本工具的"LLM设置"中填写：
     - API地址：`http://localhost:1234/v1/chat/completions`
     - 模型名称：你的模型名称（如 `qwen2.5-7b-instruct`）
   - 点击 **"测试连接"** 验证配置
   - 点击 **"保存"**

2. **使用在线API（可选）**
   - 在"LLM设置"中填写：
     - API地址：你的API端点
     - API Key：你的API密钥
     - 模型名称：如 `gpt-3.5-turbo`
   - 点击 **"测试连接"** 验证配置
   - 点击 **"保存"**

### 第二步：导入数据

1. 点击 **"浏览"** 按钮选择Excel/CSV文件
2. 如有多个Sheet，在下拉菜单中选择要分析的Sheet
3. 等待数据加载完成（底部状态栏会显示进度）

### 第三步：查看语义分析结果

- 程序会自动分析数据结构，识别：
  - 字段类型和含义
  - 可能的分析维度（分布、趋势、对比、排名等）
  - 字段之间的潜在关系

### 第四步：选择分析方向（可选）

- 在"建议分析方向"中勾选你感兴趣的分析维度
- 在"补充说明"中输入你的具体需求（如："分析哪个地区的销量最好"）

### 第五步：开始分析

1. 点击 **"开始分析"** 按钮
2. 等待分析完成（底部预览窗口会实时显示进度）
3. 查看分析报告预览

### 第六步：查看完整报告

- 点击 **"打开报告"** 查看完整的Markdown格式分析报告
- 报告包含以下章节：
  1. **执行摘要** - 3-5句核心结论
  2. **数据概览** - 文件信息、数据规模、字段说明
  3. **数据质量评估** - 缺失值、异常值、重复记录及质量评分
  4. **关键发现** - 分布分析、趋势识别、对比分析、排名结果
  5. **深入洞察** - 结合业务的深度解读
  6. **建议行动** - 立即行动、短期优化、长期规划

## ⚙️ LLM配置说明

| 参数 | 说明 | 默认值 | 推荐值 |
|------|------|--------|--------|
| **API地址** | LLM API地址 | `http://localhost:1234/v1/chat/completions` | 根据您的LLM服务填写 |
| **模型名称** | LLM模型名称 | 手动填写 | `qwen2.5-7b-instruct` |
| **API Key** | API密钥（在线模型需要） | 空（本地模型不需要） | 您的API Key |
| **温度** | 控制输出随机性，越低越保守 | `0.30` | `0.3-0.7` |
| **最大Token** | 控制报告最大长度 | `4096` | `2048-4096` |
| **超时时间** | API调用超时秒数 | `120` | `60-180` |

### LM Studio配置示例

1. 下载并安装 [LM Studio](https://lmstudio.ai/)
2. 在LM Studio中下载模型（推荐Qwen2.5-7B-Instruct）
3. 点击左侧边栏的 **"↗️"** 图标（API Server）
4. 点击 **"Start Server"** 按钮
5. 确认显示的地址是 `http://localhost:1234`
6. 在本工具中填写：
   - API地址：`http://localhost:1234/v1/chat/completions`
   - 模型名称：在LM Studio的"My Models"页面查看模型名称

## 📊 报告示例

分析报告采用Markdown格式，包含：

### 1. 执行摘要
> 本报告基于销售数据进行分析。数据显示，华东地区销量最高，占总销量的35%；张三的销售业绩最佳，月均销售额达50万元；建议重点关注华中和华北地区，具有较大增长潜力。

### 2. 数据质量评估
| 检查项 | 结果 | 说明 |
|--------|------|------|
| 缺失值 | ⚠️ 存在 | 客户邮箱字段有15条缺失 |
| 异常值 | ✅ 未发现 | 所有数值字段均在合理范围内 |
| 重复记录 | ✅ 未发现 | 无重复记录 |
| 数据一致性 | ⚠️ 需注意 | 部分日期格式不统一 |

### 3. 关键发现（包含文字结论和佐证表格）
**地区销量分析：**
华东地区销量最高，建议继续巩固市场优势。

| 地区 | 销量 | 占比 |
|------|------|------|
| 华东 | 3,500 | 35% |
| 华南 | 2,800 | 28% |
| 华北 | 2,100 | 21% |
| 华中 | 1,600 | 16% |

## 🏗️ 技术架构

### 核心技术栈

- **GUI框架**: CustomTkinter（现代美观的Tkinter扩展）
- **数据处理**: Pandas + NumPy
- **统计分析**: SciPy + Scikit-learn
- **LLM接口**: OpenAI API兼容格式（支持LM Studio、OpenAI、Azure等）
- **文件解析**: OpenPyXL（.xlsx）、xlrd（.xls）、chardet（CSV编码检测）
- **打包工具**: PyInstaller

### 项目结构

```
excel-analysis-basic-via-LLM/
├── main.py              # 程序入口
├── gui.py               # 主界面（CustomTkinter）
├── llm_client.py        # LLM API客户端（支持本地和在线模型）
├── excel_parser.py      # Excel/CSV解析器
├── data_quality.py      # 数据质量检查模块
├── stats_analyzer.py   # 统计分析引擎
├── requirements.txt     # 依赖清单
├── excel_analyzer.spec  # PyInstaller配置文件
├── README.md            # 说明文档
├── LICENSE             # MIT许可证
├── .gitignore          # Git忽略规则
└── screenshots/        # 界面截图（待添加）
```

### 工作流程

```
用户导入Excel/CSV
    ↓
数据解析（excel_parser.py）
    ↓
数据质量检查（data_quality.py）
    ↓
基础统计分析（stats_analyzer.py）
    ↓
LLM语义分析（llm_client.py）← 自动识别分析场景
    ↓
用户选择分析方向 + 补充说明
    ↓
LLM深度分析（llm_client.py）← 生成报告
    ↓
Markdown报告预览 + 保存
```

## 🤝 贡献指南

我们欢迎任何形式的贡献！

### 如何贡献

1. Fork本仓库
2. 创建您的特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交您的更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 打开一个Pull Request

### 贡献建议

- 🐛 **报告Bug** - 使用 [Issue Tracker](https://github.com/gxchai-hr/excel-analysis-basic-via-LLM/issues) 报告问题
- 💡 **功能建议** - 在Issue中描述您希望的新功能
- 📖 **改进文档** - 帮助完善README、使用指南等
- 🧑‍💻 **提交代码** - 修复Bug、添加新功能、优化性能

### 开发环境搭建

```bash
# 1. Fork并克隆仓库
git clone https://github.com/your-username/excel-analysis-basic-via-LLM.git
cd excel-analysis-basic-via-LLM

# 2. 创建虚拟环境
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # macOS/Linux

# 3. 安装开发依赖
pip install -r requirements.txt

# 4. 运行测试
python test_modules.py

# 5. 运行程序
python main.py
```

## 📄 许可证

本项目采用 **MIT许可证** - 查看 [LICENSE](LICENSE) 文件了解详情。

MIT许可证允许您：
- ✅ 自由使用、复制、修改、合并、发布、分发、再授权和/或销售本软件的副本
- ✅ 向本软件的任何使用者提供本许可证的副本
- ⚠️ 但需包含版权声明和许可证声明

## ❓ 常见问题

### Q1: LM Studio连接失败？
**A**: 确认以下几点：
1. LM Studio已启动
2. 已在LM Studio设置中开启 **"API Server"** 开关
3. 默认端口是1234，如有修改需在工具中同步更新
4. 点击"测试连接"查看详细错误信息

### Q2: 模型名称填什么？
**A**: 
- LM Studio: 在"My Models"页面，模型卡片上显示的名称即为模型名称（如 `qwen2.5-7b-instruct`）
- OpenAI: 填写 `gpt-3.5-turbo` 或 `gpt-4` 等

### Q3: CSV文件中文乱码？
**A**: 工具会自动检测编码（UTF-8/GBK/GB2312等），如仍乱码请：
1. 用Excel打开CSV文件
2. 点击"文件" → "另存为"
3. 编码选择"UTF-8"
4. 保存后重新导入

### Q4: 分析大文件很慢？
**A**: 建议采取以下措施：
1. 先用Excel筛选保留必要行列
2. 换用更大的模型（如14B、70B参数）
3. 使用更强的机器（更多CPU核心、更大内存）
4. 调整`max_tokens`参数（减小报告长度）

### Q5: 生成的报告是英文的？
**A**: 本工具默认生成**中文报告**。如果报告是英文的，请检查：
1. LM Studio加载的模型是否支持中文（推荐Qwen、ChatGLM等中文模型）
2. 在"补充说明"中明确说明"请用中文生成报告"

### Q6: 如何更新本工具？
**A**: 
```bash
cd excel-analysis-basic-via-LLM
git pull origin main
pip install -r requirements.txt  # 更新依赖
```

## 📧 联系方式

- **作者**: gxchai
- **邮箱**: gxchai@gmail.com
- **GitHub**: [@gxchai-hr](https://github.com/gxchai-hr)
- **Issue Tracker**: [提交问题](https://github.com/gxchai-hr/excel-analysis-basic-via-LLM/issues)

## 🙏 致谢

- [LM Studio](https://lmstudio.ai/) - 提供优秀的本地LLM运行环境
- [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) - 现代化的Python GUI框架
- [Pandas](https://pandas.pydata.org/) - 强大的数据分析库
- [OpenAI](https://openai.com/) - AI API标准

---

⭐ 如果这个项目对您有帮助，请给我们一个Star！⭐