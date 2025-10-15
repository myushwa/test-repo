#!/usr/bin/env python3
"""
Pandas Integration - CSV to Excel Sheet3 B/H column updates
"""
import pandas as pd
import os
from openpyxl import load_workbook

import sys
try:
    from config import PipelineConfig
except ModuleNotFoundError:
    script_dir = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else os.getcwd()
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    from config import PipelineConfig

HTML_FIXED = '''<p><b>IMPORTANT PRICING NOTICE</b></p><ul><li><b>All prices include estimated import duties and taxes (25%)</b></li><li>No hidden fees - customs clearance included</li><li>Free worldwide shipping via DHL Express</li><li>You pay once at checkout - no surprise charges upon delivery</li></ul><p><b>Shipping Information</b></p><ul><li>Free worldwide shipping via DHL Express</li><li>Average delivery time: 3-10 business days</li><li>Full tracking provided within 24 hours</li><li>Professional packaging for safe delivery</li></ul><p><b>Product Details</b></p><ul><li>100% authentic Japanese products</li><li>Carefully inspected before shipping</li><li>Watch movement parts for repair/restoration</li><li>Professional quality components</li></ul><p><b>Customer Satisfaction</b></p><p>We are committed to providing exceptional service.<br>Please contact us with any questions before purchasing.<br>We respond within 12 hours and guarantee prompt resolution of any issues.</p><p><b>Return Policy</b></p><p>30-day return window for all items (buyer pays return shipping).<br>Items must be in original condition.</p><p style="text-align:center;"><b>Thank you for choosing authentic Japanese products from our store.</b></p>'''

def integrate_csv_to_excel(csv_path: str, config: PipelineConfig):
    """
    Read CSV and update Excel Sheet3 columns:
    - B列: AuctionID from CSV
    - C列: 47153 (fixed)
    - G列: 1 (fixed)
    - H列: Image1 from CSV
    - I列: NEW (fixed)
    - J列: HTML (fixed)
    - K列: Fixed Price (fixed)
    """
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"CSV not found: {csv_path}")
    
    csv_df = pd.read_csv(csv_path, header=0, encoding='utf-8-sig')
    
    wb = load_workbook(config.excel_path)
    if config.sheet3_name not in wb.sheetnames:
        wb.create_sheet(config.sheet3_name)
    ws = wb[config.sheet3_name]
    
    for row in range(2, ws.max_row + 1):
        ws.cell(row=row, column=2, value=None)
        ws.cell(row=row, column=8, value=None)
    
    for i, data in csv_df.iterrows():
        excel_row = i + 2
        auction_id = data.get('AuctionID', '')
        image1 = data.get('Image1', '')
        
        if isinstance(image1, (list, tuple)):
            image1_value = image1[0] if len(image1) > 0 else ''
        else:
            image1_value = str(image1) if image1 else ''
        
        ws.cell(row=excel_row, column=2, value=auction_id)
        ws.cell(row=excel_row, column=3, value=47153)
        ws.cell(row=excel_row, column=7, value=1)
        ws.cell(row=excel_row, column=8, value=image1_value)
        ws.cell(row=excel_row, column=9, value="NEW")
        ws.cell(row=excel_row, column=10, value=HTML_FIXED)
        ws.cell(row=excel_row, column=11, value="Fixed Price")
    
    wb.save(config.excel_path)
    print(f"[OK] Sheet3にCSVデータを反映: {csv_path} → {config.excel_path}")

if __name__ == "__main__":
    import sys
    
    config = PipelineConfig.from_env()
    
    if len(sys.argv) < 2:
        print("Usage: python pandas_integrator.py <csv_path>")
        print(f"Example: python pandas_integrator.py yahoo_images.csv")
        sys.exit(1)
    
    csv_path = sys.argv[1]
    integrate_csv_to_excel(csv_path, config)
