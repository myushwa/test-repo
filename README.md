# eBay 5-Image Upload Pipeline

eBay出品で ExternalPictureURL を5枚確実に反映させるデータパイプラインの実装

## 概要

このプロジェクトは、Excel管理データから画像URLを抽出し、eBay Trading APIを使用して5枚の画像付きで商品を出品し、GetItemで検証するパイプラインを提供します。

## 機能

- ✅ Excelから画像URL（Image1-5）を抽出
- ✅ URL正規化（http→https、マークダウンリンク→生URL）
- ✅ 画像URL検証（HTTP 200、Content-Type image/*、5KB-10MB）
- ✅ AddFixedPriceItem APIでPictureDetailsに5本のURLを含むXML生成
- ✅ GetItem APIで5枚のPictureURLを検証
- ✅ Duplicate Listing回避のためTitle末尾に一意サフィックス付加
- ✅ ドライランモード（API呼び出しなしでXML生成とバリデーションのみ）

## 必要環境

- Python 3.8以上
- Windows環境（Windows 10/11推奨）
- eBay Developer Account with API credentials

## セットアップ

### 1. リポジトリのクローン

```bash
git clone https://github.com/myushwa/test-repo.git
cd test-repo
git checkout feature/ebay-image-5
```

### 2. 依存パッケージのインストール

```bash
pip install -r requirements.txt
```

### 3. 環境設定

`.env` ファイルを作成（`sample.env`を参考）:

```env
PUBLIC_BASE_URL=https://djc-kiku.biz/eBayImages
IMAGE_DIR=C:/Users/yuki-haru/Documents/eBayImages/work
EXCEL_PATH=C:/Users/yuki-haru/Documents/メイン管理データ.xlsx
```

#### Windows環境での注意事項

Windows環境で複数の`.env`ファイルが存在する場合、`python-dotenv`が正しく環境変数を読み込めないことがあります。この場合、PowerShellで環境変数を直接設定してから実行してください：

```powershell
# test-repoディレクトリに移動
cd C:\Users\yuki-haru\Documents\test-repo

# 環境変数を設定
$env:EXCEL_PATH="C:/Users/yuki-haru/Documents/メイン管理データ.xlsx"
$env:PUBLIC_BASE_URL="https://djc-kiku.biz/eBayImages"
$env:IMAGE_DIR="C:/Users/yuki-haru/eBayImages"

# パイプラインを実行
python ebay_pipeline.py --row 2 --dry-run
```

**重要**: 
- パスは**フォワードスラッシュ (`/`)** を使用してください
- 環境変数はPowerShellセッションごとに設定が必要です
- 他の`.env`ファイルは削除しないでください（他のスクリプトで使用されている可能性があります）

### 4. eBayトークンの設定

`ebay_tokens.json` ファイルを作成（`ebay_tokens_template.json`を参考）:

```json
{
  "access_token": "YOUR_ACTUAL_ACCESS_TOKEN",
  "refresh_token": "YOUR_REFRESH_TOKEN",
  "expires_in": 7200,
  "token_type": "User Access Token"
}
```

**注意**: `ebay_tokens.json` はGitにコミットしないでください（.gitignoreに追加済み）

### 5. サンプルデータの生成（テスト用）

```bash
python create_sample_excel.py
```

これにより `sample_data.xlsx` が生成されます。

## 使用方法

### ドライラン（API呼び出しなし）

**Linux環境:**
```bash
python ebay_pipeline.py --row 2 --dry-run --env sample.env
```

**Windows環境（PowerShell）:**
```powershell
# 環境変数を設定（セッションごとに1回）
$env:EXCEL_PATH="C:/Users/yuki-haru/Documents/メイン管理データ.xlsx"
$env:PUBLIC_BASE_URL="https://djc-kiku.biz/eBayImages"
$env:IMAGE_DIR="C:/Users/yuki-haru/eBayImages"

# パイプラインを実行
python ebay_pipeline.py --row 2 --dry-run
```

**オプション:**
- `--row 2`: Excel の2行目を処理（ヘッダーは1行目）
- `--dry-run`: ドライランモード（XML生成と検証のみ）
- `--env sample.env`: 環境設定ファイルを指定（Linux推奨）
- `--verbose` または `-v`: 詳細なデバッグ出力
- `--skip-validation`: URL検証をスキップ（ネットワーク問題時）

### 本番実行（実際にeBayに出品）

**Linux環境:**
```bash
python ebay_pipeline.py --row 2 --tokens ebay_tokens.json --add-suffix
```

**Windows環境（PowerShell）:**
```powershell
# 環境変数を設定（セッションごとに1回）
$env:EXCEL_PATH="C:/Users/yuki-haru/Documents/メイン管理データ.xlsx"
$env:PUBLIC_BASE_URL="https://djc-kiku.biz/eBayImages"
$env:IMAGE_DIR="C:/Users/yuki-haru/eBayImages"

# パイプラインを実行
python ebay_pipeline.py --row 2 --tokens ebay_tokens.json --add-suffix
```

**オプション:**
- `--tokens ebay_tokens.json`: eBayトークンファイルを指定
- `--add-suffix`: Title末尾に一意サフィックスを付加（Duplicate回避）

### ユニットテストの実行

```bash
python -m pytest test_url_extraction.py -v
```

または:

```bash
python test_url_extraction.py
```

## ファイル構成

```
test-repo/
├── README.md                      # このファイル
├── USAGE.md                       # 詳細な使用方法とトラブルシューティング
├── requirements.txt               # Python依存パッケージ
├── image_upload.py                # Excel読み込みと画像URL検証
├── ebay_api.py                    # eBay Trading API呼び出し
├── ebay_pipeline.py               # 統合パイプラインスクリプト
├── test_url_extraction.py         # ユニットテスト
├── create_sample_excel.py         # サンプルExcel生成スクリプト
├── sample.env                     # 環境設定サンプル
├── ebay_tokens_template.json      # トークンファイルのテンプレート
└── sample_data.xlsx               # サンプルExcelデータ（生成後）
```

## Excelファイルの形式

Excelファイルは以下の列を含む必要があります:

| AuctionID | Title | SKU | StartPrice | ConditionID | CategoryID | Quantity | ListingDuration | Image1 | Image2 | Image3 | Image4 | Image5 |
|-----------|-------|-----|------------|-------------|------------|----------|-----------------|--------|--------|--------|--------|--------|

- **AuctionID**: 商品ID（例: v1198942533）
- **Title**: 商品タイトル
- **SKU**: SKU番号
- **StartPrice**: 開始価格（USD）
- **ConditionID**: 状態ID（例: 3000 = Used）
- **CategoryID**: カテゴリID（例: 57720 = Wristwatches）
- **Quantity**: 数量
- **ListingDuration**: 出品期間（例: GTC = Good 'Til Cancelled）
- **Image1-5**: 画像URL（https://djc-kiku.biz/eBayImages/...）

## トラブルシューティング

### Windows環境で`FileNotFoundError: [Errno 2] No such file or directory`が発生する

**原因**: 複数の`.env`ファイルが存在する場合、`python-dotenv`が正しく環境変数を読み込めません。

**解決方法**: PowerShellで環境変数を直接設定してから実行してください：

```powershell
$env:EXCEL_PATH="C:/Users/yuki-haru/Documents/メイン管理データ.xlsx"
$env:PUBLIC_BASE_URL="https://djc-kiku.biz/eBayImages"
$env:IMAGE_DIR="C:/Users/yuki-haru/eBayImages"
python ebay_pipeline.py --row 2 --dry-run
```

### 画像検証で`✓ 0 / 5 images validated`が表示される

**原因**: ネットワーク接続問題、ファイアウォール、VPN、またはURLが正しくない可能性があります。

**診断方法**:
```powershell
# 詳細なデバッグ出力を表示
python ebay_pipeline.py --row 2 --dry-run --verbose

# 画像URLを個別にテスト
python debug_urls.py
```

**一時的な回避策**:
```powershell
# URL検証をスキップ（ネットワーク問題時のみ）
python ebay_pipeline.py --row 2 --dry-run --skip-validation
```

### その他のトラブルシューティング

詳細は [USAGE.md](USAGE.md) を参照してください。

## ライセンス

このプロジェクトは内部使用のみを目的としています。

## 開発者

- Created by: Devin AI
- Requested by: @myushwa
- Link to Devin run: https://app.devin.ai/sessions/72340b1975894d4c809d5c4dc3379950
