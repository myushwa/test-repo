#!/usr/bin/env python3
"""
Excel Processor with DeepL Translation
Price calculation, translation, and URL conversion
"""
import os, math, re
from pathlib import Path
from urllib.parse import urlparse
from dataclasses import dataclass
import openpyxl
from openpyxl import load_workbook
try:
    import deepl
    DEEPL_AVAILABLE = True
except ImportError:
    DEEPL_AVAILABLE = False
    print("Warning: deepl not installed. Translation will be skipped.")

import sys
try:
    from config import PipelineConfig
except ModuleNotFoundError:
    script_dir = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else os.getcwd()
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    from config import PipelineConfig

@dataclass
class PricingConfig:
    usd_rate: float = 140.0
    ebay_fee: float = 0.1325
    payment_fee: float = 0.029
    shipping_cost_usd: float = 25.0
    customs_rate: float = 0.25
    profit_margin: float = 0.15
    min_price_usd: float = 99.99

BRAND_CANDIDATES = [
    "PATEK PHILIPPE", "GRAND SEIKO", "TAG HEUER",
    "PIAGET", "OMEGA", "ROLEX", "BVLGARI", "SEIKO", "CITIZEN",
    "LONGINES", "CARTIER", "IWC", "TUDOR", "PANERAI", "HAMILTON", "CASIO"
]

TRANSLATION_DICT = {
    'パテックフィリップ': 'PATEK PHILIPPE',
    'ピアジェ': 'PIAGET',
    'オメガ': 'OMEGA',
    'ロレックス': 'ROLEX',
    'ブルガリ': 'BVLGARI',
    'タグホイヤー': 'TAG HEUER',
    'セイコー': 'SEIKO',
    'シチズン': 'CITIZEN',
}

HTML_TMPL = """<p><b>IMPORTANT PRICING NOTICE</b></p><ul><li><b>All prices include estimated import duties and taxes (25%)</b></li><li>No hidden fees - customs clearance included</li><li>Free worldwide shipping via DHL Express</li><li>You pay once at checkout - no surprise charges upon delivery</li></ul><p><b>Shipping Information</b></p><ul><li>Free worldwide shipping via DHL Express</li><li>Average delivery time: 3-10 business days</li><li>Full tracking provided within 24 hours</li><li>Professional packaging for safe delivery</li></ul><p><b>Product Details</b></p><ul><li>100% authentic Japanese products</li><li>Carefully inspected before shipping</li><li>Watch movement parts for repair/restoration</li><li>Professional quality components</li></ul><p><b>Customer Satisfaction</b></p><p>We are committed to providing exceptional service.<br>Please contact us with any questions before purchasing.<br>We respond within 12 hours and guarantee prompt resolution of any issues.</p><p><b>Return Policy</b></p><p>30-day return window for all items (buyer pays return shipping).<br>Items must be in original condition.</p><p style="text-align:center;"><b>Thank you for choosing authentic Japanese products from our store.</b></p>"""

O_FIXED = 205766519020
P_FIXED = 260391188020
Q_FIXED = 49364555020

def calculate_ebay_price(jpy_price, cfg: PricingConfig):
    if jpy_price is None or str(jpy_price).strip() == "":
        return cfg.min_price_usd
    try:
        jpy = float(jpy_price)
    except Exception:
        return cfg.min_price_usd
    cost_usd = max(jpy, 0.0) / cfg.usd_rate
    base = cost_usd + cfg.shipping_cost_usd
    base_with_customs = base * (1.0 + cfg.customs_rate)
    denom = (1.0 - cfg.ebay_fee - cfg.payment_fee) * (1.0 - cfg.profit_margin)
    price = base_with_customs / denom if denom > 0 else cfg.min_price_usd
    price = math.floor(price) + 0.99
    return round(max(price, cfg.min_price_usd), 2)

def extract_brand(title: str) -> str:
    if not title:
        return ""
    t = str(title).upper()
    for b in sorted(BRAND_CANDIDATES, key=len, reverse=True):
        if re.search(rf"\b{re.escape(b)}\b", t):
            return b
    first = re.split(r"[\s/,:;()-]+", t)[0]
    return first if len(first) >= 3 else ""

def convert_image_url(old: str) -> str:
    """Convert old format URL to new format: https://djc-kiku.biz/eBayImages/work/cID/raw_n.ext"""
    if not old:
        return ""
    s = str(old).strip().replace("http://", "https://")
    try:
        p = urlparse(s)
        path = p.path
    except Exception:
        path = s
    m = re.search(r"/eBayImages/([^/]+)/([^/_]+?)[_-]?(\d+)\.(\w+)$", path, re.IGNORECASE)
    if m:
        folder = m.group(1)
        idx = m.group(3).lstrip("0") or "0"
        ext = m.group(4)
        folder_c = re.sub(r"^v", "c", folder, flags=re.IGNORECASE)
        new_path = f"/eBayImages/work/{folder_c}/raw_{idx}.{ext}"
        return f"https://djc-kiku.biz{new_path}"
    if "/eBayImages/work/" in s:
        return s
    return s

def deepl_translate(jp_text, translator):
    """Translate Japanese text to English using DeepL"""
    if not jp_text or not translator:
        return jp_text or "Title - Authentic From Japan"
    
    t = str(jp_text)
    for jp, en in TRANSLATION_DICT.items():
        t = t.replace(jp, en)
    
    if t.isascii():
        return t
    
    if all(not c.isalpha() and not c.isdigit() for c in t):
        return "Title - Authentic From Japan"
    
    try:
        result = translator.translate_text(t, source_lang="JA", target_lang="EN-US")
        return result.text
    except Exception as e:
        print(f"Translation error: {e}")
        return t

def safe_get(ws, r, c):
    try:
        return ws.cell(row=r, column=c).value
    except Exception:
        return None

def process_workbook(
    config: PipelineConfig,
    pricing_cfg: PricingConfig = None,
    use_translation: bool = True,
    skip_empty_title: bool = True
):
    """
    Process Excel workbook with pricing, translation, and URL conversion
    
    Args:
        config: PipelineConfig with paths and API keys
        pricing_cfg: PricingConfig for price calculation
        use_translation: Whether to use DeepL translation (requires API key)
        skip_empty_title: Skip rows with empty titles in Sheet4 output
    """
    if pricing_cfg is None:
        pricing_cfg = PricingConfig()
    
    translator = None
    if use_translation and DEEPL_AVAILABLE and config.deepl_api_key:
        try:
            translator = deepl.Translator(config.deepl_api_key)
            print("DeepL translator initialized")
        except Exception as e:
            print(f"Failed to initialize DeepL translator: {e}")
            use_translation = False
    elif use_translation:
        print("DeepL translation requested but not available (missing API key or library)")
        use_translation = False
    
    xlsx = Path(config.excel_path)
    wb = openpyxl.load_workbook(xlsx)
    
    if config.sheet1_name not in wb.sheetnames:
        raise ValueError(f"{config.sheet1_name} not found")
    if config.sheet3_name not in wb.sheetnames:
        wb.create_sheet(config.sheet3_name)
    if config.sheet4_name not in wb.sheetnames:
        wb.create_sheet(config.sheet4_name)
    
    ws1 = wb[config.sheet1_name]
    ws3 = wb[config.sheet3_name]
    ws4 = wb[config.sheet4_name]
    
    if ws3.cell(row=1, column=4).value in (None, ""):
        ws3.cell(row=1, column=4).value = "Title(EN)"
    if ws3.cell(row=1, column=6).value in (None, ""):
        ws3.cell(row=1, column=6).value = "Price(USD)"
    
    if ws3.max_row >= 2:
        for r in range(2, ws3.max_row + 1):
            ws3.cell(row=r, column=4).value = None
            ws3.cell(row=r, column=6).value = None
    
    write_row = 2
    for r in range(2, ws1.max_row + 1):
        jp_title = ws1.cell(row=r, column=2).value
        jpy_price = ws1.cell(row=r, column=3).value
        
        if (jp_title is None or str(jp_title).strip() == "") and (jpy_price in (None, "")):
            write_row += 1
            continue
        
        if jp_title and str(jp_title).strip() and use_translation:
            en_title = deepl_translate(str(jp_title), translator)
        else:
            en_title = "Title - Authentic From Japan"
        
        if len(en_title) > 70:
            en_title = en_title[:70] + " - Authentic From Japan"
        elif "Authentic From Japan" not in en_title:
            en_title = en_title + " - Authentic From Japan"
        
        usd_price = calculate_ebay_price(jpy_price, pricing_cfg)
        
        ws3.cell(row=write_row, column=4).value = en_title
        ws3.cell(row=write_row, column=6).value = usd_price
        write_row += 1
    
    header_row = ["A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M", "N", "O", "P", "Q"]
    if safe_get(ws4, 1, 1) in (None, ""):
        for col, val in enumerate(header_row, start=1):
            ws4.cell(row=1, column=col).value = val
    
    if ws4.max_row >= 2:
        ws4.delete_rows(2, ws4.max_row - 1)
    
    last = ws3.max_row
    for r in range(2, last + 1):
        s3_B = ws3.cell(row=r, column=2).value
        s3_C = ws3.cell(row=r, column=3).value
        s3_D = ws3.cell(row=r, column=4).value
        s3_F = ws3.cell(row=r, column=6).value
        s3_H = ws3.cell(row=r, column=8).value
        
        if skip_empty_title and (not s3_D or str(s3_D).strip() == ""):
            continue
        
        A = s3_B
        B = s3_C
        C = s3_D
        D = extract_brand(C)
        E = s3_F
        F = 1
        G = ""
        H = convert_image_url(s3_H)
        I = J = K = ""
        L = 3000
        M = HTML_TMPL
        N = "Fixed Price"
        O = O_FIXED
        P = P_FIXED
        Q = Q_FIXED
        
        ws4.append([A, B, C, D, E, F, G, H, I, J, K, L, M, N, O, P, Q])
    
    wb.save(xlsx)
    print(f"[OK] Sheet3/Sheet4 更新 (Translation: {use_translation}): {xlsx}")
    
    export_sheet4_to_apiup(
        src_path=str(xlsx),
        dst_path=config.apiup_path,
        src_sheet=config.sheet4_name,
        dst_sheet="Sheet4"
    )
    print(f"[OK] APIup.xlsx Sheet4 にコピー: {config.apiup_path}")

def export_sheet4_to_apiup(src_path, dst_path, src_sheet="Sheet4", dst_sheet="Sheet4"):
    wb_src = openpyxl.load_workbook(src_path, data_only=True)
    if src_sheet not in wb_src.sheetnames:
        raise ValueError(f"{src_sheet} not found in {src_path}")
    ws_src = wb_src[src_sheet]
    
    rows = [list(r) for r in ws_src.iter_rows(values_only=True)]
    header = rows[0] if rows else []
    data_rows = rows[1:] if len(rows) >= 2 else []
    
    if os.path.exists(dst_path):
        wb_dst = openpyxl.load_workbook(dst_path)
    else:
        wb_dst = openpyxl.Workbook()
    
    if dst_sheet in wb_dst.sheetnames:
        ws_dst = wb_dst[dst_sheet]
        if ws_dst.max_row >= 2:
            ws_dst.delete_rows(2, ws_dst.max_row - 1)
        if ws_dst.cell(row=1, column=1).value in (None, "") and header:
            for col, v in enumerate(header, start=1):
                ws_dst.cell(row=1, column=col).value = v
    else:
        ws_dst = wb_dst.create_sheet(dst_sheet)
        for col, v in enumerate(header, start=1):
            ws_dst.cell(row=1, column=col).value = v
    
    for row in data_rows:
        ws_dst.append(row)
    
    wb_dst.save(dst_path)
    wb_src.close()

if __name__ == "__main__":
    config = PipelineConfig.from_env()
    pricing_cfg = PricingConfig()
    
    issues = config.validate()
    if issues:
        print("Configuration issues found:")
        for issue in issues:
            print(f"  - {issue}")
        print("\nProceeding with available configuration...")
    
    use_translation = config.deepl_api_key is not None
    process_workbook(
        config=config,
        pricing_cfg=pricing_cfg,
        use_translation=use_translation,
        skip_empty_title=True
    )
