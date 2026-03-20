#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ACM论文PDF下载脚本
从已筛选的JSON文件中读取论文，按theme_label分类下载PDF
通过DOI构建ACM PDF下载链接

使用DrissionPage浏览器自动化工具，模拟真实浏览器访问绕过反爬虫机制

依赖安装:
    pip install DrissionPage
"""

import json
import os
import time
import shutil
import glob

from DrissionPage import ChromiumPage, ChromiumOptions

# ============ 配置参数 ============
YEAR = 2023  # 可修改的年份变量
JSON_FILE = "./final_result.json"  # 输入的筛选结果JSON文件（相对路径）
OUTPUT_DIR = "./downloaded_papers"  # 输出根目录（相对路径）
DOWNLOAD_WAIT = 10  # 访问URL后等待下载的时间（秒）
ACM_PDF_PREFIX = "https://dl.acm.org/doi/pdf/"  # ACM PDF下载前缀
DOI_PREFIX = "https://doi.org/"  # DOI前缀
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


def extract_doi(doi_url):
    """
    从DOI URL中提取DOI标识符
    """
    if not doi_url:
        return None
    if doi_url.startswith(DOI_PREFIX):
        return doi_url[len(DOI_PREFIX):]
    if doi_url.startswith("10."):
        return doi_url
    return None


def construct_acm_pdf_url(doi_url):
    """
    根据DOI URL构建ACM PDF下载链接
    """
    doi = extract_doi(doi_url)
    if not doi:
        return None
    return ACM_PDF_PREFIX + doi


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
    print("检查ACM登录状态...")
    print("=" * 60)
    page.get("https://dl.acm.org/")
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
    """
    try:
        print(f"  正在下载: {url}")
        start_time = time.time()
        
        # 使用JavaScript触发下载
        js_code = f'''
            var a = document.createElement('a');
            a.href = "{url}";
            a.target = "_blank";
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
        '''
        page.run_js(js_code)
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
    print("ACM论文PDF下载工具")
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
            
            # 构建ACM PDF下载链接
            acm_pdf_url = construct_acm_pdf_url(pdf_link)
            if not acm_pdf_url:
                print(f"  ✗ 无法解析DOI: {pdf_link}")
                skipped_count += 1
                continue
            
            print(f"  DOI: {extract_doi(pdf_link)}")
            print(f"  PDF URL: {acm_pdf_url}")
            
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
            if download_pdf_with_browser(page, acm_pdf_url, download_dir, target_dir, filename):
                success_count += 1
            else:
                failed_count += 1
                failed_papers.append({
                    'title': title,
                    'doi_url': pdf_link,
                    'pdf_url': acm_pdf_url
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
                print(f"    DOI: {fp['doi_url']}")
                print(f"    PDF: {fp['pdf_url']}")
        
    finally:
        print()
        print("正在关闭浏览器...")
        page.quit()


if __name__ == "__main__":
    main()
