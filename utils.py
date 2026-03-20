# -*- coding: utf-8 -*-
"""通用工具函数"""

import json
import os
from datetime import datetime


def load_json(filepath):
    """加载JSON文件"""
    if not os.path.exists(filepath):
        return None
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"加载JSON失败 {filepath}: {e}")
        return None


def save_json(data, filepath, indent=2):
    """保存JSON文件"""
    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=indent)
        return True
    except Exception as e:
        print(f"保存JSON失败 {filepath}: {e}")
        return False


def get_timestamp():
    """获取时间戳"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def print_header(text):
    """打印标题"""
    print(f"\n{'='*60}")
    print(f"  {text}")
    print(f"{'='*60}")


def print_separator():
    """打印分隔线"""
    print("-" * 60)
