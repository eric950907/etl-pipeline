# ETL Pipeline

自动化 ETL 系统，支持多种文件格式的元数据提取、字段映射、脚本生成与执行、结果合并。

## 功能特性

- 📄 **多格式支持**: Excel, Word, PDF, CSV, JSON, Text, Image
- 🤖 **智能映射**: 使用 LLM 自动识别和映射字段
- 🔄 **自动重试**: 脚本执行失败自动修复
- 👤 **人机交互**: 关键步骤需要人工确认
- 💾 **状态持久化**: SQLite 记录执行状态
- 📊 **双格式输出**: Excel + Parquet

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 使用 CLI

```bash
# 初始化目录
python -m src.cli init

# 运行 Pipeline
python -m src.cli run --input-dir ./data/inputs --output-dir ./data/outputs
```

### 使用 Web 界面

```bash
streamlit run streamlit_app.py
```

## 项目结构

```
etl-pipeline/
├── src/
│   ├── agents/          # Agent 模块
│   │   ├── profiler.py  # 文件扫描
│   │   ├── mapper.py    # 字段映射
│   │   ├── generator.py # 脚本生成
│   │   ├── executor.py  # 执行器
│   │   └── merger.py    # 合并器
│   ├── core/           # 核心模块
│   │   ├── config.py   # 配置
│   │   ├── state.py     # 状态管理
│   │   └── sandbox.py   # 沙箱
│   └── utils/          # 工具模块
├── templates/           # 模板保存
├── streamlit_app.py    # Web 界面
└── requirements.txt
```

## License

MIT
