# -*- coding: utf-8 -*-
"""标签生成器 - 管理一二级标签体系（文件编辑模式）
   注：三级标签在筛选论文时由LLM动态生成
"""

from utils import load_json, save_json, print_header, print_separator
from config import LABEL_SYSTEM_FILE


def load_label_system():
    """加载标签体系（仅包含一二级标签）"""
    data = load_json(LABEL_SYSTEM_FILE)
    if data:
        # 只返回一二级标签，忽略level3
        return {
            "level1": data.get("level1", []),
            "level2": data.get("level2", {}),
            "_expanded_description": data.get("_expanded_description", {})
        }
    return None


def save_label_system(label_system):
    """保存标签体系到文件"""
    return save_json(label_system, LABEL_SYSTEM_FILE)


def create_default_label_system():
    """创建默认标签体系模板"""
    return {
        "level1": [
            "0. 非核心领域",
            "1. 一级分类A",
            "2. 一级分类B"
        ],
        "level2": {
            "0. 非核心领域": ["其他领域", "边缘相关"],
            "1. 一级分类A": ["二级分类A1", "二级分类A2"],
            "2. 一级分类B": ["二级分类B1", "二级分类B2"]
        },
        "_note": "三级标签在筛选时由LLM根据论文内容动态生成"
    }


def display_label_summary(label_system):
    """显示标签体系摘要"""
    if not label_system:
        print("（标签体系为空）")
        return
    
    print_header("标签体系摘要（一二级）")
    
    level1_labels = label_system.get("level1", [])
    level2_map = label_system.get("level2", {})
    
    for l1 in level1_labels:
        l2_list = level2_map.get(l1, [])
        print(f"  {l1}")
        for l2 in l2_list:
            print(f"    └─ {l2}")
    
    print("\n注：三级标签在筛选时由LLM动态生成")


def wait_for_file_edit():
    """等待用户完成文件编辑"""
    print_separator()
    print(f"请在编辑器中打开并编辑: {LABEL_SYSTEM_FILE}")
    print("编辑完成后，按回车键继续...")
    input()
    
    # 重新加载
    label_system = load_label_system()
    if label_system:
        print("✓ 标签体系已重新加载")
        return label_system
    else:
        print("✗ 加载失败，请检查JSON格式")
        return None


def setup_label_system(desc=None):
    """设置标签体系（文件编辑模式）
    
    Args:
        desc: 领域描述（可选，用于兼容性）
    """
    print_header("设置标签体系")
    
    # 检查现有文件
    existing = load_label_system()
    
    if existing and existing.get("level1"):
        print("已有标签体系:")
        display_label_summary(existing)
        
        choice = input("\n操作: (u)使用现有 / (e)编辑文件: ").strip().lower()
        
        if choice == 'u':
            return existing
        elif choice == 'e':
            return wait_for_file_edit()
    else:
        # 创建默认模板
        print("未找到标签体系，创建默认模板...")
        default = create_default_label_system()
        save_label_system(default)
        print(f"✓ 模板已创建: {LABEL_SYSTEM_FILE}")
        print("请编辑文件设置您的一二级标签")
        return wait_for_file_edit()
    
    return existing


# 别名
generate_and_confirm_labels = setup_label_system


if __name__ == "__main__":
    labels = setup_label_system()
    if labels:
        display_label_summary(labels)
