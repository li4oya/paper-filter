# -*- coding: utf-8 -*-
"""论文筛选器 - 多线程筛选论文（支持中断续传和分批处理）"""

import re
import os
import json
import signal
import hashlib
from datetime import datetime
from tqdm import tqdm
from concurrent.futures import ThreadPoolExecutor, as_completed
from openai import OpenAI

from config import API_KEY, BASE_URL, MODEL_NAME, TEMPERATURE, NUM_THREADS, BATCH_SIZE, STATE_FILE
from prompt_builder import build_filter_prompt, format_paper_prompt
from utils import save_json, load_json, get_timestamp

# 全局中断标志
_interrupted = False


def _signal_handler(signum, frame):
    """处理中断信号"""
    global _interrupted
    _interrupted = True
    print("\n\n⚠️  检测到中断信号，正在安全保存进度...")


def _compute_hash(obj):
    """计算对象的哈希值用于检测配置变更"""
    json_str = json.dumps(obj, sort_keys=True, ensure_ascii=False)
    return hashlib.md5(json_str.encode()).hexdigest()[:8]


def load_filter_state():
    """加载筛选进度状态"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    state_file = os.path.join(current_dir, STATE_FILE)
    return load_json(state_file)


def save_filter_state(state):
    """保存筛选进度状态"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    state_file = os.path.join(current_dir, STATE_FILE)
    state["last_update"] = get_timestamp()
    return save_json(state, state_file)


def clear_filter_state():
    """清除筛选进度状态"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    state_file = os.path.join(current_dir, STATE_FILE)
    if os.path.exists(state_file):
        os.remove(state_file)
        return True
    return False


def create_client():
    """创建OpenAI客户端"""
    return OpenAI(api_key=API_KEY, base_url=BASE_URL)


def clean_json_text(text):
    """清理JSON文本，处理常见的格式问题"""
    # 替换值中未转义的换行符 (但在引号内)
    # 这是一个简单的近似处理
    return text.replace('\n', '\\n').replace('\r', '')

def parse_response(response_text):
    """解析LLM响应"""
    result = {
        "relevance": "No",
        "reasoning": "",
        "keywords": "",
        "theme_label": {
            "level1": "0. 非核心领域",
            "level2": "其他",
            "level3": "未分类",
            "full_path": "0. 非核心领域 > 其他 > 未分类"
        }
    }
    
    if not response_text:
        return result
    
    data = None
    try:
        # 1. 尝试提取并解析标准JSON block
        json_match = re.search(r'```json\s*(.*?)\s*```', response_text, re.DOTALL)
        if json_match:
            json_str = json_match.group(1)
            # 尝试修复常见的换行问题
            try:
                data = json.loads(json_str)
            except json.JSONDecodeError:
                # 尝试简单清理后再次解析
                # 注意：这里不能简单替换所有换行，因为外层结构需要保留
                # 只能寄希望于 dirtyjson 等库，或者依赖 regex fallback
                pass
        
        # 2. 如果没找到block或解析失败，尝试直接解析全文
        if data is None:
            try:
                data = json.loads(response_text)
            except:
                pass
                
        # 3. 如果成功解析了JSON
        if data:
            result["relevance"] = data.get("relevance", "No")
            result["reasoning"] = data.get("reasoning", "")
            result["keywords"] = data.get("keywords", "")
            
            tl = data.get("theme_label", {})
            if isinstance(tl, dict):
                result["theme_label"] = {
                    "level1": tl.get("level1", "0. 非核心领域"),
                    "level2": tl.get("level2", "其他"),
                    "level3": tl.get("level3", "未分类"),
                    "full_path": tl.get("full_path", "")
                }
                if not result["theme_label"]["full_path"]:
                    result["theme_label"]["full_path"] = (
                        f"{result['theme_label']['level1']} > "
                        f"{result['theme_label']['level2']} > "
                        f"{result['theme_label']['level3']}"
                    )
            return result

    except Exception as e:
        print(f"JSON解析异常: {e}")

    # 4. Fallback: 正则表达式提取 (针对JSON解析失败的情况)
    # 提取 relevance
    rel_match = re.search(r'"relevance"\s*:\s*"(Yes|No)"', response_text, re.IGNORECASE)
    if rel_match:
        result["relevance"] = rel_match.group(1)
    
    # 提取 reasoning
    reason_match = re.search(r'"reasoning"\s*:\s*"(.*?)"', response_text)
    if reason_match:
        result["reasoning"] = reason_match.group(1)
    
    # 提取 keywords (可能包含换行)
    kw_match = re.search(r'"keywords"\s*:\s*"(.*?)"', response_text, re.DOTALL)
    if kw_match:
        result["keywords"] = kw_match.group(1)

    # 提取 theme_label 字段
    l1_match = re.search(r'"level1"\s*:\s*"(.*?)"', response_text)
    if l1_match:
        result["theme_label"]["level1"] = l1_match.group(1)
        
    l2_match = re.search(r'"level2"\s*:\s*"(.*?)"', response_text)
    if l2_match:
        result["theme_label"]["level2"] = l2_match.group(1)
        
    l3_match = re.search(r'"level3"\s*:\s*"(.*?)"', response_text)
    if l3_match:
        result["theme_label"]["level3"] = l3_match.group(1)
    
    # 更新 full_path
    if l1_match or l2_match or l3_match:
        result["theme_label"]["full_path"] = (
            f"{result['theme_label']['level1']} > "
            f"{result['theme_label']['level2']} > "
            f"{result['theme_label']['level3']}"
        )
    
    return result


def filter_single_paper(client, base_prompt, paper):
    """筛选单篇论文"""
    title = paper.get("title", "No Title")
    abstract = paper.get("abstract", "")
    
    if not abstract:
        return {
            "relevance": "No",
            "reasoning": "无摘要",
            "keywords": "",
            "theme_label": {
                "level1": "0. 非核心领域",
                "level2": "无摘要",
                "level3": "无法分析",
                "full_path": "0. 非核心领域 > 无摘要 > 无法分析"
            }
        }
    
    full_prompt = format_paper_prompt(base_prompt, title, abstract)
    
    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": "你是最强大脑，擅长学术论文分析与分类。"},
                {"role": "user", "content": full_prompt}
            ],
            temperature=TEMPERATURE,
            max_tokens=800
        )
        
        text = response.choices[0].message.content.strip()
        return parse_response(text)
        
    except Exception as e:
        return {
            "relevance": "No",
            "reasoning": f"API错误: {str(e)[:50]}",
            "keywords": "",
            "theme_label": {
                "level1": "0. 非核心领域",
                "level2": "处理失败",
                "level3": "API错误",
                "full_path": "0. 非核心领域 > 处理失败 > API错误"
            }
        }


def filter_papers_parallel(papers, desc, label_system, output_file=None,
                            batch_size=None, start_index=0, existing_results=None,
                            input_file_path=None):
    """
    多线程并行筛选论文（支持中断续传和分批处理）
    
    Args:
        papers: 论文列表
        desc: 领域描述
        label_system: 标签体系
        output_file: 输出文件路径（用于中间保存）
        batch_size: 每批处理数量，默认使用配置值
        start_index: 开始处理的索引（用于断点恢复）
        existing_results: 已有的结果列表（用于断点恢复）
        input_file_path: 输入文件路径（用于状态记录）
    
    Returns:
        list: 筛选后的论文列表，如果中断则返回None
    """
    global _interrupted
    _interrupted = False
    
    # 使用配置的批次大小
    if batch_size is None:
        batch_size = BATCH_SIZE
    
    # 构建基础提示词
    base_prompt = build_filter_prompt(desc, label_system)
    
    # 创建客户端
    client = create_client()
    
    # 准备结果列表（如果有已存结果则使用）
    if existing_results:
        results = [(i, r) for i, r in enumerate(existing_results)]
    else:
        results = []
    
    # 待处理的论文
    remaining_papers = papers[start_index:]
    total_count = len(papers)
    remaining_count = len(remaining_papers)
    
    # 计算批次信息
    total_batches = (remaining_count + batch_size - 1) // batch_size
    
    print(f"\n{'='*60}")
    print(f"  论文筛选任务")
    print(f"{'='*60}")
    print(f"  总论文数: {total_count}")
    print(f"  已处理:   {start_index}")
    print(f"  待处理:   {remaining_count}")
    print(f"  批次大小: {batch_size}")
    print(f"  总批次数: {total_batches}")
    print(f"  线程数:   {NUM_THREADS}")
    print(f"{'='*60}")
    print(f"\n💡 提示: 按 Ctrl+C 可安全中断并保存进度\n")
    
    # 设置信号处理
    original_handler = signal.signal(signal.SIGINT, _signal_handler)
    
    # 配置哈希（用于检测配置变更）
    desc_hash = _compute_hash(desc)
    label_hash = _compute_hash(label_system)
    
    # 初始化状态
    state = {
        "input_file": input_file_path or "",
        "output_file": output_file or "",
        "total_count": total_count,
        "processed_count": start_index,
        "batch_size": batch_size,
        "start_time": get_timestamp(),
        "desc_hash": desc_hash,
        "label_hash": label_hash
    }
    
    try:
        # 分批处理
        for batch_idx in range(total_batches):
            if _interrupted:
                break
            
            batch_start = batch_idx * batch_size
            batch_end = min(batch_start + batch_size, remaining_count)
            batch_papers = remaining_papers[batch_start:batch_end]
            
            # 实际的全局索引
            global_start = start_index + batch_start
            
            print(f"\n📦 批次 {batch_idx + 1}/{total_batches} (论文 {global_start+1}-{global_start+len(batch_papers)}/{total_count})")
            
            # 多线程处理当前批次
            batch_results = []
            with ThreadPoolExecutor(max_workers=NUM_THREADS) as executor:
                future_to_paper = {
                    executor.submit(filter_single_paper, client, base_prompt, paper): (global_start + i, paper)
                    for i, paper in enumerate(batch_papers)
                }
                
                for future in tqdm(as_completed(future_to_paper), 
                                   total=len(batch_papers), 
                                   desc=f"批次{batch_idx+1}进度"):
                    if _interrupted:
                        # 取消剩余任务
                        for f in future_to_paper:
                            f.cancel()
                        break
                    
                    idx, paper = future_to_paper[future]
                    try:
                        filter_result = future.result(timeout=60)
                        paper_result = paper.copy()
                        paper_result.update(filter_result)
                        batch_results.append((idx, paper_result))
                    except Exception as e:
                        paper_result = paper.copy()
                        paper_result.update({
                            "relevance": "No",
                            "reasoning": f"处理异常: {str(e)[:50]}",
                            "keywords": "",
                            "theme_label": {
                                "level1": "0. 非核心领域",
                                "level2": "处理失败",
                                "level3": "异常",
                                "full_path": "0. 非核心领域 > 处理失败 > 异常"
                            }
                        })
                        batch_results.append((idx, paper_result))
            
            # 添加批次结果
            results.extend(batch_results)
            
            # 更新并保存状态
            state["processed_count"] = global_start + len(batch_results)
            save_filter_state(state)
            
            # 保存中间结果
            if output_file:
                # 按原始顺序排序并保存
                results.sort(key=lambda x: x[0])
                temp_results = [r[1] for r in results]
                save_json(temp_results, output_file)
            
            if _interrupted:
                break
            
            # 批次完成提示
            yes_count = sum(1 for _, r in results if r.get("relevance") == "Yes")
            print(f"✓ 批次完成 | 已处理: {state['processed_count']}/{total_count} | 相关: {yes_count}")
    
    finally:
        # 恢复原始信号处理
        signal.signal(signal.SIGINT, original_handler)
    
    # 检查是否被中断
    if _interrupted:
        print(f"\n{'='*60}")
        print(f"  ⏸️  任务已中断")
        print(f"{'='*60}")
        print(f"  已处理: {state['processed_count']}/{total_count}")
        print(f"  进度已保存，下次运行可继续")
        print(f"{'='*60}\n")
        return None
    
    # 全部完成，清除状态
    clear_filter_state()
    
    # 按原始顺序排序
    results.sort(key=lambda x: x[0])
    final_results = [r[1] for r in results]
    
    # 保存最终结果
    if output_file:
        save_json(final_results, output_file)
        print(f"\n✓ 结果已保存至 {output_file}")
    
    # 统计
    yes_count = sum(1 for r in final_results if r.get("relevance") == "Yes")
    print(f"\n{'='*60}")
    print(f"  ✅ 筛选完成")
    print(f"{'='*60}")
    print(f"  总数:   {len(final_results)}")
    print(f"  相关:   {yes_count}")
    print(f"  不相关: {len(final_results)-yes_count}")
    print(f"{'='*60}\n")
    
    return final_results


if __name__ == "__main__":
    # 测试
    test_papers = [
        {
            "title": "Test Paper",
            "abstract": "This is a test abstract about distributed training."
        }
    ]
    
    test_desc = {
        "domain_name": "分布式训练",
        "target_features": ["通信优化"],
        "exclude_features": []
    }
    
    test_labels = {
        "level1": ["0. 非核心领域", "1. 通信优化"],
        "level2": {"0. 非核心领域": ["其他"], "1. 通信优化": ["梯度压缩"]},
        "level3": {"0. 非核心领域>其他": ["未分类"], "1. 通信优化>梯度压缩": ["Top-K"]}
    }
    
    results = filter_papers_parallel(test_papers, test_desc, test_labels)
    print(json.dumps(results, ensure_ascii=False, indent=2))
