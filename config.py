# -*- coding: utf-8 -*-
"""配置文件 - 支持环境变量覆盖"""

import os

# API 配置（优先从环境变量读取）
API_KEY = os.environ.get("LLM_API_KEY", "")  # 请设置环境变量 LLM_API_KEY 或在此处填入
BASE_URL = os.environ.get("LLM_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
MODEL_NAME = os.environ.get("LLM_MODEL_NAME", "qwen3-max")
TEMPERATURE = float(os.environ.get("LLM_TEMPERATURE", "0.3"))

# 多线程配置
NUM_THREADS = int(os.environ.get("FILTER_NUM_THREADS", "10"))
BATCH_SIZE = int(os.environ.get("FILTER_BATCH_SIZE", "20"))

# 文件路径（相对于项目根目录）
STATE_FILE = "filter_state.json"
DESCRIPTION_FILE = "description.json"
LABEL_SYSTEM_FILE = "label_system.json"
FILTERED_PAPERS_FILE = "filtered_papers.json"
FINAL_RESULT_FILE = "final_result.json"
