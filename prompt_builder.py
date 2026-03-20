# -*- coding: utf-8 -*-
"""提示词构建器 - 基于描述生成简洁精准的筛选提示词"""


def build_filter_prompt(desc, label_system):
    """
    基于描述和标签体系构建筛选提示词
    
    Args:
        desc: 领域描述 {domain_name, target_features, exclude_features}
        label_system: 标签体系 {level1: [...], level2: {...}}
                     注意：level3由LLM动态生成
    
    Returns:
        str: 筛选提示词
    """
    domain = desc.get("domain_name", "目标领域")
    targets = desc.get("target_features", [])
    excludes = desc.get("exclude_features", [])
    
    # 构建一二级标签说明
    label_desc = _build_label_description(label_system)
    
    prompt = f"""你是最强大脑，请分析论文与「{domain}」的相关性。

## 目标特征（满足任一即可能相关）
{_format_list(targets)}

## 规避特征（满足任一即不相关）
{_format_list(excludes)}

## 标签体系（一二级）
{label_desc}

## 输出要求
1. 选择最匹配的一、二级标签
2. **三级标签由你根据论文内容生成**，应具体描述论文的核心贡献
3. relevance仅作初步参考，最终以theme_label为准
4. 每篇论文必须有theme_label

## 输出格式
```json
{{
  "relevance": "Yes/No",
  "reasoning": "简要判断理由",
  "keywords": "Keyword1 (English Term) - 中文解释\\nKeyword2 (English Term) - 中文解释\\nKeyword3 (English Term) - 中文解释",
  "theme_label": {{
    "level1": "选择的一级标签",
    "level2": "选择的二级标签",
    "level3": "根据论文内容生成的三级标签",
    "full_path": "一级 > 二级 > 三级"
  }}
}}
```"""

    return prompt


def _format_list(items):
    """格式化列表为带序号的文本"""
    if not items:
        return "（无）"
    return "\n".join([f"{i}. {item}" for i, item in enumerate(items, 1)])


def _build_label_description(label_system):
    """构建标签体系描述（仅一二级）"""
    if not label_system:
        return "（未设置标签体系）"
    
    lines = []
    level1_labels = label_system.get("level1", [])
    level2_map = label_system.get("level2", {})
    
    for l1 in level1_labels:
        lines.append(f"### {l1}")
        l2_list = level2_map.get(l1, [])
        for l2 in l2_list:
            lines.append(f"  - {l2}")
    
    return "\n".join(lines)


def format_paper_prompt(base_prompt, title, abstract):
    """格式化单篇论文的筛选提示"""
    return f"""{base_prompt}

---
## 待分析论文

**标题**: {title}

**摘要**: {abstract}

请按输出格式返回JSON。"""


if __name__ == "__main__":
    # 测试
    test_desc = {
        "domain_name": "分布式训练系统",
        "target_features": ["通信优化", "并行策略", "容错机制"],
        "exclude_features": ["任务调度", "资源分配"]
    }
    
    test_labels = {
        "level1": ["0. 非核心领域", "1. 通信优化"],
        "level2": {
            "0. 非核心领域": ["其他"],
            "1. 通信优化": ["梯度压缩", "拓扑优化"]
        }
    }
    
    prompt = build_filter_prompt(test_desc, test_labels)
    print(prompt)
