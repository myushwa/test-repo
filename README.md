# eBay Integrated Listing Pipeline

Yahoo Auctions画像スクレイピング → Excel処理（翻訳・価格計算） → eBay API + CSV一括出品の完全統合パイプライン

## 概要

11個のスクリプトを統合し、e-コマース出品の完全なワークフローを実現：
1. Yahoo Auctionsから画像URLを抽出
2. ExcelでJPY→USD価格計算とDeepL翻訳
3. eBay Trading APIで5枚画像付き出品
4. CSV一括出品フォーマットのエクスポート

## 主要機能

**統合ワークフロー:**
- ✅ Yahoo Auctions画像スクレイピング（Selenium）
- ✅ Excel処理：価格計算（JPY→USD）、DeepL翻訳、URL変換
- ✅ eBay Trading API：5枚画像検証付き自動出品
- ✅ CSV一括出品：eBay互換フォーマット生成

**画像処理:**
- ✅ 画像URL検証（HTTPS、5KB-10MB、正しい拡張子）
- ✅ URL正規化（http→https、マークダウン→生URL）
- ✅ 旧形式→新形式URL変換

**データ処理:**
- ✅ 価格計算（eBay手数料、決済手数料、送料、関税、利益率）
- ✅ DeepL翻訳（日本語→英語、辞書ベースの高速化）
- ✅ ブランド抽出とタイトル最適化

**システム:**
- ✅ クロスプラットフォーム対応（Windows / Linux）
- ✅ 環境変数による柔軟な設定
- ✅ DeepL APIキー未設定時の優雅な劣化
- ✅ OAuth自動トークン管理

## アーキテクチャ

```
Yahoo Auctions → yahoo_scraper.py → yahoo_images.csv
                                         ↓
                                    pandas_integrator.py
                                         ↓
メイン管理データ.xlsx (Sheet1: 生データ)
                                         ↓
                        excel_processor_with_deepl.py
                    (価格計算 + DeepL翻訳 + URL変換)
                                         ↓
                        Sheet3: 処理済み + Sheet4: API形式
                                         ↓
                    ┌────────────────────┴────────────────────┐
                    ↓                                         ↓
            ebay_pipeline.py                          csv_exporter.py
         (eBay Trading API)                        (CSV一括出品)
```

## 必要環境

- Python 3.8以上
- Windows または Linux
- eBay Developer Account with API credentials
- DeepL API Key（オプション、翻訳機能用）
- Chrome/ChromeDriver（Yahoo Auctionsスクレイピング用）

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

Windows環境: `sample_windows.env` をコピー
```bash
copy sample_windows.env .env
```

Linux環境: `sample_linux.env` をコピー
```bash
cp sample_linux.env .env
```

`.env` ファイルを編集:
```env
# 必須
EXCEL_PATH=C:/Users/yuki-haru/Documents/メイン管理データ.xlsx
PUBLIC_BASE_URL=https://djc-kiku.biz/eBayImages

# 推奨（翻訳機能用）
DEEPL_API_KEY=your-deepl-api-key-here

# オプション
IMAGE_DIR=C:/Users/yuki-haru/Documents/eBayImages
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

### 4. eBay OAuth認証

半自動認証スクリプトを実行:
```bash
python ebay_oauth.py
```

ブラウザが開き、eBayログイン → 権限承認 → トークン自動保存
`ebay_tokens.json` が作成されます（18ヶ月間有効）

### 5. 設定の確認

```bash
python config.py
```

設定の問題があれば表示されます。

## 使用方法

### 統合パイプライン

**完全ワークフロー（Yahoo → 翻訳 → API + CSV）:**
```bash
python integrated_pipeline.py --with-yahoo --with-translation
```

**APIモードのみ（特定行を出品）:**
```bash
python integrated_pipeline.py --mode api --row 2 --add-suffix
```

**CSVエクスポートのみ:**
```bash
python integrated_pipeline.py --mode csv
```

**ドライラン（詳細出力）:**
```bash
python integrated_pipeline.py --dry-run --verbose
```

### 個別スクリプト

**1. Yahoo Auctionsスクレイピング:**
```bash
python yahoo_scraper.py
```

**2. CSV統合:**
```bash
python pandas_integrator.py yahoo_images.csv
```

**3. Excel処理（翻訳付き）:**
```bash
python excel_processor_with_deepl.py
```

**4. eBay API出品:**
```bash
python ebay_pipeline.py --row 2 --add-suffix
```

**5. CSVエクスポート:**
```bash
python csv_exporter.py
```

**6. OAuthトークン更新:**
```bash
python ebay_oauth.py
```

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
├── README.md                           # このファイル（概要とクイックスタート）
├── INTEGRATION.md                      # 完全統合ガイド（詳細ワークフロー）
├── USAGE.md                            # 元のeBayパイプライン使用ガイド
├── requirements.txt                    # Python依存パッケージ
│
├── config.py                           # 設定管理（環境変数、パス、APIキー）
├── integrated_pipeline.py              # 統合パイプライン（全コンポーネント統合）
│
├── yahoo_scraper.py                    # Yahoo Auctions画像スクレイピング
├── pandas_integrator.py                # CSV→Excel統合
├── excel_processor_with_deepl.py       # Excel処理（価格計算・翻訳・URL変換）
├── excel_processor.py                  # 基本Excel処理（翻訳なし）
│
├── ebay_pipeline.py                    # eBay API出品パイプライン
├── ebay_api.py                         # eBay Trading API wrapper
├── image_upload.py                     # 画像URL検証
├── ebay_oauth.py                       # OAuth自動トークン管理
│
├── csv_exporter.py                     # CSV一括出品エクスポート
├── ebay_draft_listing_template.csv     # CSVテンプレート
│
├── sample_windows.env                  # Windows環境設定サンプル
├── sample_linux.env                    # Linux環境設定サンプル
└── ebay_tokens.json                    # OAuthトークン（自動生成）
```

## Excelシート構造

### Sheet1（生データ - 入力）
- B列: タイトル（日本語）
- C列: 価格（JPY）
- N列: Yahoo AuctionsのURL
- AD列: 画像URL（スクレイパーから）

### Sheet3（処理済みデータ - 中間）
- B列: Auction ID
- C列: Category ID (47153)
- D列: タイトル（英語、翻訳済み）
- F列: 価格（USD、計算済み）
- G列: 数量 (1)
- H列: メイン画像URL
- I-K列: 状態、説明、形式

### Sheet4（APIフォーマット - 出力）
17列（A-Q）、eBay AddFixedPriceItem API用

詳細な列マッピングは [INTEGRATION.md](INTEGRATION.md) を参照してください。

## 主要機能の詳細

### 1. DeepL翻訳
- 自動日本語→英語翻訳
- 辞書ベースのブランド名翻訳
- APIキー未設定時の優雅な劣化
- タイトル長管理（80文字）

### 2. 価格計算
- JPY → USD変換（レート: 140）
- eBay手数料（13.25%）
- 決済手数料（2.9%）
- 送料（$25）
- 関税（25%）
- 利益率（15%）
- 最低価格: $99.99

### 3. 画像検証
- HTTPS強制
- サイズチェック: 5KB - 10MB
- フォーマット: .jpg, .jpeg, .png, .gif, .webp
- アクセシビリティテスト（HEAD/GETリクエスト）

### 4. Yahoo Auctionsスクレイピング
- ヘッドレスChrome/Selenium
- 1オークションあたり最大5枚の画像抽出
- 公開URL生成
- ExcelとCSVに保存

### 5. 二重出力
- **API出力**: eBay Trading API直接出品
- **CSV出力**: 一括出品互換フォーマット

## テスト

**ユニットテスト:**
```bash
pytest
```

**個別コンポーネントテスト:**
```bash
python config.py
python yahoo_scraper.py
python excel_processor_with_deepl.py
python ebay_pipeline.py --dry-run --verbose
```

**完全ワークフローテスト（ドライラン）:**
```bash
python integrated_pipeline.py --dry-run --verbose
```

## トラブルシューティング

### よくある問題

**DeepL翻訳が動作しない:**
- .envでDEEPL_API_KEYを設定
- パイプラインは翻訳なしでも動作（日本語タイトル使用）

**Yahooスクレイピング失敗:**
- インターネット接続を確認
- Chrome/ChromeDriverインストール確認
- Yahoo AuctionsのURLが正しいか確認

**Excelファイルが見つからない:**
- .envでEXCEL_PATHを確認
- フォワードスラッシュを使用: `C:/Users/...`

**eBay認証エラー:**
- `python ebay_oauth.py`を実行してトークン更新
- ebay_tokens.jsonが存在するか確認

**画像URL検証失敗:**
- 画像が公開アクセス可能か確認
- HTTPSのみ（HTTPは不可）
- サイズ: 5KB - 10MB
- 拡張子: .jpg, .jpeg, .png, .gif, .webp

詳細なトラブルシューティングは [INTEGRATION.md](INTEGRATION.md) を参照してください。

## 本番ワークフロー

```bash
# 完全ワークフロー
python integrated_pipeline.py --with-yahoo --with-translation --mode both

# またはステップバイステップ:
python yahoo_scraper.py
python pandas_integrator.py yahoo_images.csv
python excel_processor_with_deepl.py
python ebay_pipeline.py --row 2 --add-suffix
python csv_exporter.py
```

## 詳細ドキュメント

- **[INTEGRATION.md](INTEGRATION.md)** - 完全統合ガイド（ワークフロー詳細）
- **[USAGE.md](USAGE.md)** - 元のeBayパイプライン使用ガイド
- **[sample_windows.env](sample_windows.env)** - Windows環境テンプレート
- **[sample_linux.env](sample_linux.env)** - Linux環境テンプレート

## 貢献

理解すべき主要領域:
- 設定管理（config.py）
- Excelシート構造と列マッピング
- DeepL翻訳ロジック
- 画像URL検証
- eBay API XML生成
- OAuthトークン管理

## セキュリティ

- ebay_tokens.jsonを非公開に保つ
- .envファイルをコミットしない
- DeepL APIキーを保護
- 機密データには.gitignoreを使用

## ライセンス

このプロジェクトは内部使用のみを目的としています。

## 開発者

- Created by: Devin AI
- Requested by: @myushwa
- Link to Devin run: https://app.devin.ai/sessions/72340b1975894d4c809d5c4dc3379950
