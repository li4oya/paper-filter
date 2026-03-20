#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OSDI/USENIX论文PDF下载脚本
从已筛选的JSON文件中读取论文，按theme_label分类下载PDF

由于USENIX的PDF链接是直接URL（如 https://www.usenix.org/system/files/osdi25-xxx.pdf），
可以使用requests直接下载，无需浏览器自动化。

依赖安装:
    pip install requests
"""

import json
import os
import time
import requests

# ============ 配置参数 ============
YEAR = 2024  # 可修改的年份变量
JSON_FILE = "./final_result.json"  # 输入的筛选结果JSON文件（相对路径）
OUTPUT_DIR = "./downloaded_papers"  # 输出根目录（相对路径）
REQUEST_TIMEOUT = 60  # 请求超时时间（秒）
RETRY_COUNT = 3  # 下载失败时的重试次数
RETRY_DELAY = 2  # 重试间隔（秒）

# 请求头，模拟浏览器访问
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'application/pdf,*/*',
    'Accept-Language': 'en-US,en;q=0.9,zh-CN;q=0.8,zh;q=0.7',
}


def sanitize_filename(filename):
    """
    清理文件名，移除Windows和Linux系统中的非法字符
    """
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '')
    filename = filename.strip().strip('.')
    max_length = 200
    if len(filename) > max_length:
        filename = filename[:max_length]
    return filename


def sanitize_dirname(dirname):
    """
    清理目录名，将路径分隔符等特殊字符转义
    """
    dirname = dirname.replace('/', '_')
    dirname = dirname.replace('\\', '_')
    invalid_chars = '<>:"|?*'
    for char in invalid_chars:
        dirname = dirname.replace(char, '')
    dirname = dirname.strip().strip('.')
    return dirname


def load_papers(json_file):
    """
    从JSON文件加载论文数据
    """
    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            papers = json.load(f)
        print(f"成功加载 {len(papers)} 篇论文")
        return papers
    except FileNotFoundError:
        print(f"错误: 找不到文件 {json_file}")
        return []
    except json.JSONDecodeError as e:
        print(f"错误: JSON解析失败 - {e}")
        return []


def get_theme_path(paper):
    """
    从论文的theme_label中获取分类路径
    返回: (level1, level2) 元组
    """
    theme_label = paper.get('theme_label', {})
    if isinstance(theme_label, dict):
        level1 = theme_label.get('level1', 'Unknown')
        level2 = theme_label.get('level2', 'Unknown')
    else:
        level1 = 'Unknown'
        level2 = 'Unknown'
    return sanitize_dirname(level1), sanitize_dirname(level2)


def download_pdf(url, save_path, session):
    """
    使用requests下载PDF文件
    返回: (成功标志, 错误信息)
    """
    for attempt in range(RETRY_COUNT):
        try:
            response = session.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT, stream=True)
            
            if response.status_code == 200:
                # 检查是否为PDF内容
                content_type = response.headers.get('Content-Type', '')
                if 'pdf' not in content_type.lower() and not url.endswith('.pdf'):
                    return False, f"非PDF内容 (Content-Type: {content_type})"
                
                # 写入文件
                with open(save_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                
                # 验证文件大小
                file_size = os.path.getsize(save_path)
                if file_size < 1000:  # 小于1KB可能是错误页面
                    os.remove(save_path)
                    return False, f"文件过小 ({file_size} bytes)，可能是错误页面"
                
                return True, None
            else:
                error_msg = f"HTTP {response.status_code}"
                if attempt < RETRY_COUNT - 1:
                    print(f"    重试 ({attempt + 1}/{RETRY_COUNT})...")
                    time.sleep(RETRY_DELAY)
                else:
                    return False, error_msg
                    
        except requests.exceptions.Timeout:
            error_msg = "请求超时"
            if attempt < RETRY_COUNT - 1:
                print(f"    重试 ({attempt + 1}/{RETRY_COUNT})...")
                time.sleep(RETRY_DELAY)
            else:
                return False, error_msg
                
        except requests.exceptions.RequestException as e:
            error_msg = str(e)
            if attempt < RETRY_COUNT - 1:
                print(f"    重试 ({attempt + 1}/{RETRY_COUNT})...")
                time.sleep(RETRY_DELAY)
            else:
                return False, error_msg
    
    return False, "达到最大重试次数"


def main():
    """
    主函数
    """
    print("=" * 60)
    print("OSDI/USENIX论文PDF下载工具")
    print("使用requests直接下载")
    print("=" * 60)
    print()
    
    # 加载论文数据
    papers = load_papers(JSON_FILE)
    if not papers:
        return
    
    # 创建输出根目录
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    print(f"输出目录: {OUTPUT_DIR}")
    print()
    
    # 创建requests会话（复用连接）
    session = requests.Session()
    
    # 统计信息
    success_count = 0
    failed_count = 0
    skipped_count = 0
    failed_papers = []
    
    # 遍历每篇论文
    for idx, paper in enumerate(papers, 1):
        title = paper.get('title', 'Untitled')
        level1, level2 = get_theme_path(paper)
        pdf_link = paper.get('pdf_link', '')
        
        print(f"[{idx}/{len(papers)}] {title}")
        print(f"  分类: {level1} > {level2}")
        
        # 检查PDF链接
        if not pdf_link:
            print("  ✗ 缺少PDF链接，跳过")
            skipped_count += 1
            continue
        
        print(f"  PDF URL: {pdf_link}")
        
        # 创建目标目录结构: OUTPUT_DIR/level1/level2/
        target_dir = os.path.join(OUTPUT_DIR, level1, level2)
        os.makedirs(target_dir, exist_ok=True)
        
        # 生成文件名
        clean_title = sanitize_filename(title)
        filename = f"{YEAR}_{clean_title}.pdf"
        save_path = os.path.join(target_dir, filename)
        
        # 检查文件是否已存在
        if os.path.exists(save_path):
            print(f"  ⊙ 文件已存在，跳过")
            skipped_count += 1
            continue
        
        # 下载PDF
        print(f"  正在下载...")
        success, error = download_pdf(pdf_link, save_path, session)
        
        if success:
            file_size = os.path.getsize(save_path) / 1024 / 1024  # MB
            print(f"  ✓ 下载成功 ({file_size:.2f} MB)")
            success_count += 1
        else:
            print(f"  ✗ 下载失败: {error}")
            failed_count += 1
            failed_papers.append({
                'title': title,
                'pdf_link': pdf_link,
                'error': error
            })
        
        print()
        time.sleep(0.5)  # 避免请求过快
    
    # 关闭会话
    session.close()
    
    # 输出统计信息
    print("=" * 60)
    print("下载完成统计")
    print("=" * 60)
    print(f"总计: {len(papers)} 篇")
    print(f"成功: {success_count} 篇")
    print(f"失败: {failed_count} 篇")
    print(f"跳过: {skipped_count} 篇")
    
    if failed_papers:
        print()
        print("失败列表:")
        for fp in failed_papers:
            print(f"  - {fp['title']}")
            print(f"    链接: {fp['pdf_link']}")
            print(f"    错误: {fp['error']}")


if __name__ == "__main__":
    main()
