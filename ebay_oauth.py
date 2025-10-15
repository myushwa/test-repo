#!/usr/bin/env python3
"""
eBay OAuth Authentication Manager
Semi-automatic token refresh and management
"""
import base64
import json
import requests
import webbrowser
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading
import time
from datetime import datetime, timedelta
import sys
import os

try:
    from config import PipelineConfig
except ModuleNotFoundError:
    script_dir = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else os.getcwd()
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    from config import PipelineConfig

try:
    config = PipelineConfig.from_env()
    CLIENT_ID = config.ebay_client_id
    CLIENT_SECRET = config.ebay_client_secret
    RUNAME = config.ebay_runame
except Exception:
    CLIENT_ID = os.getenv("EBAY_CLIENT_ID", "")
    CLIENT_SECRET = os.getenv("EBAY_CLIENT_SECRET", "")
    RUNAME = os.getenv("EBAY_RUNAME", "")

auth_code_received = None

class AuthCodeHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        global auth_code_received
        query = urllib.parse.urlparse(self.path).query
        params = urllib.parse.parse_qs(query)
        
        if 'code' in params:
            auth_code_received = params['code'][0]
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            html = """
            <!DOCTYPE html>
            <html>
            <head><title>認証成功</title></head>
            <body>
                <div style="text-align:center; padding:50px;">
                    <h1 style="color:green;">✅ 認証成功！</h1>
                    <p>このウィンドウを閉じてください。</p>
                </div>
            </body>
            </html>
            """
            self.wfile.write(html.encode())
        else:
            self.send_response(400)
            self.end_headers()
    
    def log_message(self, format, *args):
        pass

def start_local_server():
    server = HTTPServer(('localhost', 8888), AuthCodeHandler)
    server.timeout = 120
    server.handle_request()

def get_auth_code_semi_auto():
    global auth_code_received
    auth_code_received = None
    
    print("=" * 60)
    print("eBay OAuth 半自動認証")
    print("=" * 60)
    
    scope_string = "https://api.ebay.com/oauth/api_scope https://api.ebay.com/oauth/api_scope/sell.inventory https://api.ebay.com/oauth/api_scope/sell.account https://api.ebay.com/oauth/api_scope/sell.fulfillment"
    
    auth_url = (
        f"https://auth.ebay.com/oauth2/authorize?"
        f"client_id={CLIENT_ID}"
        f"&redirect_uri={urllib.parse.quote(RUNAME)}"
        f"&response_type=code"
        f"&scope={urllib.parse.quote(scope_string)}"
    )
    
    print("📌 ブラウザが開きます...")
    print("   1. eBayにログイン")
    print("   2. 権限を承認")
    print("   3. 自動的にコードを取得します\n")
    
    webbrowser.open(auth_url)
    
    print("⏳ 認証コードを待っています（2分間）...")
    
    start_time = time.time()
    while time.time() - start_time < 120:
        if auth_code_received:
            break
        elapsed = int(time.time() - start_time)
        if elapsed % 10 == 0 and elapsed > 0:
            remaining = int(120 - elapsed)
            print(f"   待機中... (残り{remaining}秒)")
        time.sleep(1)
    
    if not auth_code_received:
        print("\n⚠️ 自動取得できませんでした。")
        print("リダイレクトURLから code= の値をコピーしてください：")
        auth_code_received = input("認証コード: ").strip()
    
    return urllib.parse.unquote(auth_code_received) if auth_code_received else None

class eBayTokenManager:
    def __init__(self, token_file=None):
        if token_file is None:
            try:
                config = PipelineConfig.from_env()
                token_file = config.ebay_tokens_path
            except Exception:
                token_file = "ebay_tokens.json"
        self.token_file = token_file
        self.tokens = self.load_tokens()
    
    def load_tokens(self):
        try:
            with open(self.token_file, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"📝 {self.token_file} が見つかりません。新規作成します。")
            return {}
        except json.JSONDecodeError:
            print(f"⚠️ {self.token_file} の読み込みに失敗しました。")
            return {}
        except Exception as e:
            print(f"⚠️ エラー: {e}")
            return {}
    
    def save_tokens(self, tokens):
        tokens['updated_at'] = datetime.now().isoformat()
        with open(self.token_file, 'w') as f:
            json.dump(tokens, f, indent=2)
        self.tokens = tokens
        print(f"✅ トークンを {self.token_file} に保存しました")
    
    def get_new_tokens(self, auth_code):
        auth_str = f"{CLIENT_ID}:{CLIENT_SECRET}"
        b64_auth = base64.b64encode(auth_str.encode()).decode()
        
        headers = {
            "Authorization": f"Basic {b64_auth}",
            "Content-Type": "application/x-www-form-urlencoded"
        }
        
        data = {
            "grant_type": "authorization_code",
            "code": auth_code,
            "redirect_uri": RUNAME
        }
        
        resp = requests.post(
            "https://api.ebay.com/identity/v1/oauth2/token",
            headers=headers,
            data=data
        )
        
        if resp.status_code == 200:
            return resp.json()
        else:
            print(f"❌ エラー: {resp.text}")
            return None
    
    def refresh_access_token(self):
        if 'refresh_token' not in self.tokens:
            print("❌ Refresh Tokenがありません")
            return False
        
        auth_str = f"{CLIENT_ID}:{CLIENT_SECRET}"
        b64_auth = base64.b64encode(auth_str.encode()).decode()
        
        headers = {
            "Authorization": f"Basic {b64_auth}",
            "Content-Type": "application/x-www-form-urlencoded"
        }
        
        data = {
            "grant_type": "refresh_token",
            "refresh_token": self.tokens['refresh_token'],
            "scope": "https://api.ebay.com/oauth/api_scope/sell.inventory https://api.ebay.com/oauth/api_scope/sell.account https://api.ebay.com/oauth/api_scope/sell.fulfillment"
        }
        
        resp = requests.post(
            "https://api.ebay.com/identity/v1/oauth2/token",
            headers=headers,
            data=data
        )
        
        if resp.status_code == 200:
            new_tokens = resp.json()
            if 'refresh_token' not in new_tokens:
                new_tokens['refresh_token'] = self.tokens['refresh_token']
            self.save_tokens(new_tokens)
            print("✅ Access Token更新成功！")
            return True
        else:
            print(f"❌ 更新失敗: {resp.text}")
            return False
    
    def get_valid_access_token(self):
        if not self.tokens or 'access_token' not in self.tokens:
            print("⚠️ トークンがありません。新規認証が必要です。")
            auth_code = get_auth_code_semi_auto()
            if auth_code:
                print(f"\n✅ 認証コード取得: {auth_code[:20]}...")
                tokens = self.get_new_tokens(auth_code)
                if tokens:
                    self.save_tokens(tokens)
                    print("\n" + "=" * 80)
                    print("✅ 初回認証成功！")
                    print(f"🔑 Refresh Token: {tokens['refresh_token'][:50]}...")
                    print("   → 18ヶ月間有効です")
                    print("=" * 80)
                    return tokens['access_token']
            return None
        
        print("🔄 Access Tokenを確認中...")
        if self.refresh_access_token():
            return self.tokens['access_token']
        
        return None

def main():
    print("\n" + "=" * 60)
    print("eBay トークン自動管理システム")
    print(f"実行時刻: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60 + "\n")
    
    manager = eBayTokenManager()
    access_token = manager.get_valid_access_token()
    
    if access_token:
        print(f"\n✅ 有効なAccess Token取得完了")
        print(f"   Token: {access_token[:50]}...")
        print(f"   有効期限: {manager.tokens.get('expires_in', 7200)}秒")
        
        if 'refresh_token' in manager.tokens:
            print(f"\n📌 Refresh Token保存済み")
            print(f"   次回からは自動更新されます（18ヶ月間有効）")
        
        print("\n" + "=" * 60)
        print("✅ eBay APIを使用する準備ができました！")
        print("=" * 60)
        
        return manager.tokens
    else:
        print("\n❌ トークン取得に失敗しました")
        return None

if __name__ == "__main__":
    tokens = main()
    if tokens:
        print("\n【取得したトークン情報】")
        print(f"Access Token: {tokens.get('access_token', '')[:50]}...")
        print(f"Refresh Token: {tokens.get('refresh_token', '')[:50]}...")
        print(f"有効期限: {tokens.get('expires_in', 0)}秒")
