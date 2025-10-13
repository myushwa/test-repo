# eBay Listing Pipeline - Complete Integration Guide

## Overview

This integrated pipeline combines 11 scripts for a complete e-commerce listing workflow:

1. **Yahoo Auctions Image Scraping** (yahoo_scraper.py)
2. **CSV to Excel Integration** (pandas_integrator.py)
3. **Excel Processing with Translation** (excel_processor_with_deepl.py)
4. **eBay API Listing** (ebay_pipeline.py, ebay_api.py, image_upload.py)
5. **CSV Draft Export** (csv_exporter.py)
6. **OAuth Token Management** (ebay_oauth.py)
7. **Configuration Management** (config.py)

## Data Flow

```
Yahoo Auctions URL
    ↓ (yahoo_scraper.py)
CSV with Image URLs
    ↓ (pandas_integrator.py)
Excel Sheet3 (B, C, G, H, I, J, K columns)
    ↓ (excel_processor_with_deepl.py)
Excel Sheet3 (D=Title EN, F=Price USD) + Sheet4 (API format)
    ↓
    ├─→ eBay Trading API (ebay_pipeline.py)
    └─→ CSV Draft Listing (csv_exporter.py)
```

## Excel Sheet Structure

### Sheet1 (Raw Data)
- Column B: Title (Japanese)
- Column C: Price (JPY)
- Column N: Yahoo Auctions URL
- Column AD: Image URLs (pipe-separated)

### Sheet3 (Processed Data)
- Column B: Auction ID
- Column C: Category ID (47153)
- Column D: Title (English, translated)
- Column F: Price (USD, calculated)
- Column G: Quantity (1)
- Column H: Main Image URL
- Column I: Condition (NEW)
- Column J: Description HTML
- Column K: Format (Fixed Price)

### Sheet4 (API Format)
17 columns (A-Q) formatted for eBay AddFixedPriceItem API:
- A: Auction ID
- B: SKU
- C: Title (EN)
- D: Brand
- E: Price (USD)
- F: Quantity
- G-K: Additional fields
- L: Condition ID
- M: Description HTML
- N: Format
- O-Q: Custom fields

## Script Details

### 1. config.py
Centralized configuration management using environment variables.

**Key Features:**
- Loads from .env file
- Cross-platform path support
- Default values for Windows environment
- Validation method

**Environment Variables:**
- `EXCEL_PATH`: Path to main Excel file (required)
- `IMAGE_DIR`: Image storage directory
- `PUBLIC_BASE_URL`: Base URL for public images
- `DEEPL_API_KEY`: DeepL translation API key (optional)
- `EBAY_CLIENT_ID`, `EBAY_CLIENT_SECRET`, `EBAY_RUNAME`: eBay OAuth credentials
- `EBAY_TOKENS_PATH`: Path to eBay tokens JSON file

### 2. yahoo_scraper.py
Scrapes image URLs from Yahoo Auctions using Selenium.

**Process:**
1. Read Yahoo Auctions URLs from Excel Sheet1 Column N
2. Launch headless Chrome browser
3. Extract image URLs from auction pages
4. Generate public image URLs
5. Save to Excel Sheet1 Column AD (pipe-separated)
6. Export to CSV (yahoo_images.csv)

**Configuration:**
- Reads from PipelineConfig
- Headless Chrome with ChromeDriver
- Max 5 images per auction

### 3. pandas_integrator.py
Integrates CSV data back into Excel Sheet3.

**Process:**
1. Read CSV file (AuctionID, Image1-5)
2. Update Excel Sheet3:
   - B: AuctionID
   - C: 47153 (CategoryID)
   - G: 1 (Quantity)
   - H: Image1 URL
   - I: "NEW"
   - J: HTML description
   - K: "Fixed Price"

**Usage:**
```bash
python pandas_integrator.py yahoo_images.csv
```

### 4. excel_processor_with_deepl.py
Processes Excel with pricing calculation and DeepL translation.

**Features:**
- **Price Calculation:**
  - JPY → USD conversion (rate: 140)
  - Includes eBay fees (13.25%)
  - Payment processing fees (2.9%)
  - Shipping costs ($25)
  - Customs (25%)
  - Profit margin (15%)
  - Minimum price: $99.99

- **DeepL Translation:**
  - Translates Japanese titles to English
  - Dictionary-based translation for common brands
  - Graceful fallback if API key missing
  - Adds "- Authentic From Japan" suffix
  - 80-character title limit

- **URL Conversion:**
  - Old format: `/eBayImages/vID/vID_n.ext`
  - New format: `/eBayImages/work/cID/raw_n.ext`
  - HTTP → HTTPS normalization

**Process:**
1. Sheet1 (B=Title JP, C=Price JPY) → Sheet3 (D=Title EN, F=Price USD)
2. Sheet3 → Sheet4 (API format, columns A-Q)
3. Sheet4 → APIup.xlsx (for API processing)

**Configuration:**
- Uses PipelineConfig for paths
- Optional DeepL translation with API key
- PricingConfig for calculation parameters

### 5. ebay_pipeline.py
Main eBay API listing script.

**Features:**
- Read from Excel/APIup.xlsx
- Validate 5 image URLs (HTTPS, 5KB-10MB, correct format)
- Generate AddFixedPriceItem XML
- Call eBay Trading API
- Verify with GetItem
- Handle duplicate listings

**Usage:**
```bash
python ebay_pipeline.py --row 2 --add-suffix
python ebay_pipeline.py --dry-run --verbose
```

### 6. csv_exporter.py
Exports eBay draft listings to CSV format.

**Features:**
- Read from Excel Sheet3
- Optional CSV input integration
- Generate eBay-compatible CSV with template
- Normalize image URLs
- Sanitize numerical values
- Shrink HTML descriptions

**Output:**
eBay_drafts_export.csv with columns:
- Action, Custom label, Category ID, Title, UPC, Price, Quantity, Item photo URLs, Condition, Description, Format

### 7. ebay_oauth.py
Semi-automatic OAuth token management.

**Features:**
- Local server for auth code capture
- Browser-based user login
- Automatic token refresh
- Token persistence in JSON file

**Usage:**
```bash
python ebay_oauth.py
```

Follow browser prompts to authorize.

### 8. integrated_pipeline.py
Orchestrates the complete workflow.

**Modes:**
- `api`: Excel → eBay API listing
- `csv`: Excel → CSV draft export
- `both`: Excel → API + CSV (default)

**Workflow Options:**
- `--with-yahoo`: Run Yahoo scraping first
- `--with-translation`: Use DeepL translation
- `--csv-input`: Integrate CSV into Excel before processing
- `--row N`: Process specific row for API mode
- `--add-suffix`: Add unique suffix to avoid duplicates
- `--dry-run`: Preview without actual API calls
- `--verbose`: Detailed logging

**Usage Examples:**

```bash
# Full workflow: Yahoo → Excel → API + CSV
python integrated_pipeline.py --with-yahoo --with-translation

# API mode with specific row
python integrated_pipeline.py --mode api --row 2 --add-suffix

# CSV mode only
python integrated_pipeline.py --mode csv

# With custom .env file
python integrated_pipeline.py --env /path/to/.env --with-translation

# Dry run with verbose output
python integrated_pipeline.py --dry-run --verbose
```

## Setup Instructions

### Prerequisites

**Python Packages:**
```bash
pip install -r requirements.txt
```

**Chrome/ChromeDriver:**
- For Yahoo scraping (selenium + webdriver-manager handles installation)

### Configuration

1. **Copy sample environment file:**
   ```bash
   # Windows
   cp sample_windows.env .env
   
   # Linux
   cp sample_linux.env .env
   ```

2. **Edit .env file:**
   ```bash
   EXCEL_PATH=C:/Users/yuki-haru/Documents/メイン管理データ.xlsx
   IMAGE_DIR=C:/Users/yuki-haru/Documents/eBayImages
   PUBLIC_BASE_URL=https://djc-kiku.biz/eBayImages
   DEEPL_API_KEY=your-deepl-api-key-here
   ```

3. **Setup eBay OAuth:**
   ```bash
   python ebay_oauth.py
   ```
   Follow browser prompts to authorize. Tokens saved to `ebay_tokens.json`.

4. **Verify configuration:**
   ```bash
   python config.py
   ```

### Excel File Setup

Your Excel file should have these sheets:
- **Sheet1**: Raw data with Yahoo URLs and Japanese titles
- **Sheet3**: Processed data (auto-created if missing)
- **Sheet4**: API format (auto-created if missing)

Column mapping:
- Sheet1: B=Title(JP), C=Price(JPY), N=Yahoo URL, AD=Images
- Sheet3: B=AuctionID, C=CategoryID, D=Title(EN), F=Price(USD), G=Qty, H=Image, I=Condition, J=Description, K=Format

## Testing

### Unit Tests
```bash
pytest
```

### Test Individual Components

**1. Configuration:**
```bash
python config.py
```

**2. Yahoo Scraping (dry run):**
```bash
python yahoo_scraper.py
```

**3. Excel Processing (no translation):**
```bash
python excel_processor_with_deepl.py
```

**4. Excel Processing (with translation):**
```bash
DEEPL_API_KEY=your-key python excel_processor_with_deepl.py
```

**5. CSV Integration:**
```bash
python pandas_integrator.py yahoo_images.csv
```

**6. eBay API (dry run):**
```bash
python ebay_pipeline.py --dry-run --verbose
```

**7. CSV Export:**
```bash
python csv_exporter.py
```

**8. Full Pipeline (dry run):**
```bash
python integrated_pipeline.py --dry-run --verbose
```

## Troubleshooting

### Common Issues

**1. DeepL Translation Not Working**
- Check if DEEPL_API_KEY is set in .env
- Verify API key is valid
- Pipeline will work without translation (uses Japanese titles)

**2. Yahoo Scraping Fails**
- Check internet connection
- Verify Yahoo Auctions URLs are correct
- Chrome/ChromeDriver might need update

**3. Excel File Not Found**
- Verify EXCEL_PATH in .env
- Use forward slashes even on Windows: `C:/Users/...`
- Check file permissions

**4. eBay API Authentication Error**
- Run `python ebay_oauth.py` to refresh tokens
- Check ebay_tokens.json exists
- Verify credentials in .env or config.py

**5. Image URL Validation Fails**
- Ensure images are publicly accessible
- Check HTTPS (not HTTP)
- Verify image size (5KB-10MB)
- Check file extensions (.jpg, .jpeg, .png, .gif, .webp)

**6. Pandas/Selenium Not Installed**
```bash
pip install pandas selenium webdriver-manager deepl
```

### Debugging

**Enable verbose output:**
```bash
python integrated_pipeline.py --verbose
```

**Check individual steps:**
```bash
# Step 1: Yahoo scraping
python yahoo_scraper.py

# Step 2: CSV integration
python pandas_integrator.py yahoo_images.csv

# Step 3: Excel processing
python excel_processor_with_deepl.py

# Step 4: API listing
python ebay_pipeline.py --dry-run --verbose

# Step 5: CSV export
python csv_exporter.py
```

**Validate configuration:**
```bash
python config.py
```

## Production Workflow

### Complete Workflow (Yahoo → API + CSV)

```bash
# 1. Scrape Yahoo Auctions images
python yahoo_scraper.py

# 2. Integrate CSV into Excel
python pandas_integrator.py ~/Documents/eBayImages/yahoo_images.csv

# 3. Process Excel with translation
python excel_processor_with_deepl.py

# 4. List on eBay (specific row)
python ebay_pipeline.py --row 2 --add-suffix

# 5. Export CSV draft
python csv_exporter.py
```

### Or use integrated pipeline:

```bash
python integrated_pipeline.py --with-yahoo --with-translation --mode both
```

### API-Only Workflow

```bash
python integrated_pipeline.py --mode api --row 2 --add-suffix
```

### CSV-Only Workflow

```bash
python integrated_pipeline.py --mode csv
```

## File Outputs

- **yahoo_images.csv**: Scraped image URLs from Yahoo Auctions
- **APIup.xlsx**: API-ready Excel file (Sheet4 copy)
- **eBay_drafts_export.csv**: Bulk upload CSV for eBay
- **ebay_tokens.json**: OAuth tokens (keep private)
- **dry_run_log.txt**: Dry run output logs

## Security Notes

- Keep ebay_tokens.json private
- Never commit .env file to git
- DeepL API key should be kept secret
- Use .gitignore for sensitive files

## Support

For issues or questions:
1. Check INTEGRATION.md (this file)
2. Review README.md
3. Run with --verbose flag
4. Check configuration with `python config.py`
