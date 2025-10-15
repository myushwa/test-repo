#!/usr/bin/env python3
"""
Integrated eBay Pipeline - Combines all components
Outputs both API XML and CSV draft listings
"""
import sys
import os
import argparse
import datetime
from pathlib import Path

try:
    from config import PipelineConfig
except ModuleNotFoundError:
    script_dir = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else os.getcwd()
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    from config import PipelineConfig
from excel_processor_with_deepl import process_workbook, PricingConfig
from pandas_integrator import integrate_csv_to_excel
import csv_exporter
import image_upload
import ebay_api

def main():
    parser = argparse.ArgumentParser(description="Integrated eBay Pipeline")
    parser.add_argument("--mode", choices=["api", "csv", "both"], default="both",
                        help="Output mode: api (API XML), csv (CSV export), or both")
    parser.add_argument("--excel", help="Path to Excel file")
    parser.add_argument("--row", type=int, help="Specific row to process (for API mode)")
    parser.add_argument("--env", help="Path to .env file")
    parser.add_argument("--tokens", default="ebay_tokens.json", help="Path to eBay tokens JSON")
    parser.add_argument("--dry-run", action="store_true", help="Dry run mode (no actual API calls)")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    parser.add_argument("--with-yahoo", action="store_true", help="Run Yahoo scraping first")
    parser.add_argument("--with-translation", action="store_true", help="Use DeepL translation")
    parser.add_argument("--csv-input", help="CSV file to integrate into Excel")
    parser.add_argument("--add-suffix", action="store_true", help="Add unique suffix to title")
    args = parser.parse_args()

    config = PipelineConfig.from_env(args.env)
    if args.excel:
        config.excel_path = args.excel
    
    print("=" * 80)
    print("Integrated eBay Pipeline")
    print("=" * 80)
    print(f"Mode: {args.mode.upper()}")
    print(f"Excel: {config.excel_path}")
    print(f"Dry Run: {args.dry_run}")
    print(f"Yahoo Scraping: {args.with_yahoo}")
    print(f"Translation: {args.with_translation or (config.deepl_api_key is not None)}")
    print("=" * 80)
    print()

    try:
        if args.with_yahoo:
            print("Step 1: Yahoo Auctions Scraping")
            from yahoo_scraper import process_and_save
            process_and_save(config, max_images=5)
            print("✓ Yahoo scraping completed\n")
        
        if args.csv_input:
            print("Step 2: CSV Integration to Excel")
            integrate_csv_to_excel(args.csv_input, config)
            print("✓ CSV integration completed\n")
        
        print(f"Step {'3' if args.with_yahoo or args.csv_input else '1'}: Excel Processing")
        use_translation = args.with_translation or config.deepl_api_key is not None
        pricing_cfg = PricingConfig()
        process_workbook(
            config=config,
            pricing_cfg=pricing_cfg,
            use_translation=use_translation,
            skip_empty_title=True
        )
        print("✓ Excel processing completed\n")
    except Exception as e:
        print(f"✗ Processing failed: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1

    if args.mode in ["api", "both"]:
        step_num = 4 if args.with_yahoo or args.csv_input else 2
        print(f"Step {step_num}: API Mode - Generating XML and calling eBay API")
        if not args.row:
            print("⚠ Warning: --row not specified, skipping API mode")
        else:
            try:
                from ebay_pipeline import load_excel_row, extract_image_urls, generate_unique_suffix
                
                cfg = image_upload.Config.from_env(args.env)
                apiup_path = config.apiup_path
                row_data, headers = load_excel_row(apiup_path, args.row)
                
                print(f"Processing row {args.row}:")
                print(f"  AuctionID: {row_data.get('AuctionID', 'N/A')}")
                print(f"  Title: {row_data.get('Title', 'N/A')}")
                
                urls = extract_image_urls(row_data, headers, verbose=args.verbose)
                print(f"✓ {len(urls)} / 5 images validated")
                
                title = str(row_data.get("Title", "NoTitle"))
                if args.add_suffix:
                    title += generate_unique_suffix()
                
                item = {
                    "SKU": str(row_data.get("SKU", "SKU_MISSING")),
                    "Title": title,
                    "StartPrice": float(row_data.get("StartPrice", 100.0)),
                    "ConditionID": int(row_data.get("ConditionID", 3000)),
                    "ListingDuration": str(row_data.get("ListingDuration", "GTC")),
                    "CategoryID": int(row_data.get("CategoryID", 57720)),
                    "Quantity": int(row_data.get("Quantity", 1))
                }
                
                xml_body = ebay_api.build_addfixedprice_xml(item, urls)
                print("✓ XML generated")
                
                print("\nPictureDetails section:")
                print("-" * 80)
                print(ebay_api.build_picture_details(urls))
                print("-" * 80)
                
                if args.dry_run:
                    print("\nDRY RUN: Skipping actual API call")
                else:
                    token = ebay_api.load_access_token(args.tokens)
                    status, response_text, parsed = ebay_api.call_trading_api(
                        "AddFixedPriceItem", xml_body, token, site_id=0
                    )
                    print(f"\n✓ API call completed (HTTP {status})")
                    print(f"  Ack: {parsed.get('Ack')}")
                    print(f"  ItemID: {parsed.get('ItemID')}")
                    
                    if parsed.get("ItemID"):
                        getitem_xml = ebay_api.build_getitem_xml(parsed.get("ItemID"))
                        status, response_text, _ = ebay_api.call_trading_api(
                            "GetItem", getitem_xml, token, site_id=0
                        )
                        picture_urls = ebay_api.parse_getitem_response(response_text)
                        print(f"\n✓ {len(picture_urls)} PictureURLs verified:")
                        for i, url in enumerate(picture_urls, 1):
                            print(f"  [{i}] {url}")
                
                print("\n✓ API mode completed")
                print()
            except Exception as e:
                print(f"✗ API mode failed: {e}")
                if args.verbose:
                    import traceback
                    traceback.print_exc()
                return 1

    if args.mode in ["csv", "both"]:
        step_num = 5 if args.with_yahoo or args.csv_input else 3
        print(f"Step {step_num}: CSV Mode - Exporting to eBay draft listing format")
        try:
            csv_exporter.main(config)
            print("✓ CSV export completed\n")
        except Exception as e:
            print(f"✗ CSV export failed: {e}")
            if args.verbose:
                import traceback
                traceback.print_exc()
            return 1

    print("=" * 80)
    print("✓ Integrated pipeline completed successfully!")
    print("=" * 80)
    return 0

if __name__ == "__main__":
    sys.exit(main())
