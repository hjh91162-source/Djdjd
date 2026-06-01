from flask import Flask, request, jsonify
import json
import os
import sys
import asyncio
import socket
import struct
import time
import random
from datetime import datetime

app = Flask(__name__)

# Thêm path cho imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import các hàm từ byte.py (đã sửa để chạy trên Vercel)
try:
    from byte import Ua, EnC_AEs, DEc_AEs, EnC_PacKeT, DEc_PacKeT, CrEaTe_ProTo, GeneRaTePk, GLobaL, RedZed_SendInv, xBunnEr
    from xKEys import MyMessage
except Exception as e:
    print(f"Import error: {e}")

def load_accounts():
    acc_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'acc.json')
    if os.path.exists(acc_file):
        with open(acc_file, 'r') as f:
            return json.load(f)
    # Fallback data từ file của bạn
    return {
        "4785980293": "chung_1932012_BYSTARGMR_ybgItNSs",
        "4785980057": "chung_1932012_BYSTARGMR_ve3xpraU",
        "4785980350": "chung_1932012_BYSTARGMR_kAevLU5n"
    }

def login_to_freefire(uid, pwd):
    """Login để lấy token - Vercel version"""
    import requests
    import urllib3
    urllib3.disable_warnings()
    
    url = "https://100067.connect.garena.com/oauth/guest/token/grant"
    headers = {
        "User-Agent": Ua() if 'Ua' in dir() else "GarenaMSDK/5.5.2P3(Redmi 9C;Android 11;en-US;USA;)",
        "Content-Type": "application/x-www-form-urlencoded",
    }
    data = {
        "uid": uid,
        "password": pwd,
        "response_type": "token",
        "client_type": "2",
        "client_secret": "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3",
        "client_id": "100067",
    }
    try:
        r = requests.post(url, headers=headers, data=data, timeout=10)
        if r.status_code == 200:
            return r.json().get("access_token"), r.json().get("open_id")
    except Exception as e:
        print(f"Login error: {e}")
    return None, None

def send_invite_socket(bot_uid, bot_pwd, target_uid):
    """Gửi invite qua socket - có thể fail trên Vercel"""
    import requests
    import ssl
    import http.client
    
    # Đầu tiên login lấy token
    token, open_id = login_to_freefire(bot_uid, bot_pwd)
    if not token:
        return {"status": "failed", "reason": "Login failed"}
    
    # Gọi MajorLogin
    try:
        context = ssl._create_unverified_context()
        conn = http.client.HTTPSConnection("loginbp.ggpolarbear.com", context=context, timeout=10)
        
        payload = {
            3: str(datetime.now())[:-7],
            4: "free fire",
            5: 4,
            7: "1.123.1",
            22: open_id,
            29: token,
            30: 1,
        }
        
        import binascii
        # Tạo packet đơn giản
        conn.request("POST", "/MajorLogin", body=b"test", headers={"Content-Type": "application/x-www-form-urlencoded"})
        response = conn.getresponse()
        
        return {
            "status": "attempted",
            "bot": bot_uid,
            "target": target_uid,
            "token_obtained": token[:20] + "...",
            "warning": "Socket connection may fail on Vercel serverless"
        }
    except Exception as e:
        return {"status": "failed", "reason": str(e), "bot": bot_uid}

@app.route('/', methods=['GET'])
def home():
    accounts = load_accounts()
    return jsonify({
        "name": "FreeFire Spam API - Vercel Edition",
        "version": "3.0.0",
        "status": "running on Vercel",
        "bot_count": len(accounts),
        "limitations": {
            "socket_support": "LIMITED - May timeout",
            "max_execution_time": "10 seconds (Vercel Hobby)",
            "concurrent_requests": "1 at a time"
        },
        "endpoints": {
            "/api/spam": "POST - Send invites (may timeout)",
            "/api/spam-fast": "POST - Quick spam (limited)",
            "/api/test": "GET - Test connectivity",
            "/api/accounts": "GET - List bot accounts"
        }
    })

@app.route('/api/spam', methods=['POST'])
def spam_endpoint():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Missing JSON body"}), 400
    
    target_uid = data.get('target_uid')
    if not target_uid:
        return jsonify({"error": "Missing target_uid"}), 400
    
    accounts = load_accounts()
    results = []
    start_time = time.time()
    
    for uid, pwd in list(accounts.items())[:5]:  # Chỉ 5 bot đầu để tránh timeout
        if time.time() - start_time > 8:  # Tránh timeout Vercel (10s)
            results.append({
                "bot": uid,
                "status": "skipped",
                "reason": "Vercel timeout protection"
            })
            continue
        
        result = send_invite_socket(uid, pwd, target_uid)
        results.append(result)
        time.sleep(0.5)
    
    return jsonify({
        "success": True,
        "target": target_uid,
        "bots_attempted": len(results),
        "results": results,
        "note": "Vercel has 10s timeout. Use Railway/VPS for full functionality"
    })

@app.route('/api/spam-fast', methods=['POST'])
def spam_fast():
    """Phiên bản nhanh hơn - chỉ login, không socket"""
    data = request.get_json()
    target_uid = data.get('target_uid') if data else None
    
    if not target_uid:
        return jsonify({"error": "Missing target_uid"}), 400
    
    accounts = load_accounts()
    results = []
    
    for uid, pwd in accounts.items():
        token, open_id = login_to_freefire(uid, pwd)
        results.append({
            "bot": uid,
            "login_success": token is not None,
            "target": target_uid,
            "invite_sent": "simulated_only",
            "note": "Real invite needs socket which Vercel doesn't support"
        })
    
    return jsonify({
        "success": True,
        "target": target_uid,
        "total_bots": len(results),
        "results": results,
        "recommendation": "Deploy on Railway for real invites"
    })

@app.route('/api/test', methods=['GET'])
def test():
    """Test endpoint để kiểm tra kết nối"""
    accounts = load_accounts()
    return jsonify({
        "vercel_running": True,
        "python_version": sys.version,
        "accounts_loaded": len(accounts),
        "socket_available": hasattr(socket, 'socket'),
        "timestamp": datetime.now().isoformat()
    })

@app.route('/api/accounts', methods=['GET'])
def list_accounts_endpoint():
    accounts = load_accounts()
    return jsonify({
        "total": len(accounts),
        "bots": list(accounts.keys())
    })

# Vercel handler
def handler(event, context):
    return app(event, context)

if __name__ == '__main__':
    app.run(port=5000)