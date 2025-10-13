#!/usr/bin/env python3
import os
from pathlib import Path
from dataclasses import dataclass
from typing import Optional, List
import requests
from openpyxl import load_workbook
from dotenv import load_dotenv

MIN_SIZE = 5 * 1024
MAX_SIZE = 10 * 1024 * 1024
ALLOWED_EXT = (".jpg", ".jpeg", ".png", ".gif", ".webp")

@dataclass
class Config:
    public_base_url: str
    image_dir: Path
    excel_path: Path

    @classmethod
    def from_env(cls, env_path: Optional[str] = None):
        if env_path:
            load_dotenv(env_path)
        public_base_url = os.getenv("PUBLIC_BASE_URL", "").rstrip("/")
        image_dir = Path(os.getenv("IMAGE_DIR", "C:/Users/yuki-haru/eBayImages"))
        excel_path = Path(os.getenv("EXCEL_PATH", "C:/Users/yuki-haru/Downloads/listings.xlsx"))
        return cls(public_base_url, image_dir, excel_path)

def is_image_url_ok(url: str, timeout=8) -> bool:
    if not url.lower().startswith("https://"):
        return False
    if not url.lower().endswith(ALLOWED_EXT):
        return False
    try:
        r = requests.head(url, timeout=timeout, allow_redirects=True)
        if r.status_code != 200 or "image" not in (r.headers.get("Content-Type") or ""):
            r = requests.get(url, timeout=timeout, stream=True)
        ct = r.headers.get("Content-Type", "")
        if "image" not in ct:
            return False
        size = r.headers.get("Content-Length")
        if size is not None:
            size = int(size)
        else:
            body = requests.get(url, timeout=timeout).content
            size = len(body)
        return (MIN_SIZE <= size <= MAX_SIZE)
    except Exception:
        return False

def normalize_url(u: str) -> str:
    if not u:
        return ""
    s = str(u).strip()
    if s.startswith("[") and "](" in s and s.endswith(")"):
        try:
            s = s.split("](", 1)[1][:-1].strip()
        except Exception:
            pass
    s = s.strip("[]()<>\"'")
    if s.startswith("http://"):
        s = "https://" + s[7:]
    return s

def collect_row_urls(row_cells: List[str], max_count=5) -> List[str]:
    out = []
    for v in row_cells:
        if len(out) >= max_count:
            break
        url = normalize_url(v)
        if url and is_image_url_ok(url):
            out.append(url)
    return out

def process_excel(cfg: Config):
    wb = load_workbook(cfg.excel_path)
    ws = wb.active
    headers = [str(c.value or "").strip() for c in ws[1]]
    img_cols = []
    for name in ["Image1","Image2","Image3","Image4","Image5"]:
        if name in headers:
            img_cols.append(headers.index(name)+1)
    results = []
    for r in ws.iter_rows(min_row=2, values_only=True):
        row_vals = []
        for idx in img_cols:
            row_vals.append(r[idx-1] if idx-1 < len(r) else "")
        urls = collect_row_urls(row_vals, 5)
        results.append(urls)
    return results

if __name__ == "__main__":
    cfg = Config.from_env()
    urls_per_row = process_excel(cfg)
    for i, urls in enumerate(urls_per_row, start=2):
        print(f"Row{i}: {len(urls)} urls")
        for u in urls:
            print("  ", u)
