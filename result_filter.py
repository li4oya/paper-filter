# -*- coding: utf-8 -*-
"""结果过滤器 - 根据用户选择的一级标签过滤论文"""

from utils import load_json, save_json, print_header, print_separator
from config import FILTERED_PAPERS_FILE, FINAL_RESULT_FILE


def get_level1_statistics(papers):
    """统计各一级标签的论文数量"""
    stats = {}
    for paper in papers:
        tl = paper.get("theme_label", {})
        level1 = tl.get("level1", "未分类")
        stats[level1] = stats.get(level1, 0) + 1
    
    # 按数量排序
    sorted_stats = sorted(stats.items(), key=lambda x: x[1], reverse=True)
    return sorted_stats


def display_level1_options(stats):
    """显示一级标签选项"""
    print_header("一级标签统计")
    
    for i, (label, count) in enumerate(stats):
        print(f"  [{i}] {label}: {count} 篇")
    
    print_separator()


def filter_by_level1(papers, selected_labels):
    """根据选中的一级标签过滤论文"""
    if not selected_labels:
        return papers
    
    filtered = []
    for paper in papers:
        tl = paper.get("theme_label", {})
        level1 = tl.get("level1", "")
        if level1 in selected_labels:
            filtered.append(paper)
    
    return filtered


def interactive_filter(papers):
    """交互式过滤流程"""
    if not papers:
        print("没有论文可供过滤")
        return []
    
    # 获取统计
    stats = get_level1_statistics(papers)
    
    # 显示选项
    display_level1_options(stats)
    
    print("\n请选择要保留的一级标签 (多个用逗号分隔，如 1,2,3)")
    print("输入 'all' 保留全部，输入 'rel' 只保留relevance=Yes的论文")
    
    choice = input("请选择: ").strip().lower()
    
    if choice == 'all':
        selected = [label for label, _ in stats]
    elif choice == 'rel':
        return [p for p in papers if p.get("relevance") == "Yes"]
    else:
        try:
            indices = [int(x.strip()) for x in choice.split(',') if x.strip().isdigit()]
            selected = [stats[i][0] for i in indices if 0 <= i < len(stats)]
        except:
            print("输入无效，保留全部")
            selected = [label for label, _ in stats]
    
    # 过滤
    filtered = filter_by_level1(papers, selected)
    
    print(f"\n已选择 {len(selected)} 个一级标签，筛选出 {len(filtered)} 篇论文")
    
    return filtered


def save_final_result(papers, output_file=None):
    """保存最终结果"""
    if output_file is None:
        output_file = FINAL_RESULT_FILE
    
    save_json(papers, output_file)
    print(f"✓ 最终结果已保存至 {output_file}")
    
    # 显示摘要
    print_header("结果摘要")
    stats = get_level1_statistics(papers)
    for label, count in stats:
        print(f"  {label}: {count} 篇")
    print(f"\n共计: {len(papers)} 篇")


def filter_and_save(input_file=None, output_file=None):
    """完整的过滤并保存流程"""
    if input_file is None:
        input_file = FILTERED_PAPERS_FILE
    
    papers = load_json(input_file)
    if not papers:
        print(f"无法加载文件: {input_file}")
        return []
    
    print(f"已加载 {len(papers)} 篇论文")
    
    # 交互式过滤
    filtered = interactive_filter(papers)
    
    # 保存
    if filtered:
        save_final_result(filtered, output_file)
    
    return filtered


if __name__ == "__main__":
    # 测试
    filter_and_save()
