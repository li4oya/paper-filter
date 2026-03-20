# -*- coding: utf-8 -*-
"""描述管理器 - 管理目标特征和规避特征"""

from utils import load_json, save_json, print_header, print_separator
from config import DESCRIPTION_FILE


def create_default_description():
    """创建默认描述结构"""
    return {
        "domain_name": "",  # 研究领域名称
        "target_features": [],  # 目标特征列表
        "exclude_features": [],  # 规避特征列表
    }


def load_description():
    """加载描述配置"""
    desc = load_json(DESCRIPTION_FILE)
    if desc is None:
        desc = create_default_description()
    return desc


def save_description(desc):
    """保存描述配置"""
    return save_json(desc, DESCRIPTION_FILE)


def input_multiline(prompt):
    """多行输入，空行结束"""
    print(prompt)
    print("(每行输入一条，输入空行结束)")
    lines = []
    while True:
        line = input().strip()
        if not line:
            break
        lines.append(line)
    return lines


def edit_description():
    """交互式编辑描述"""
    desc = load_description()
    
    print_header("编辑研究领域描述")
    
    # 领域名称
    current_name = desc.get("domain_name", "")
    print(f"\n当前领域名称: {current_name or '(未设置)'}")
    new_name = input("请输入研究领域名称 (回车保持不变): ").strip()
    if new_name:
        desc["domain_name"] = new_name
    
    print_separator()
    
    # 目标特征
    print("\n【目标特征】- 论文应具备的特征")
    current_targets = desc.get("target_features", [])
    if current_targets:
        print("当前目标特征:")
        for i, t in enumerate(current_targets, 1):
            print(f"  {i}. {t}")
    
    choice = input("\n是否重新编辑目标特征? (y/n): ").strip().lower()
    if choice == 'y':
        desc["target_features"] = input_multiline("\n请输入目标特征:")
    
    print_separator()
    
    # 规避特征
    print("\n【规避特征】- 论文应避免的特征")
    current_excludes = desc.get("exclude_features", [])
    if current_excludes:
        print("当前规避特征:")
        for i, e in enumerate(current_excludes, 1):
            print(f"  {i}. {e}")
    
    choice = input("\n是否重新编辑规避特征? (y/n): ").strip().lower()
    if choice == 'y':
        desc["exclude_features"] = input_multiline("\n请输入规避特征:")
    
    # 保存
    save_description(desc)
    print("\n✓ 描述已保存")
    
    return desc


def display_description(desc):
    """显示描述内容"""
    print_header(f"研究领域: {desc.get('domain_name', '未设置')}")
    
    print("\n【目标特征】")
    for t in desc.get("target_features", []):
        print(f"  ✓ {t}")
    
    print("\n【规避特征】")
    for e in desc.get("exclude_features", []):
        print(f"  ✗ {e}")


if __name__ == "__main__":
    desc = edit_description()
    display_description(desc)
