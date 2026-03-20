# -*- coding: utf-8 -*-
"""
改进版论文筛选系统 v2
主程序入口

流程：
1. 输入/编辑研究领域描述（目标特征 + 规避特征）
2. 生成标签体系供用户确认
3. 多线程筛选论文
4. 按一级标题过滤输出
"""

import os
import sys

# 添加当前目录到路径
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

from utils import load_json, save_json, print_header, print_separator
from config import (
    DESCRIPTION_FILE, LABEL_SYSTEM_FILE, 
    FILTERED_PAPERS_FILE, FINAL_RESULT_FILE
)
from description_manager import edit_description, display_description, load_description
from label_generator import generate_and_confirm_labels, load_label_system
from paper_filter import filter_papers_parallel, load_filter_state, clear_filter_state
from result_filter import interactive_filter, save_final_result, get_level1_statistics


def select_input_file():
    """选择输入文件"""
    print_header("选择输入论文文件")
    
    # 尝试列出一些常见位置
    common_paths = [
        "../distributed_systems/",
        "../computer_network/",
        "../NeurIPS/",
        "./"
    ]
    
    json_files = []
    for path in common_paths:
        full_path = os.path.join(current_dir, path)
        if os.path.exists(full_path):
            files = [f for f in os.listdir(full_path) if f.endswith('.json')]
            for f in files[:5]:  # 每个目录最多显示5个
                json_files.append(os.path.join(path, f))
    
    if json_files:
        print("发现以下JSON文件:")
        for i, f in enumerate(json_files[:10]):
            print(f"  [{i}] {f}")
        print()
    
    file_path = input("请输入论文JSON文件路径: ").strip()
    
    # 处理相对路径
    if not os.path.isabs(file_path):
        file_path = os.path.join(current_dir, file_path)
    
    if os.path.exists(file_path):
        return file_path
    else:
        print(f"文件不存在: {file_path}")
        return None


def main():
    """主流程"""
    print_header("论文筛选系统 v2")
    print("流程: 描述 -> 标签体系 -> 筛选 -> 过滤输出")
    print_separator()
    
    while True:
        print("\n主菜单:")
        print("  1. 编辑研究领域描述")
        print("  2. 生成/编辑标签体系")
        print("  3. 开始筛选论文")
        print("  4. 过滤结果（按一级标签）")
        print("  5. 查看当前配置")
        print("  0. 退出")
        
        choice = input("\n请选择 (0-5): ").strip()
        
        if choice == '0':
            print("再见！")
            break
        
        elif choice == '1':
            # 编辑描述
            edit_description()
        
        elif choice == '2':
            # 生成标签体系
            desc = load_description()
            if not desc.get("target_features"):
                print("请先设置研究领域描述（选项1）")
                continue
            generate_and_confirm_labels(desc)
        
        elif choice == '3':
            # 开始筛选
            desc = load_description()
            label_system = load_label_system()
            
            if not desc.get("target_features"):
                print("请先设置研究领域描述（选项1）")
                continue
            
            if not label_system:
                print("请先生成标签体系（选项2）")
                continue
            
            # 检查是否存在未完成任务
            state = load_filter_state()
            start_index = 0
            existing_results = None
            input_file = None
            
            if state:
                print_header("发现未完成的任务")
                print(f"  输入文件: {state.get('input_file', '未知')}")
                print(f"  进度: {state.get('processed_count', 0)}/{state.get('total_count', '?')}")
                print(f"  上次更新: {state.get('last_update', '未知')}")
                print_separator()
                
                print("\n选择操作:")
                print("  c - 继续上次任务")
                print("  r - 重新开始（清除进度）")
                print("  q - 取消返回")
                
                action = input("\n请选择 (c/r/q): ").strip().lower()
                
                if action == 'c':
                    # 继续上次任务
                    input_file = state.get('input_file')
                    if not input_file or not os.path.exists(input_file):
                        print(f"上次的输入文件不存在: {input_file}")
                        print("请选择重新开始或取消")
                        continue
                    
                    start_index = state.get('processed_count', 0)
                    
                    # 加载已有结果
                    output_file = state.get('output_file', FILTERED_PAPERS_FILE)
                    if os.path.exists(output_file):
                        existing_results = load_json(output_file)
                    
                    print(f"\n✓ 将从第 {start_index + 1} 篇论文继续处理")
                    
                elif action == 'r':
                    # 重新开始
                    clear_filter_state()
                    print("✓ 已清除之前的进度")
                    
                else:
                    # 取消
                    continue
            
            # 如果没有继续任务，选择新的输入文件
            if not input_file:
                input_file = select_input_file()
                if not input_file:
                    continue
            
            # 加载论文
            papers = load_json(input_file)
            if not papers:
                print("无法加载论文文件")
                continue
            
            print(f"\n已加载 {len(papers)} 篇论文")
            
            if start_index == 0:
                confirm = input("确认开始筛选? (y/n): ").strip().lower()
                if confirm != 'y':
                    continue
            
            # 执行筛选
            results = filter_papers_parallel(
                papers, desc, label_system, 
                output_file=FILTERED_PAPERS_FILE,
                start_index=start_index,
                existing_results=existing_results,
                input_file_path=input_file
            )
            
            # 如果被中断则返回
            if results is None:
                continue
            
            # 询问是否立即过滤
            if results:
                do_filter = input("\n是否立即按一级标签过滤? (y/n): ").strip().lower()
                if do_filter == 'y':
                    filtered = interactive_filter(results)
                    if filtered:
                        save_final_result(filtered)
        
        elif choice == '4':
            # 过滤结果
            papers = load_json(FILTERED_PAPERS_FILE)
            if not papers:
                print(f"未找到筛选结果文件: {FILTERED_PAPERS_FILE}")
                continue
            
            filtered = interactive_filter(papers)
            if filtered:
                save_final_result(filtered)
        
        elif choice == '5':
            # 查看配置
            desc = load_description()
            label_system = load_label_system()
            
            display_description(desc)
            
            if label_system:
                print_header("标签体系概览")
                level1_labels = label_system.get("level1", [])
                for l1 in level1_labels:
                    l2_count = len(label_system.get("level2", {}).get(l1, []))
                    print(f"  {l1} ({l2_count}个二级)")
            else:
                print("\n（标签体系未生成）")


def quick_run():
    """快速运行模式（用于命令行参数）"""
    if len(sys.argv) < 2:
        main()
        return
    
    action = sys.argv[1]
    
    if action == "filter" and len(sys.argv) >= 3:
        # 快速筛选: python main.py filter input.json
        input_file = sys.argv[2]
        desc = load_description()
        label_system = load_label_system()
        
        if not desc.get("target_features") or not label_system:
            print("请先配置描述和标签体系")
            return
        
        papers = load_json(input_file)
        if papers:
            filter_papers_parallel(papers, desc, label_system, FILTERED_PAPERS_FILE)
    
    elif action == "result":
        # 快速过滤结果
        papers = load_json(FILTERED_PAPERS_FILE)
        if papers:
            filtered = interactive_filter(papers)
            if filtered:
                save_final_result(filtered)
    
    else:
        main()


if __name__ == "__main__":
    quick_run()
