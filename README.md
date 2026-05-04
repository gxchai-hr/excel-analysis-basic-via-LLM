# Excel数据分析工具

本地LLM驱动的Excel/CSV数据分析工具，自动生成Markdown格式分析报告。

## 功能特性

- 📂 支持 `.xlsx`/`.xls`/`.csv` 文件
- 🤖 通过LM Studio本地LLM做语义理解和报告润色
- 🔍 自动检测数据质量问题（缺失值、异常值、重复记录）
- 📊 描述性统计、相关性分析、趋势分析、关键因素提取
- 🧹 可勾选的数据清洗选项
- 📄 自动生成结构化Markdown分析报告

## 使用前准备

1. 安装并启动 **LM Studio**
2. 在LM Studio中加载一个模型（推荐Qwen2.5、Llama3等）
3. 在LM Studio设置中开启 **"API Server"**（默认端口1234）

## 运行方式

### 方式一：直接运行源码（开发/调试）

```bash
cd "C:\Users\gxcha\Desktop\excel分析器"
venv\Scripts\activate
python main.py
```

### 方式二：运行打包后的exe

双击 `dist\Excel数据分析工具.exe`

## 打包exe

```bash
cd "C:\Users\gxcha\Desktop\excel分析器"
venv\Scripts\activate
pyinstaller excel_analyzer.spec
```

打包完成后，exe位于 `dist\Excel数据分析工具.exe`

## 使用步骤

1. 点击 **LLM设置** 按钮，填写API地址和模型名称，点击 **测试连接**
2. 点击 **浏览** 选择Excel/CSV文件
3. 如有多个Sheet，在下拉菜单中选择要分析的Sheet
4. 点击 **开始分析**，等待分析完成
5. 查看报告预览，点击 **打开报告** 查看完整Markdown文件

## LLM设置说明

| 参数 | 说明 | 默认值 |
|------|------|--------|
| API地址 | LM Studio的API地址 | `http://localhost:1234/v1/chat/completions` |
| 模型名称 | LM Studio中加载的模型名 | 手动填写，如 `qwen2.5-7b-instruct` |
| 温度 | 控制输出随机性，越低越保守 | `0.30` |
| 最大Token | 控制报告最大长度 | `2048` |
| 超时时间 | API调用超时秒数 | `60` |

## 报告结构

生成的Markdown报告包含以下章节：

1. **执行摘要** - 3-5句核心结论
2. **数据概览** - 文件信息、数据规模
3. **数据质量评估** - 缺失值、异常值、重复记录及质量评分
4. **关键发现** - 趋势、关键因素、异常识别
5. **深入洞察** - 结合业务的深度解读
6. **建议行动** - 立即行动、短期优化、长期规划

## 常见问题

**Q: LM Studio连接失败？**
A: 确认LM Studio已启动，且已在设置中开启"API Server"开关。

**Q: 模型名称填什么？**
A: 在LM Studio的"My Models"页面，模型卡片上显示的名称即为模型名称。

**Q: CSV文件中文乱码？**
A: 工具会自动检测编码（UTF-8/GBK等），如仍乱码请将CSV另存为UTF-8格式。

**Q: 分析大文件很慢？**
A: 建议先用Excel筛选保留必要行列，或换用更大的模型/更强的机器。

## 依赖库

- pandas - 数据处理
- openpyxl - .xlsx支持
- xlrd - .xls支持
- chardet - CSV编码检测
- requests - API调用
- scipy - 统计检验
- scikit-learn - 相关性分析
- customtkinter - 现代GUI
- pyinstaller - 打包exe

## 项目结构

```
excel分析器/
├── main.py              # 程序入口
├── gui.py               # 主界面
├── llm_client.py        # LLM API客户端
├── excel_parser.py      # Excel/CSV解析
├── data_quality.py      # 数据质量检查
├── stats_analyzer.py   # 统计分析
├── requirements.txt     # 依赖清单
├── excel_analyzer.spec  # PyInstaller配置
└── venv/               # 虚拟环境
```
