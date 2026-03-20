#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
IEEE论文PDF下载脚本
从已筛选的JSON文件中读取论文，按theme_label分类下载PDF
从IEEE URL中提取arnumber构建PDF下载链接

使用DrissionPage浏览器自动化工具，模拟真实浏览器访问绕过反爬虫机制

依赖安装:
    pip install DrissionPage
"""

import json
import os
import time
import shutil
import glob
import re

from DrissionPage import ChromiumPage, ChromiumOptions

# ============ 配置参数 ============
YEAR = 2024  # 可修改的年份变量
JSON_FILE = "./final_result.json"  # 输入的筛选结果JSON文件（相对路径）
OUTPUT_DIR = "./downloaded_papers"  # 输出根目录（相对路径）
DOWNLOAD_WAIT = 10  # 访问URL后等待下载的时间（秒）
IEEE_PDF_PREFIX = "https://ieeexplore.ieee.org/stamp/stamp.jsp?tp=&arnumber="  # IEEE PDF下载前缀
HEADLESS = False  # 是否使用无头模式（False表示显示浏览器窗口）
# 浏览器默认下载目录（Windows用户的Downloads文件夹）
BROWSER_DOWNLOAD_DIR = os.path.expanduser("~\\Downloads")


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


def extract_arnumber(pdf_link):
    """
    从IEEE URL中提取arnumber
    """
    if not pdf_link:
        return None
    match = re.search(r'arnumber=(\d+)', pdf_link)
    if match:
        return match.group(1)
    return None


def construct_ieee_pdf_url(pdf_link):
    """
    根据IEEE URL构建PDF下载链接
    """
    arnumber = extract_arnumber(pdf_link)
    if not arnumber:
        return None
    return IEEE_PDF_PREFIX + arnumber


def init_browser():
    """
    初始化浏览器，配置基本参数
    """
    co = ChromiumOptions()
    if HEADLESS:
        co.headless(True)
    co.set_argument('--disable-gpu')
    co.set_argument('--no-sandbox')
    co.set_argument('--disable-dev-shm-usage')
    co.set_pref('download.prompt_for_download', False)
    co.set_pref('download.directory_upgrade', True)
    co.set_pref('plugins.always_open_pdf_externally', True)
    co.set_pref('safebrowsing.enabled', False)
    page = ChromiumPage(co)
    print("浏览器已启动")
    return page


def wait_for_login(page):
    """
    等待用户完成登录（如果需要）
    """
    print()
    print("=" * 60)
    print("检查IEEE登录状态...")
    print("=" * 60)
    page.get("https://ieeexplore.ieee.org/")
    time.sleep(2)
    print()
    print("请检查浏览器窗口：")
    print("  1. 如果您已通过机构网络自动登录，直接按Enter继续")
    print("  2. 如果需要手动登录，请在浏览器中完成登录后按Enter继续")
    print("  3. 输入 'q' 退出程序")
    print()
    user_input = input("准备好后按Enter继续，或输入'q'退出: ").strip().lower()
    if user_input == 'q':
        print("用户取消操作")
        page.quit()
        exit(0)
    print("继续下载...")
    print()


def get_latest_pdf(download_dir, after_time):
    """
    获取下载目录中指定时间之后修改的最新PDF文件
    """
    pdf_files = glob.glob(os.path.join(download_dir, "*.pdf"))
    recent_pdfs = []
    for f in pdf_files:
        try:
            if os.path.getmtime(f) >= after_time:
                recent_pdfs.append(f)
        except:
            pass
    if not recent_pdfs:
        return None
    return max(recent_pdfs, key=os.path.getmtime)


def download_pdf_with_browser(page, url, download_dir, target_dir, target_filename):
    """
    使用浏览器下载PDF文件
    IEEE会先显示PDF页面，需要等待自动下载或点击按钮
    """
    try:
        print(f"  正在访问: {url}")
        start_time = time.time()
        
        # 访问IEEE PDF页面
        page.get(url)
        time.sleep(3)
        
        # 尝试点击下载按钮（多种方式）
        try:
            # 方法1: 查找并点击"打开"按钮（中文）
            open_button = page.ele('text:打开', timeout=2)
            if open_button:
                print("  找到'打开'按钮，正在点击...")
                open_button.click()
        except:
            pass
        
        try:
            # 方法2: 查找并点击"Open"按钮（英文）
            open_button = page.ele('text:Open', timeout=2)
            if open_button:
                print("  找到'Open'按钮，正在点击...")
                open_button.click()
        except:
            pass
        
        try:
            # 方法3: 查找下载图标按钮
            download_btn = page.ele('css:button[aria-label*="download"]', timeout=2)
            if download_btn:
                print("  找到下载按钮，正在点击...")
                download_btn.click()
        except:
            pass
        
        # 等待下载完成
        print(f"  等待下载完成...")
        time.sleep(DOWNLOAD_WAIT)
        
        downloaded_file = get_latest_pdf(download_dir, start_time)
        if downloaded_file:
            os.makedirs(target_dir, exist_ok=True)
            target_path = os.path.join(target_dir, target_filename)
            shutil.move(downloaded_file, target_path)
            print(f"  ✓ 下载成功: {target_path}")
            return True
        else:
            print(f"  ✗ 未找到下载的文件")
            return False
    except Exception as e:
        print(f"  ✗ 下载失败: {e}")
        return False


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


def main():
    """
    主函数
    """
    print("=" * 60)
    print("IEEE论文PDF下载工具")
    print("使用DrissionPage浏览器自动化")
    print("=" * 60)
    print()
    
    # 加载论文数据
    papers = load_papers(JSON_FILE)
    if not papers:
        return
    
    # 创建输出根目录
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    print(f"输出目录: {OUTPUT_DIR}")
    
    download_dir = BROWSER_DOWNLOAD_DIR
    print(f"浏览器下载目录: {download_dir}")
    
    # 初始化浏览器
    page = init_browser()
    
    try:
        # 等待用户登录（如果需要）
        wait_for_login(page)
        
        # 统计信息
        success_count = 0
        failed_count = 0
        skipped_count = 0
        failed_papers = []
        
        print()
        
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
            
            # 构建IEEE PDF下载链接
            ieee_pdf_url = construct_ieee_pdf_url(pdf_link)
            if not ieee_pdf_url:
                print(f"  ✗ 无法解析arnumber: {pdf_link}")
                skipped_count += 1
                continue
            
            arnumber = extract_arnumber(pdf_link)
            print(f"  arnumber: {arnumber}")
            print(f"  PDF URL: {ieee_pdf_url}")
            
            # 创建目标目录结构: OUTPUT_DIR/level1/level2/
            target_dir = os.path.join(OUTPUT_DIR, level1, level2)
            os.makedirs(target_dir, exist_ok=True)
            
            # 生成文件名
            clean_title = sanitize_filename(title)
            filename = f"{YEAR}_{clean_title}.pdf"
            save_path = os.path.join(target_dir, filename)
            
            # 检查文件是否已存在
            if os.path.exists(save_path):
                print(f"  ⊙ 文件已存在，跳过: {save_path}")
                skipped_count += 1
                continue
            
            # 下载PDF
            if download_pdf_with_browser(page, ieee_pdf_url, download_dir, target_dir, filename):
                success_count += 1
            else:
                failed_count += 1
                failed_papers.append({
                    'title': title,
                    'pdf_link': pdf_link,
                    'pdf_url': ieee_pdf_url
                })
            
            print()
            time.sleep(1)  # 避免请求过快
        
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
                print(f"    原始链接: {fp['pdf_link']}")
                print(f"    PDF URL: {fp['pdf_url']}")
        
    finally:
        print()
        print("正在关闭浏览器...")
        page.quit()


if __name__ == "__main__":
    main()
