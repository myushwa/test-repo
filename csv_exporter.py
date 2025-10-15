#!/usr/bin/env python3
"""
CSV Exporter - Export eBay draft listings from Excel to CSV
"""
import pandas as pd
import re, csv, os, glob, datetime
from openpyxl import load_workbook

import sys
try:
    from config import PipelineConfig
except ModuleNotFoundError:
    script_dir = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else os.getcwd()
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    from config import PipelineConfig

def normalize_image_urls(s):
    if pd.isna(s):
        return ""
    s = str(s).replace("\r", "\n")
    s = re.sub(r"[ \t\u3000]+", " ", s).replace("\n", ",")
    urls = []
    for p in [x.strip() for x in s.split(",") if x.strip()]:
        if p.lower().startswith(("http://", "https://")):
            urls.append(p)
    seen, out = set(), []
    for u in urls:
        if u not in seen:
            seen.add(u)
            out.append(u)
    return ",".join(out)

def sanitize_number(x):
    if pd.isna(x):
        return ""
    s = str(x).replace(",", "").strip()
    z2h = str.maketrans("０１２３４５６７８９．－", "0123456789.-")
    return s.translate(z2h)

def shrink_desc(s):
    if pd.isna(s):
        return ""
    s = re.sub(r"<div[^>]*>|</div>|<span[^>]*>|</span>", "", str(s), flags=re.I)
    s = re.sub(r"[\r\n]+", " ", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip()

def nonempty(v):
    if v is None:
        return False
    s = str(v).strip()
    return not (s == "" or s.lower() in ("nan", "none"))

def read_template_all(folder):
    template_csv = os.path.join(folder, "eBay-draft-listing-template.csv")
    if not os.path.exists(template_csv):
        raise FileNotFoundError(f"テンプレCSVが見つかりません: {template_csv}")
    try:
        with open(template_csv, "r", encoding="utf-8-sig", newline="") as f:
            raw = f.read().splitlines()
    except UnicodeDecodeError:
        with open(template_csv, "r", encoding="utf-8", newline="") as f:
            raw = f.read().splitlines()
    lines = [ln for ln in raw]
    header_idx = next(i for i, ln in enumerate(lines) if ln and not ln.startswith("#"))
    header_cols = lines[header_idx].split(",")
    print("Using template:", template_csv)
    return lines, header_idx, header_cols

def safe_int(x, default=None):
    try:
        return int(str(x).strip())
    except Exception:
        return default

def append_result_log(rows, result_csv_path, result_log_path):
    header = ["timestamp", "result_csv", "line_number", "status", "sku", "url"]
    file_exists = os.path.exists(result_log_path)
    with open(result_log_path, "a", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=",", quotechar='"', quoting=csv.QUOTE_MINIMAL, lineterminator="\n")
        if not file_exists:
            w.writerow(header)
        for r in rows:
            w.writerow([r.get(k, "") for k in header])
    print("Appended result log:", result_log_path, "rows:", len(rows))

def read_result_csv_and_log(path, header_cols, rows_out):
    try:
        df = pd.read_csv(path, encoding="utf-8-sig")
    except UnicodeDecodeError:
        df = pd.read_csv(path)
    cols = {c.lower(): c for c in df.columns}
    status_col = cols.get("status") or "Status"
    link_col = next((c for c in df.columns if "Link" in c or "link" in c), None)
    line_col = cols.get("linenumber") or cols.get("line number") or "LineNumber"

    print("\n=== Upload result summary ===")
    if link_col is None:
        print("リンク列が見つかりません。列名:", list(df.columns))
        return

    sku_idx = header_cols.index("Custom label") if "Custom label" in header_cols else None
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    base = os.path.basename(path)
    append_rows = []

    for i, row in df.iterrows():
        st = str(row.get(status_col, "")).strip()
        link = str(row.get(link_col, "")).strip()
        if st == "" or st.lower() == "nan":
            continue
        if link == "" or link.lower() == "nan":
            continue
        ln_val = row.get(line_col, None)
        ln = safe_int(ln_val, default=i + 1)
        if ln is None:
            continue
        sku = ""
        if sku_idx is not None and 0 <= (ln - 1) < len(rows_out):
            sku = str(rows_out[ln - 1][sku_idx])
        print(f"{ln:>3} | {st:8} | SKU={sku} | {link}")
        append_rows.append({
            "timestamp": ts,
            "result_csv": base,
            "line_number": ln,
            "status": st,
            "sku": sku,
            "url": link
        })
    if append_rows:
        result_log = os.path.join(os.path.dirname(path), "eBay_upload_result_log.csv")
        append_result_log(append_rows, path, result_log)

def main(config=None):
    if config is None:
        config = PipelineConfig.from_env()
    
    if not os.path.exists(config.excel_path):
        raise FileNotFoundError(config.excel_path)
    lines, header_idx, header_cols = read_template_all(config.csv_output_dir)
    df = pd.read_excel(config.excel_path, sheet_name=config.sheet3_name, header=0)

    def cell(r, c):
        if r < 0 or r >= len(df):
            return ""
        v = df.iloc[r, c]
        return "" if pd.isna(v) else v

    action_col = header_cols[0]
    rows_out = []
    start_row = 1
    for r in range(start_row, len(df)):
        out = {h: "" for h in header_cols}
        out[action_col] = "Draft"
        if "Custom label" in out:
            out["Custom label"] = str(cell(r, df.columns.get_loc("Custom label (SKU)"))) if "Custom label (SKU)" in df.columns else ""
        if "Category ID" in out:
            out["Category ID"] = str(cell(r, df.columns.get_loc("Category ID"))) if "Category ID" in df.columns else ""
        if "Title" in out:
            out["Title"] = str(cell(r, df.columns.get_loc("Title")))[:80] if "Title" in df.columns else ""
        if "UPC" in out and "UPC" in header_cols:
            out["UPC"] = ""
        if "Price" in out:
            out["Price"] = sanitize_number(cell(r, df.columns.get_loc("Price"))) if "Price" in df.columns else ""
        if "Quantity" in out:
            out["Quantity"] = sanitize_number(cell(r, df.columns.get_loc("Quantity"))) if "Quantity" in df.columns else ""
        if "Item photo URLs" in out:
            main_img = str(cell(r, df.columns.get_loc("Item photo URL"))) if "Item photo URL" in df.columns else ""
            out["Item photo URLs"] = normalize_image_urls(main_img)
        if "Condition" in out:
            out["Condition"] = str(cell(r, df.columns.get_loc("Condition ID"))) if "Condition ID" in df.columns else ""
        if "Description" in out:
            out["Description"] = shrink_desc(cell(r, df.columns.get_loc("Description"))) if "Description" in df.columns else ""
        if "Format" in out:
            out["Format"] = "FixedPrice"
        rows_out.append([out[h] for h in header_cols])

    output_csv = os.path.join(config.csv_output_dir, "eBay_drafts_export.csv")
    with open(output_csv, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=",", quotechar='"', quoting=csv.QUOTE_MINIMAL, lineterminator="\n")
        for i in range(header_idx):
            w.writerow([lines[i]])
        w.writerow(header_cols)
        for r in rows_out:
            w.writerow(r)
    print("Completed:", output_csv, "rows:", len(rows_out))
    return output_csv

if __name__ == "__main__":
    main()
