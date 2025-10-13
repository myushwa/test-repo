#!/usr/bin/env python3
"""
Configuration Management for eBay Pipeline
Handles paths, API keys, and environment variables
"""
import os
from pathlib import Path
from dataclasses import dataclass
from dotenv import load_dotenv

@dataclass
class PipelineConfig:
    """Configuration for the complete eBay pipeline"""
    excel_path: str
    apiup_path: str
    image_dir: str
    public_base_url: str
    deepl_api_key: str = None
    ebay_client_id: str = None
    ebay_client_secret: str = None
    ebay_runame: str = None
    ebay_tokens_path: str = "ebay_tokens.json"
    csv_output_dir: str = None
    ebay_template_csv: str = None
    sheet1_name: str = "Sheet1"
    sheet3_name: str = "Sheet3"
    sheet4_name: str = "Sheet4"
    
    @classmethod
    def from_env(cls, env_path: str = None):
        """Load configuration from environment variables"""
        if env_path and os.path.exists(env_path):
            load_dotenv(env_path)
        
        excel_path = os.getenv("EXCEL_PATH")
        if not excel_path:
            excel_path = r"C:\Users\yuki-haru\Documents\メイン管理データ.xlsx"
        
        image_dir = os.getenv("IMAGE_DIR", r"C:\Users\yuki-haru\Documents\eBayImages")
        public_base_url = os.getenv("PUBLIC_BASE_URL", "https://djc-kiku.biz/eBayImages")
        
        excel_dir = os.path.dirname(excel_path)
        apiup_path = os.path.join(excel_dir, "APIup.xlsx")
        
        csv_output_dir = os.getenv("CSV_OUTPUT_DIR", excel_dir)
        ebay_template_csv = os.path.join(csv_output_dir, "eBay-draft-listing-template.csv")
        
        deepl_api_key = os.getenv("DEEPL_API_KEY")
        ebay_client_id = os.getenv("EBAY_CLIENT_ID", "")
        ebay_client_secret = os.getenv("EBAY_CLIENT_SECRET", "")
        ebay_runame = os.getenv("EBAY_RUNAME", "")
        
        ebay_tokens_path = os.getenv("EBAY_TOKENS_PATH", "ebay_tokens.json")
        
        return cls(
            excel_path=excel_path,
            apiup_path=apiup_path,
            image_dir=image_dir,
            public_base_url=public_base_url,
            deepl_api_key=deepl_api_key,
            ebay_client_id=ebay_client_id,
            ebay_client_secret=ebay_client_secret,
            ebay_runame=ebay_runame,
            ebay_tokens_path=ebay_tokens_path,
            csv_output_dir=csv_output_dir,
            ebay_template_csv=ebay_template_csv
        )
    
    def validate(self):
        """Validate required configuration"""
        issues = []
        
        if not os.path.exists(self.excel_path):
            issues.append(f"Excel file not found: {self.excel_path}")
        
        if self.deepl_api_key is None:
            issues.append("DeepL API key not configured (DEEPL_API_KEY)")
        
        if not os.path.exists(self.ebay_tokens_path):
            issues.append(f"eBay tokens file not found: {self.ebay_tokens_path}")
        
        return issues

if __name__ == "__main__":
    config = PipelineConfig.from_env()
    print("Configuration loaded:")
    print(f"  Excel: {config.excel_path}")
    print(f"  APIup: {config.apiup_path}")
    print(f"  Image dir: {config.image_dir}")
    print(f"  Public URL: {config.public_base_url}")
    print(f"  DeepL API key: {'***' if config.deepl_api_key else 'NOT SET'}")
    print(f"  eBay tokens: {config.ebay_tokens_path}")
    
    issues = config.validate()
    if issues:
        print("\nConfiguration issues:")
        for issue in issues:
            print(f"  - {issue}")
