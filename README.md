# 📄 Iterative Filter v3 - 论文智能筛选与分类系统

基于 LLM 的学术论文自动筛选与多级标签分类系统。通过自定义研究领域描述和标签体系，利用大模型对论文进行相关性判断和主题分类，支持多线程并行处理和中断续传。

## 📁 项目结构

```
iterative_filter_v3/
│
├── config.py                  # 全局配置（API密钥、模型参数、线程数、文件路径）
├── main.py                    # 主程序入口，提供交互式菜单
├── description_manager.py     # 研究领域描述管理（目标特征 + 规避特征）
├── label_generator.py         # 标签体系管理（一二级标签的创建/编辑/加载）
├── prompt_builder.py          # LLM 提示词构建器（将描述+标签体系组装为 Prompt）
├── paper_filter.py            # 核心筛选引擎（多线程调用 LLM、解析响应、中断续传）
├── result_filter.py           # 结果过滤器（按一级标签交互式筛选输出）
├── utils.py                   # 通用工具函数（JSON 读写、时间戳、格式化输出）
├── compare_json.py            # 辅助脚本：比较多个结果 JSON 文件的差异
│
├── description.json           # 当前研究领域描述配置
├── label_system.json          # 当前标签体系定义（一二级）
│
├── label_saved/               # 标签体系的历史版本存档
│   ├── label_system_v1.json
│   ├── label_system_v2.json
│   ├── label_system_distributed.json
│   └── label_system_dis_policy.json
│
├── filtered_papers.json       # 筛选中间结果（所有论文 + LLM 分类结果）
├── final_result.json          # 最终过滤后的结果
├── final_result_*.json        # 各会议/测试的最终结果存档
├── comparison_result.txt      # compare_json.py 的输出结果
│
├── download_acm_papers.py     # ACM 论文 PDF 批量下载脚本
├── download_ieee_papers.py    # IEEE 论文 PDF 批量下载脚本
└── download_osdi_papers.py    # OSDI/USENIX 论文 PDF 批量下载脚本
```

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install openai tqdm
# 如需使用 PDF 下载功能：
pip install DrissionPage requests
```

### 2. 配置 API 密钥

**方式一：环境变量（推荐）**

```bash
# Windows PowerShell
$env:LLM_API_KEY = "your-api-key-here"

# Windows CMD
set LLM_API_KEY=your-api-key-here

# Linux / macOS
export LLM_API_KEY="your-api-key-here"
```

**方式二：直接编辑 `config.py`**

```python
API_KEY = "your-api-key-here"
```

### 3. 运行主程序

```bash
python main.py
```

## 📖 完整使用流程

系统采用 **"描述 → 标签 → 筛选 → 过滤"** 四步流程：

### Step 1：编辑研究领域描述（菜单选项 1）

定义你的研究兴趣，包括：
- **领域名称**：如 "分布式训练"
- **目标特征**：论文应具备的特征关键词列表
- **规避特征**：应排除的主题关键词列表

配置保存在 `description.json`。示例：

```json
{
  "domain_name": "分布式训练",
  "target_features": ["分布式训练", "并行策略架构", "通信优化", "显存优化", "异构与容错"],
  "exclude_features": ["调度算法相关", "单机器训练"]
}
```

### Step 2：生成/编辑标签体系（菜单选项 2）

创建层级化的分类体系（一二级标签），三级标签由 LLM 在筛选时动态生成。

- 首次运行会生成默认模板文件 `label_system.json`
- 用编辑器打开该文件修改为你的分类标签，保存后按回车继续
- 历史版本可保存到 `label_saved/` 目录

标签体系示例：

```json
{
  "level1": ["0. 非核心领域", "1. 分布式训练/推理并行模式", "2. 训练通信原语与网络建模"],
  "level2": {
    "0. 非核心领域": ["通用分布式系统（非AI）", "其他领域"],
    "1. 分布式训练/推理并行模式": ["深度学习数据并行 (DDP/FSDP)", "大模型张量并行 (Tensor Parallel)"]
  }
}
```

### Step 3：开始筛选论文（菜单选项 3）

1. 选择输入的论文 JSON 文件（需包含 `title` 和 `abstract` 字段）
2. 系统自动多线程调用 LLM，对每篇论文进行分类
3. 支持 **中断续传**：按 `Ctrl+C` 安全中断，下次运行自动从断点继续
4. 中间结果实时保存到 `filtered_papers.json`

输入论文 JSON 格式示例：

```json
[
  {
    "title": "Efficient Distributed Training with Gradient Compression",
    "abstract": "We propose a novel gradient compression method...",
    "pdf_link": "https://doi.org/10.1145/xxxxx"
  }
]
```

### Step 4：过滤结果输出（菜单选项 4）

- 按一级标签统计论文数量
- 交互式选择要保留的标签类别
- 支持 `all`（保留全部）、`rel`（仅保留 relevance=Yes）
- 最终结果保存到 `final_result.json`

### 快速运行模式（命令行参数）

```bash
# 直接筛选指定文件
python main.py filter input_papers.json

# 直接过滤已有结果
python main.py result
```

## ⚙️ 配置说明

所有配置在 `config.py` 中，支持通过环境变量覆盖：

| 配置项 | 环境变量 | 默认值 | 说明 |
|--------|---------|--------|------|
| `API_KEY` | `LLM_API_KEY` | `""` | LLM API 密钥 |
| `BASE_URL` | `LLM_BASE_URL` | `https://dashscope.aliyuncs.com/compatible-mode/v1` | API 端点 |
| `MODEL_NAME` | `LLM_MODEL_NAME` | `qwen3-max` | 模型名称 |
| `TEMPERATURE` | `LLM_TEMPERATURE` | `0.3` | 生成温度 |
| `NUM_THREADS` | `FILTER_NUM_THREADS` | `10` | 并行线程数 |
| `BATCH_SIZE` | `FILTER_BATCH_SIZE` | `20` | 每批处理数量 |

### 切换不同的 LLM 提供商

系统使用 OpenAI 兼容的 API 格式，可轻松切换到其他提供商：

```bash
# 使用 OpenAI
$env:LLM_API_KEY = "sk-xxx"
$env:LLM_BASE_URL = "https://api.openai.com/v1"
$env:LLM_MODEL_NAME = "gpt-4o"

# 使用阿里通义千问（默认）
$env:LLM_API_KEY = "sk-xxx"
$env:LLM_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
$env:LLM_MODEL_NAME = "qwen3-max"

# 使用 DeepSeek
$env:LLM_API_KEY = "sk-xxx"
$env:LLM_BASE_URL = "https://api.deepseek.com/v1"
$env:LLM_MODEL_NAME = "deepseek-chat"

# 使用本地 Ollama
$env:LLM_API_KEY = "ollama"
$env:LLM_BASE_URL = "http://localhost:11434/v1"
$env:LLM_MODEL_NAME = "qwen2.5:72b"
```

## 📥 PDF 下载工具

筛选完成后，可使用下载脚本批量获取论文 PDF，按主题标签自动分类存放：

| 脚本 | 来源 | 方式 | 额外依赖 |
|------|------|------|----------|
| `download_acm_papers.py` | ACM Digital Library | 浏览器自动化 | `DrissionPage` |
| `download_ieee_papers.py` | IEEE Xplore | 浏览器自动化 | `DrissionPage` |
| `download_osdi_papers.py` | USENIX (OSDI/NSDI) | HTTP 直接下载 | `requests` |

使用前需修改脚本顶部的配置参数（`YEAR`、`JSON_FILE`、`OUTPUT_DIR`）：

```bash
python download_acm_papers.py
```

下载的 PDF 按 `OUTPUT_DIR/一级标签/二级标签/年份_论文标题.pdf` 结构组织。

## 🔧 各文件详细说明

### 核心模块

| 文件 | 用途 |
|------|------|
| `config.py` | 全局配置中心。API 参数、线程数、文件路径均在此定义，支持环境变量覆盖 |
| `main.py` | 程序主入口。提供交互式菜单驱动整个流程，也支持命令行快速执行模式 |
| `paper_filter.py` | 核心筛选引擎。使用 `ThreadPoolExecutor` 多线程调用 LLM API，支持分批处理、信号中断安全保存、断点续传。包含 LLM 响应解析（JSON + 正则 fallback） |
| `prompt_builder.py` | 提示词构建。将领域描述和标签体系组装为结构化的 Prompt，指导 LLM 进行论文分类 |
| `description_manager.py` | 描述管理。交互式编辑领域名称、目标特征和规避特征，读写 `description.json` |
| `label_generator.py` | 标签管理。管理一二级标签体系的创建、加载和编辑，三级标签由 LLM 动态生成 |
| `result_filter.py` | 结果过滤。对已筛选结果按一级标签进行统计和交互式过滤，输出最终结果 |
| `utils.py` | 工具函数。提供 JSON 文件读写、时间戳生成和格式化打印 |

### 数据文件

| 文件 | 用途 |
|------|------|
| `description.json` | 当前研究领域描述配置 |
| `label_system.json` | 当前标签体系定义 |
| `filtered_papers.json` | 筛选中间结果（全部论文 + 分类标注） |
| `final_result.json` | 按标签过滤后的最终结果 |
| `final_result_*.json` | 各会议的归档结果（如 SC24、NSDI25、SIGCOMM25 等） |
| `filter_state.json` | 筛选进度状态文件（运行时自动生成，完成后自动删除） |

### 辅助文件

| 文件/目录 | 用途 |
|-----------|------|
| `label_saved/` | 标签体系历史版本存档目录 |
| `compare_json.py` | 比较多个结果文件的论文标题差异（子集关系、独有论文等） |
| `comparison_result.txt` | `compare_json.py` 的运行输出 |

## 📋 LLM 输出格式

每篇论文经 LLM 分析后，会输出以下结构：

```json
{
  "relevance": "Yes/No",
  "reasoning": "判断理由",
  "keywords": "Keyword1 (English Term) - 中文解释\nKeyword2 ...",
  "theme_label": {
    "level1": "1. 分布式训练/推理并行模式",
    "level2": "深度学习数据并行 (DDP/FSDP)",
    "level3": "梯度同步策略优化",
    "full_path": "1. 分布式训练/推理并行模式 > 深度学习数据并行 (DDP/FSDP) > 梯度同步策略优化"
  }
}
```

## 📝 注意事项

1. **API 费用**：每篇论文会调用一次 LLM API，大量论文请注意费用
2. **中断恢复**：按 `Ctrl+C` 可安全中断，进度自动保存，再次运行可续传
3. **PDF 下载**：ACM 和 IEEE 下载需要机构网络访问权限或登录账号
4. **标签体系**：建议先用小批量测试，确认分类效果后再处理大量论文
