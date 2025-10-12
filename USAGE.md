# 使用方法とトラブルシューティング

## 詳細な実行手順

### 初回セットアップ

1. **Pythonのインストール確認**
   ```bash
   python --version
   ```
   Python 3.8以上が必要です。

2. **依存パッケージのインストール**
   ```bash
   pip install -r requirements.txt
   ```

3. **環境設定ファイルの作成**
   
   `.env` ファイルを作成し、以下の内容を記述:
   ```env
   PUBLIC_BASE_URL=https://djc-kiku.biz/eBayImages
   IMAGE_DIR=C:/Users/yuki-haru/Documents/eBayImages/work
   EXCEL_PATH=C:/Users/yuki-haru/Documents/メイン管理データ.xlsx
   ```

4. **eBayトークンファイルの作成**
   
   `ebay_tokens.json` ファイルを作成し、実際のトークンを記述:
   ```json
   {
     "access_token": "v^1.1#i^1#...",
     "refresh_token": "v^1.1#i^1#...",
     "expires_in": 7200,
     "token_type": "User Access Token"
   }
   ```

### ドライラン実行

ドライランモードでは、API呼び出しを行わず、XML生成と画像URL検証のみを実行します。

```bash
python ebay_pipeline.py --row 2 --dry-run --env .env
```

**期待される出力:**
```
================================================================================
eBay 5-Image Upload Pipeline
================================================================================
Mode: DRY RUN
Row: 2
Env file: .env
Tokens: ebay_tokens.json
================================================================================

✓ Configuration loaded
  Excel: C:\Users\yuki-haru\Documents\メイン管理データ.xlsx
  Public Base URL: https://djc-kiku.biz/eBayImages

Loading Excel row 2...
✓ Row data loaded
  AuctionID: v1198942533
  Title: SEIKO Quartz Watch Movement - Vintage Japan
  SKU: SEIKO-v1198942533

Extracting and validating image URLs...
✓ 5 / 5 images validated successfully
  [1] https://djc-kiku.biz/eBayImages/v1198942533/v1198942533_01.jpg
  [2] https://djc-kiku.biz/eBayImages/v1198942533/v1198942533_02.jpg
  [3] https://djc-kiku.biz/eBayImages/v1198942533/v1198942533_03.jpg
  [4] https://djc-kiku.biz/eBayImages/v1198942533/v1198942533_04.jpg
  [5] https://djc-kiku.biz/eBayImages/v1198942533/v1198942533_05.jpg

Generating AddFixedPriceItem XML...
✓ XML generated

================================================================================
PictureDetails section:
================================================================================
<PictureDetails>
  <ExternalPictureURL>https://djc-kiku.biz/eBayImages/v1198942533/v1198942533_01.jpg</ExternalPictureURL>
  <ExternalPictureURL>https://djc-kiku.biz/eBayImages/v1198942533/v1198942533_02.jpg</ExternalPictureURL>
  <ExternalPictureURL>https://djc-kiku.biz/eBayImages/v1198942533/v1198942533_03.jpg</ExternalPictureURL>
  <ExternalPictureURL>https://djc-kiku.biz/eBayImages/v1198942533/v1198942533_04.jpg</ExternalPictureURL>
  <ExternalPictureURL>https://djc-kiku.biz/eBayImages/v1198942533/v1198942533_05.jpg</ExternalPictureURL>
</PictureDetails>
================================================================================

DRY RUN MODE: Skipping API calls

✓ Dry run completed successfully
```

### 本番実行

本番環境で実際にeBayに出品する場合:

```bash
python ebay_pipeline.py --row 2 --tokens ebay_tokens.json --add-suffix
```

**オプション:**
- `--row <番号>`: 処理するExcelの行番号（1がヘッダー、2以降がデータ）
- `--env <ファイル>`: 環境設定ファイル（デフォルト: .env）
- `--tokens <ファイル>`: eBayトークンファイル（デフォルト: ebay_tokens.json）
- `--add-suffix`: Title末尾に一意のサフィックスを付加（Duplicate回避）
- `--dry-run`: ドライランモード

**期待される出力（成功時）:**
```
================================================================================
eBay 5-Image Upload Pipeline
================================================================================
Mode: PRODUCTION
Row: 2
...

Calling AddFixedPriceItem API...
✓ API call completed (HTTP 200)
  Ack: Success
  ItemID: 123456789012

Calling GetItem API for ItemID 123456789012...
✓ GetItem API call completed (HTTP 200)
✓ 5 PictureURLs returned:
  [1] https://i.ebayimg.com/00/s/MTYwMFgxMjAw/z/abc...
  [2] https://i.ebayimg.com/00/s/MTYwMFgxMjAw/z/def...
  [3] https://i.ebayimg.com/00/s/MTYwMFgxMjAw/z/ghi...
  [4] https://i.ebayimg.com/00/s/MTYwMFgxMjAw/z/jkl...
  [5] https://i.ebayimg.com/00/s/MTYwMFgxMjAw/z/mno...

✓ All 5 images verified successfully!

================================================================================
Pipeline completed successfully!
================================================================================
```

## ユニットテスト

### テストの実行

```bash
python -m pytest test_url_extraction.py -v
```

**期待される出力:**
```
test_url_extraction.py::test_normalize_url_https PASSED
test_url_extraction.py::test_normalize_url_markdown PASSED
test_url_extraction.py::test_normalize_url_strip PASSED
test_url_extraction.py::test_normalize_url_empty PASSED
test_url_extraction.py::test_is_image_url_ok_valid PASSED
test_url_extraction.py::test_is_image_url_ok_not_https PASSED
test_url_extraction.py::test_is_image_url_ok_wrong_extension PASSED
test_url_extraction.py::test_is_image_url_ok_too_small PASSED
test_url_extraction.py::test_is_image_url_ok_too_large PASSED
test_url_extraction.py::test_collect_row_urls PASSED
test_url_extraction.py::test_collect_row_urls_max_count PASSED
test_url_extraction.py::test_collect_row_urls_with_invalid PASSED
test_url_extraction.py::test_collect_row_urls_normalize PASSED

===================== 13 passed in 0.15s =====================
```

## トラブルシューティング

### 問題: "✗ Failed to load token"

**原因:** `ebay_tokens.json` が見つからないか、形式が正しくない

**解決策:**
1. `ebay_tokens.json` ファイルが存在することを確認
2. ファイルの内容が有効なJSON形式であることを確認
3. `access_token` キーが存在することを確認

```bash
# ファイルの確認
type ebay_tokens.json
```

### 問題: "⚠ Warning: Only X out of 5 images validated successfully"

**原因:** 画像URLが検証に失敗している

**解決策:**
1. URLがhttps://で始まることを確認
2. URLが有効な画像ファイル（.jpg, .jpeg, .png, .gif, .webp）を指していることを確認
3. 画像のファイルサイズが5KB〜10MBの範囲内であることを確認
4. 画像のContent-Typeがimage/*であることを確認

**デバッグ方法:**
```python
import image_upload
url = "https://djc-kiku.biz/eBayImages/v1198942533/v1198942533_01.jpg"
print(image_upload.is_image_url_ok(url))
```

### 問題: "Duplicate listing" エラー (Error Code 21919067)

**原因:** 同じタイトルの商品が既に存在する

**解決策:**
`--add-suffix` オプションを使用してTitle末尾に一意のサフィックスを付加:

```bash
python ebay_pipeline.py --row 2 --tokens ebay_tokens.json --add-suffix
```

これにより、Titleの末尾に `[TEST-20251012-130000]` のような一意のサフィックスが付加されます。

### 問題: Excel読み込みエラー

**原因:** Excelファイルのパスが正しくないか、ファイルが開いている

**解決策:**
1. `.env` ファイルの `EXCEL_PATH` が正しいことを確認
2. Excelファイルが閉じていることを確認
3. ファイルパスをフルパスで指定

```env
# 正しい形式（Windowsの場合）
EXCEL_PATH=C:/Users/yuki-haru/Documents/メイン管理データ.xlsx
```

### 問題: 画像が5枚未満しか表示されない

**原因:** Excelの列名が正しくないか、URLが空欄

**解決策:**
1. Excelの1行目（ヘッダー）に `Image1`, `Image2`, `Image3`, `Image4`, `Image5` が含まれることを確認
2. 各セルにhttps://で始まるURLが入力されていることを確認
3. サンプルデータで動作確認:

```bash
python create_sample_excel.py
python ebay_pipeline.py --row 2 --dry-run --env sample.env
```

### 問題: API呼び出しでタイムアウト

**原因:** ネットワークの問題またはeBay APIサーバーの遅延

**解決策:**
1. インターネット接続を確認
2. 時間をおいて再度試行
3. VPN使用時は切断して試行

### 問題: GetItemでPictureURLが5本返らない

**原因:** eBayの画像処理が完了していない可能性

**解決策:**
1. 数分待ってから再度GetItemを呼び出す
2. eBayの商品ページで実際の画像を確認
3. 画像URLが正しくアップロードされているかeBay側で確認

## サンプルデータでの動作確認

1. **サンプルExcelファイルの生成:**
   ```bash
   python create_sample_excel.py
   ```

2. **ドライランで動作確認:**
   ```bash
   python ebay_pipeline.py --row 2 --dry-run --env sample.env
   ```

3. **ユニットテストの実行:**
   ```bash
   python -m pytest test_url_extraction.py -v
   ```

## Windows環境での注意事項

1. **パスの指定:** 
   - フォワードスラッシュ `/` を使用: `C:/Users/...`
   - バックスラッシュ `\` の場合はエスケープ: `C:\\Users\\...`

2. **日本語ファイル名:**
   - UTF-8エンコーディングで保存されていることを確認
   - ファイルパスに日本語が含まれていても動作します

3. **コマンドプロンプト vs PowerShell:**
   - どちらでも動作しますが、PowerShellの使用を推奨

## 本番運用時の推奨事項

1. **トークンの管理:**
   - `ebay_tokens.json` を安全な場所に保管
   - Gitにコミットしない（.gitignoreに追加済み）
   - 定期的にトークンを更新

2. **バックアップ:**
   - Excelファイルは定期的にバックアップ
   - 出品前にドライランで確認

3. **ログの保存:**
   ```bash
   python ebay_pipeline.py --row 2 --tokens ebay_tokens.json > output.log 2>&1
   ```

4. **バッチ処理:**
   複数行を連続処理する場合はスクリプトを作成:
   ```bash
   @echo off
   for /l %%i in (2,1,10) do (
     python ebay_pipeline.py --row %%i --tokens ebay_tokens.json --add-suffix
     timeout /t 5
   )
   ```

## サポート

問題が解決しない場合は、以下の情報を含めて報告してください:

1. エラーメッセージの全文
2. 実行したコマンド
3. `.env` ファイルの内容（パスワードやトークンは除く）
4. Excelファイルの構造（ヘッダー行のみ）
5. Python バージョン（`python --version`）
