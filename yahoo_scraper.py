#!/usr/bin/env python3
"""
Yahoo Auctions Image Scraper
Extracts image URLs from Yahoo Auctions and saves to Excel/CSV
"""
import os, csv, time, re, shutil
from urllib.parse import urlparse
from openpyxl import load_workbook
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager

import sys
try:
    from config import PipelineConfig
except ModuleNotFoundError:
    script_dir = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else os.getcwd()
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    from config import PipelineConfig

excel_path = r"C:\Users\yuki-haru\Documents\メイン管理データ.xlsx"
base_dir = r"C:\Users\yuki-haru\Documents\eBayImages"
sheet_name = "Sheet1"
col_n_index = 14  # N列 (Yahoo URL)
ad_col_index = 30  # AD列 (公開画像URL)
max_images = 5
public_url_base = "https://djc-kiku.biz/eBayImages"
out_csv_name = "yahoo_images.csv"

def create_driver(headless=True):
    chrome_options = Options()
    if headless:
        chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=chrome_options)

def looks_like_image_url(url: str) -> bool:
    if not isinstance(url, str):
        return False
    path = urlparse(url).path.lower()
    return path.endswith((".jpg", ".jpeg", ".png", ".webp"))

def normalize_img_url(url: str) -> str:
    return url

def scrape_yahoo_images(yahoo_url: str, limit: int = max_images, headless: bool = True):
    driver = create_driver(headless=headless)
    urls, seen = [], set()
    try:
        driver.get(yahoo_url)
        time.sleep(1.2)
        html = driver.page_source
        cand = re.findall(
            r'https?://[^"\']*auctions\.c\.yimg\.jp[^"\']*\.(?:jpg|jpeg|png|webp)',
            html,
            re.IGNORECASE
        )
        for u in cand:
            u = normalize_img_url(u)
            if not looks_like_image_url(u) or u in seen:
                continue
            seen.add(u)
            urls.append(u)
            if len(urls) >= limit:
                break
        urls = [u.strip() for u in urls if isinstance(u, str) and u.strip()]
    except Exception as e:
        print(f"画像抽出失敗: {e}")
    finally:
        driver.quit()
    return urls[:limit]

def extract_auction_id(yahoo_url: str) -> str:
    if not isinstance(yahoo_url, str) or not yahoo_url:
        return ""
    return yahoo_url.strip().rstrip("/").split("/")[-1]

def make_public_urls(aid: str, count: int, public_url_base: str):
    return [f"{public_url_base}/{aid}/{aid}_{i:02d}.jpg" for i in range(1, count + 1)]

def safe_save_workbook(wb, target_path, retries=5, wait=1.5):
    os.makedirs(os.path.dirname(target_path), exist_ok=True)
    tmp_path = target_path + ".tmp"
    last_err = None
    for i in range(retries):
        try:
            wb.save(tmp_path)
            if os.path.exists(target_path):
                bak = target_path + ".bak"
                shutil.copy2(target_path, bak)
            shutil.move(tmp_path, target_path)
            return True
        except Exception as e:
            last_err = e
            time.sleep(wait)
    try:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
    except:
        pass
    print(f"Excel保存に失敗しました: {last_err}")
    return False

def verify_excel_saved(path, sheet, ad_col, rows=10):
    try:
        wb2 = load_workbook(path, read_only=True, data_only=True)
        ws2 = wb2[sheet]
        vals = []
        for r in range(2, 2 + rows):
            vals.append(ws2.cell(row=r, column=ad_col).value)
        wb2.close()
        print("保存検証(AD列 先頭10行):", vals)
        return any(v not in (None, "") for v in vals)
    except Exception as e:
        print("保存検証で例外:", e)
        return False

def process_and_save(config: PipelineConfig, max_images: int = 5):
    """Process Yahoo Auctions URLs from Excel and save results"""
    print("Yahoo画像→公開画像URL抽出＆Excel/CSV保存")
    wb = load_workbook(config.excel_path)
    ws = wb[config.sheet1_name]
    rows_for_csv = []
    
    col_n_index = 14
    ad_col_index = 30

    for row_idx in range(2, ws.max_row + 1):
        cell_value = ws.cell(row=row_idx, column=col_n_index).value
        if not isinstance(cell_value, str):
            continue
        if "auctions.yahoo.co.jp" not in cell_value:
            continue
        yahoo_url = cell_value.strip()
        aid = extract_auction_id(yahoo_url)
        img_urls = scrape_yahoo_images(yahoo_url, max_images)
        public_urls = make_public_urls(aid, len(img_urls), config.public_base_url)

        ws.cell(row=row_idx, column=ad_col_index).value = "|".join(public_urls)
        print(f"行{row_idx} {aid}: {len(public_urls)}枚 - Excel書込みOK")
        rows_for_csv.append([row_idx, aid] + public_urls)

    ok = safe_save_workbook(wb, config.excel_path)
    wb.close()
    if ok:
        print(f"Excel保存完了: {config.excel_path}")
        verified = verify_excel_saved(config.excel_path, config.sheet1_name, ad_col_index)
        if not verified:
            print("警告: 保存後のAD列検証で未反映の可能性があります")
    else:
        print(f"Excel保存失敗: {config.excel_path}")

    os.makedirs(config.image_dir, exist_ok=True)
    out_csv = os.path.join(config.image_dir, "yahoo_images.csv")
    with open(out_csv, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        header = ["Row", "AuctionID"] + [f"Image{i+1}" for i in range(max_images)]
        w.writerow(header)
        for row in rows_for_csv:
            row = row + [""] * (max_images + 2 - len(row))
            w.writerow(row)
    print(f"CSV保存完了: {out_csv}")

def main():
    config = PipelineConfig.from_env()
    print("Configuration loaded.")
    print(f"Excel path: {config.excel_path}")
    print(f"Base directory: {config.image_dir}")
    print(f"Public URL base: {config.public_base_url}")
    max_images = 5
    print(f"Max images: {max_images}")
    process_and_save(config, max_images)

if __name__ == "__main__":
    main()
