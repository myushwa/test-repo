#!/usr/bin/env python3
from openpyxl import Workbook

def create_sample_excel(output_path="sample_data.xlsx"):
    wb = Workbook()
    ws = wb.active
    ws.title = "Listings"
    
    headers = [
        "AuctionID", "Title", "SKU", "StartPrice", "ConditionID", 
        "CategoryID", "Quantity", "ListingDuration",
        "Image1", "Image2", "Image3", "Image4", "Image5"
    ]
    ws.append(headers)
    
    row1 = [
        "v1198942533",
        "SEIKO Quartz Watch Movement - Vintage Japan",
        "SEIKO-v1198942533",
        199.99,
        3000,
        57720,
        1,
        "GTC",
        "https://djc-kiku.biz/eBayImages/v1198942533/v1198942533_01.jpg",
        "https://djc-kiku.biz/eBayImages/v1198942533/v1198942533_02.jpg",
        "https://djc-kiku.biz/eBayImages/v1198942533/v1198942533_03.jpg",
        "https://djc-kiku.biz/eBayImages/v1198942533/v1198942533_04.jpg",
        "https://djc-kiku.biz/eBayImages/v1198942533/v1198942533_05.jpg",
    ]
    ws.append(row1)
    
    row2 = [
        "j1198914584",
        "Citizen Automatic Watch - Rare Vintage Model",
        "CITIZEN-j1198914584",
        299.99,
        3000,
        57720,
        1,
        "GTC",
        "https://djc-kiku.biz/eBayImages/j1198914584/j1198914584_01.jpg",
        "https://djc-kiku.biz/eBayImages/j1198914584/j1198914584_02.jpg",
        "https://djc-kiku.biz/eBayImages/j1198914584/j1198914584_03.jpg",
        "https://djc-kiku.biz/eBayImages/j1198914584/j1198914584_04.jpg",
        "https://djc-kiku.biz/eBayImages/j1198914584/j1198914584_05.jpg",
    ]
    ws.append(row2)
    
    for col in ws.columns:
        max_length = 0
        column = col[0].column_letter
        for cell in col:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column].width = adjusted_width
    
    wb.save(output_path)
    print(f"Sample Excel file created: {output_path}")
    print(f"Contains 2 data rows:")
    print(f"  - Row 2: AuctionID v1198942533 (SEIKO)")
    print(f"  - Row 3: AuctionID j1198914584 (Citizen)")

if __name__ == "__main__":
    create_sample_excel()
