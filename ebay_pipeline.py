#!/usr/bin/env python3
import sys
import argparse
import datetime
from pathlib import Path
from openpyxl import load_workbook
from dotenv import load_dotenv

import image_upload
import ebay_api

try:
    from excel_processor_with_deepl import extract_brand
except ImportError:
    def extract_brand(title: str) -> str:
        """Fallback brand extraction if excel_processor_with_deepl is not available"""
        if not title:
            return "Unbranded"
        return title.split()[0] if title else "Unbranded"

def generate_unique_suffix():
    return f" [TEST-{datetime.datetime.now().strftime('%Y%m%d-%H%M%S')}]"

def load_excel_row(excel_path, row_num):
    wb = load_workbook(excel_path)
    ws = wb.active
    headers = [str(c.value or "").strip() for c in ws[1]]
    
    row_data = {}
    row_values = list(ws[row_num])
    for i, header in enumerate(headers):
        if i < len(row_values):
            row_data[header] = row_values[i].value
    
    return row_data, headers

def extract_image_urls(row_data, headers, verbose=False):
    img_cols = ["Image1", "Image2", "Image3", "Image4", "Image5"]
    row_cells = []
    for col in img_cols:
        if col in headers:
            cell_val = str(row_data.get(col) or "")
            row_cells.append(cell_val)
            if verbose and cell_val:
                print(f"  DEBUG: {col} = {cell_val}")
        else:
            row_cells.append("")
    
    if verbose:
        print(f"  DEBUG: Calling collect_row_urls with {len(row_cells)} cells")
    
    urls = image_upload.collect_row_urls(row_cells, max_count=5)
    
    if verbose:
        print(f"  DEBUG: collect_row_urls returned {len(urls)} URLs")
    
    return urls

def main():
    parser = argparse.ArgumentParser(description="eBay 5-Image Upload Pipeline")
    parser.add_argument("--row", type=int, required=True, help="Excel row number to process (1-indexed)")
    parser.add_argument("--env", default=".env", help="Path to .env file")
    parser.add_argument("--tokens", default="ebay_tokens.json", help="Path to eBay tokens JSON")
    parser.add_argument("--dry-run", action="store_true", help="Dry run mode (no API calls)")
    parser.add_argument("--add-suffix", action="store_true", help="Add unique suffix to Title to avoid duplicates")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose debug output")
    parser.add_argument("--skip-validation", action="store_true", help="Skip URL validation (for network issues)")
    args = parser.parse_args()

    print("=" * 80)
    print("eBay 5-Image Upload Pipeline")
    print("=" * 80)
    print(f"Mode: {'DRY RUN' if args.dry_run else 'PRODUCTION'}")
    print(f"Row: {args.row}")
    print(f"Env file: {args.env}")
    print(f"Tokens: {args.tokens}")
    print("=" * 80)
    print()

    cfg = image_upload.Config.from_env(args.env)
    print(f"✓ Configuration loaded")
    print(f"  Excel: {cfg.excel_path}")
    print(f"  Public Base URL: {cfg.public_base_url}")
    print()

    print(f"Loading Excel row {args.row}...")
    row_data, headers = load_excel_row(cfg.excel_path, args.row)
    print(f"✓ Row data loaded")
    print(f"  AuctionID: {row_data.get('AuctionID', 'N/A')}")
    print(f"  Title: {row_data.get('Title', 'N/A')}")
    print(f"  SKU: {row_data.get('SKU', 'N/A')}")
    print()

    print("Extracting and validating image URLs...")
    if args.verbose:
        print("  DEBUG: Starting URL extraction...")
    
    if args.skip_validation:
        print("  ⚠ WARNING: Skipping URL validation (--skip-validation flag)")
        img_cols = ["Image1", "Image2", "Image3", "Image4", "Image5"]
        urls = []
        for col in img_cols:
            if col in headers:
                cell_val = str(row_data.get(col) or "")
                normalized = image_upload.normalize_url(cell_val)
                if normalized:
                    urls.append(normalized)
    else:
        urls = extract_image_urls(row_data, headers, verbose=args.verbose)
    print(f"✓ {len(urls)} / 5 images validated successfully")
    for i, url in enumerate(urls, 1):
        print(f"  [{i}] {url}")
    print()

    if len(urls) < 5:
        print(f"⚠ Warning: Only {len(urls)} out of 5 images validated successfully")
        print("  Proceeding with available images...")
        print()

    title = str(row_data.get("Title", "NoTitle"))
    description = str(row_data.get("Description", "Please see photos for condition."))
    brand = str(row_data.get("Brand", ""))
    
    if not brand:
        brand = extract_brand(title)
    
    if args.add_suffix:
        suffix = generate_unique_suffix()
        max_title_length = 80 - len(suffix)
        if len(title) > max_title_length:
            title = title[:max_title_length]
            print(f"⚠ Title truncated from {len(title) + len(suffix)} to 80 characters")
        title += suffix
        print(f"✓ Added unique suffix to Title: {suffix}")
        print()
    elif len(title) > 80:
        print(f"⚠ Warning: Title is {len(title)} characters (max 80). It will be truncated.")
        title = title[:80]
        print()
    
    item = {
        "SKU": str(row_data.get("SKU", "SKU_MISSING")),
        "Title": title,
        "Description": description,
        "Brand": brand,
        "StartPrice": float(row_data.get("StartPrice", 100.0)),
        "ConditionID": int(row_data.get("ConditionID", 3000)),
        "ListingDuration": str(row_data.get("ListingDuration", "GTC")),
        "CategoryID": int(row_data.get("CategoryID", 57720)),
        "Quantity": int(row_data.get("Quantity", 1)),
        "DispatchTimeMax": int(row_data.get("DispatchTimeMax", 5))
    }
    
    pay_id = str(row_data.get("PaymentProfileID", "")).strip()
    ship_id = str(row_data.get("ShippingProfileID", "")).strip()
    ret_id = str(row_data.get("ReturnProfileID", "")).strip()
    
    if pay_id:
        item["PaymentProfileID"] = pay_id
    if ship_id:
        item["ShippingProfileID"] = ship_id
    if ret_id:
        item["ReturnProfileID"] = ret_id

    print("Generating AddFixedPriceItem XML...")
    xml_body = ebay_api.build_addfixedprice_xml(item, urls)
    print("✓ XML generated")
    print()

    print("=" * 80)
    print("PictureDetails section:")
    print("=" * 80)
    picture_details = ebay_api.build_picture_details(urls)
    print(picture_details)
    print("=" * 80)
    print()

    if args.dry_run:
        print("DRY RUN MODE: Skipping API calls")
        print()
        print("Generated XML preview (first 1000 chars):")
        print("-" * 80)
        print(xml_body[:1000])
        if len(xml_body) > 1000:
            print(f"... ({len(xml_body) - 1000} more characters)")
        print("-" * 80)
        print()
        print("✓ Dry run completed successfully")
        return 0

    print("Loading eBay access token...")
    try:
        token = ebay_api.load_access_token(args.tokens)
        print("✓ Token loaded")
    except Exception as e:
        print(f"✗ Failed to load token: {e}")
        return 1
    print()

    print("Calling AddFixedPriceItem API...")
    try:
        status, response_text, parsed = ebay_api.call_trading_api("AddFixedPriceItem", xml_body, token, site_id=0)
        print(f"✓ API call completed (HTTP {status})")
        print(f"  Ack: {parsed.get('Ack')}")
        print(f"  ItemID: {parsed.get('ItemID')}")
        
        if parsed.get("Errors"):
            print("  Errors/Warnings:")
            for err in parsed["Errors"]:
                print(f"    [{err.get('severity')}] {err.get('code')}: {err.get('short')}")
                if err.get('long'):
                    print(f"      {err.get('long')}")
        print()
        
        if parsed.get("Ack") not in ["Success", "Warning"]:
            print("✗ AddFixedPriceItem failed")
            return 1
        
        item_id = parsed.get("ItemID")
        if not item_id:
            print("✗ No ItemID returned")
            return 1
            
    except Exception as e:
        print(f"✗ API call failed: {e}")
        return 1

    print(f"Calling GetItem API for ItemID {item_id}...")
    try:
        getitem_xml = ebay_api.build_getitem_xml(item_id)
        status, response_text, parsed = ebay_api.call_trading_api("GetItem", getitem_xml, token, site_id=0)
        print(f"✓ GetItem API call completed (HTTP {status})")
        
        picture_urls = ebay_api.parse_getitem_response(response_text)
        print(f"✓ {len(picture_urls)} PictureURLs returned:")
        for i, url in enumerate(picture_urls, 1):
            print(f"  [{i}] {url}")
        print()
        
        if len(picture_urls) != len(urls):
            print(f"⚠ Warning: Expected {len(urls)} PictureURLs but got {len(picture_urls)}")
        else:
            print(f"✓ All {len(urls)} images verified successfully!")
            
    except Exception as e:
        print(f"✗ GetItem call failed: {e}")
        return 1
    
    print()
    print("=" * 80)
    print("Pipeline completed successfully!")
    print("=" * 80)
    return 0

if __name__ == "__main__":
    sys.exit(main())
