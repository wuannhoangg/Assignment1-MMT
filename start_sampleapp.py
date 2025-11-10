# -*- coding: utf-8 -*-
"""
Hybrid Tracker Server (V11 - HOAN CHINH)

- REST API (WeApRous):
  * POST   /register         : (Web UI) Dang ky tai khoan moi
  * POST   /submit-info      : (P2P) peer dang ky / heartbeat
  * GET    /get-list         : (P2P) tra danh sach peer dang hoat dong
  * POST   /add-list         : (P2P) them danh sach kenh (stub)
  * POST   /connect-peer     : (P2P) tra ve ip/port cua peer dich
  * POST   /broadcast-peer   : (P2P) tra ve danh sach peers de broadcast
  * POST   /send-peer        : (P2P) xac nhan gui 1–1
  * POST   /join             : (P2P) peer tham gia mot kenh
  * GET    /get-all-channels : (P2P) tra danh sach kenh toan cuc
"""
import json
import time
import threading
import argparse
import os
from daemon.weaprous import WeApRous

# --- CAU HINH ---
TTL_SECONDS = 90
GC_INTERVAL_SECONDS = 30
USER_DB_FILE = 'db/users.json'

app = WeApRous()

# --- BIEN TOAN CUC VA LOCKS ---
active_peers = {}
global_channels = set(["general"]) # Luon co kenh general
peer_lock = threading.Lock()
user_db_lock = threading.Lock()

# --- HAM HELPER (P2P) ---
def _now():
    return time.time()

def _is_alive(peer):
    return _now() - peer.get("last_seen", 0) <= TTL_SECONDS

def _purge_dead_peers_locked():
    """Xoa peer da het TTL (yeu cau dang giu peer_lock)."""
    dead = [uid for uid, meta in active_peers.items() if not _is_alive(meta)]
    for uid in dead:
        print(f"[TrackerGC] Peer {uid} da het han. Dang xoa...")
        active_peers.pop(uid, None)

def _serialize_peers_locked():
    """Tao ban sao an toan de tra ve JSON."""
    return {
        uid: {
            "ip": meta.get("ip"),
            "port": meta.get("port"),
            "channels": list(meta.get("channels", [])),
            "last_seen": meta.get("last_seen", 0)
        } for uid, meta in active_peers.items() if _is_alive(meta)
    }

def _ip_from_headers(headers):
    return (headers or {}).get("X-Real-IP", "0.0.0.0")

# --- HAM HELPER (CSDL User - V10) ---
def load_user_db():
    with user_db_lock:
        if not os.path.exists(USER_DB_FILE): return {}
        try:
            with open(USER_DB_FILE, 'r') as f: return json.load(f)
        except json.JSONDecodeError: return {}

def save_user_db(db):
    with user_db_lock:
        with open(USER_DB_FILE, 'w') as f: json.dump(db, f, indent=4)

# --- API CHO WEB (Task 1 - V10) ---

@app.route('/register', methods=['POST'])
def register(headers, body):
    """(Web UI) Dang ky tai khoan moi."""
    print("[Tracker] Nhan duoc /register")
    try:
        data = json.loads(body or "{}")
        username = data.get('username')
        password = data.get('password')
        if not username or not password:
            return {"ok": False, "error": "Missing username or password", "code": 400}
        
        db = load_user_db()
        if username in db:
            return {"ok": False, "error": "Username already exists", "code": 409}
        
        db[username] = password # (Nen hash mat khau o day)
        save_user_db(db)
        
        print(f"[Tracker] Da dang ky user moi: {username}")
        return {"ok": True, "message": "Registration successful"}
    except Exception as e:
        return {"ok": False, "error": str(e), "code": 500}

# --- API CHO P2P (Task 2 - V-Patch) ---

# --- ĐOẠN CODE ĐÃ SỬA LỖI (Thêm Log) ---
@app.route('/submit-info', methods=['POST'])
def submit_info(headers, body):
    """(P2P) Peer dang ky / heartbeat.
    Body JSON: {"username": "...", "port": 9001, "channels": ["general"]}
    """
    try:
        data = json.loads(body or "{}")
        username = str(data.get("username", "")).strip()
        port = int(data.get("port", 0))
        
        # [SỬA LỖI] Đọc kênh do client gửi. Mặc định là None.
        client_channels = data.get("channels") 
        
        # LOG CHẨN ĐOÁN 1: Kiểm tra data
        if not username or not port:
            # Thêm print de biet ly do fail
            print(f"\033[91m[Tracker Lỗi] submit_info FAILED: username hoac port bi thieu. Data: {data}\033[0m")
            return {"ok": False, "error": "missing username/port", "code": 400}

        with peer_lock:
            
            # [SỬA LỖI] Lấy thông tin peer cũ (nếu có)
            existing_peer = active_peers.get(username, {})
            
            # [SỬA LỖI] Quyết định danh sách kênh cuối cùng
            if client_channels is not None:
                # Nếu client gửi list, dùng list đó (vd: lần đầu join)
                final_channels = list(dict.fromkeys(client_channels + ["general"]))
            else:
                # Nếu client KHÔNG gửi list (đây là heartbeat),
                # TÁI SỬ DỤNG list kênh cũ.
                final_channels = existing_peer.get("channels", ["general"])

            # Ghi đè với thông tin ĐÃ BẢO TOÀN
            active_peers[username] = {
                "ip": _ip_from_headers(headers),
                "port": port,
                "channels": final_channels, # <-- Dùng list đã bảo toàn
                "last_seen": _now(),
            }
        
        # LOG CHẨN ĐOÁN 2: Bỏ comment dòng này
        print(f"\033[92m[Tracker] Nhan heartbeat P2P thanh cong tu: {username} (Port: {port})\033[0m")
        return {"ok": True, "peer": {username: active_peers[username]}}
    
    except Exception as e:
        # LOG CHẨN ĐOÁN 3: Bat loi JSON hoac loi khac
        print(f"\033[91m[Tracker Lỗi] submit_info CRASHED: {e}. Body nhan duoc: {body}\033[0m")
        return {"ok": False, "error": f"{type(e).__name__}: {e}", "code": 500}

@app.route('/get-list', methods=['GET'])
def get_list(headers, body):
    """(P2P) Tra danh sach peer dang hoat dong."""
    with peer_lock:
        _purge_dead_peers_locked()
        # print("[Tracker] Nhan duoc /get-list")
        return {"ok": True, "peers": _serialize_peers_locked()}

@app.route('/add-list', methods=['POST'])
def add_list(headers, body):
    """(P2P) Stub: them batch kenh vao he thong."""
    try:
        data = json.loads(body or "{}")
        chs = data.get("channels", []) or []
        if not isinstance(chs, list):
            return {"ok": False, "error": "channels must be a list", "code": 400}
        with peer_lock:
            for c in chs:
                if isinstance(c, str) and c.strip():
                    global_channels.add(c.strip())
        return {"ok": True, "channels": sorted(global_channels)}
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}", "code": 500}

@app.route('/connect-peer', methods=['POST'])
def connect_peer(headers, body):
    """(P2P) Tra thong tin ket noi cua peer dich."""
    try:
        data = json.loads(body or "{}")
        to_user = str(data.get("to", "")).strip()
        if not to_user:
            return {"ok": False, "error": "missing 'to'", "code": 400}
        with peer_lock:
            _purge_dead_peers_locked()
            meta = active_peers.get(to_user)
            if not meta or not _is_alive(meta):
                return {"ok": False, "error": "peer not found", "code": 410}
            return {"ok": True, "peer": {"username": to_user, "ip": meta["ip"], "port": meta["port"]}}
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}", "code": 500}

@app.route('/broadcast-peer', methods=['POST'])
def broadcast_peer(headers, body):
    """(P2P) Tra danh sach peers de client broadcast."""
    try:
        data = json.loads(body or "{}")
        from_user = str(data.get("from", "")).strip()
        channel = data.get("channel", None)
        with peer_lock:
            _purge_dead_peers_locked()
            peers = []
            for uid, meta in active_peers.items():
                if not _is_alive(meta) or uid == from_user:
                    continue
                if channel and channel not in meta.get("channels", []):
                    continue
                peers.append({"username": uid, "ip": meta["ip"], "port": meta["port"]})
        return {"ok": True, "fanout": len(peers), "peers": peers}
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}", "code": 500}

@app.route('/send-peer', methods=['POST'])
def send_peer(headers, body):
    """(P2P) Xac nhan gui 1–1 (chi tra dia chi)."""
    try:
        data = json.loads(body or "{}")
        to_user = str(data.get("to", "")).strip()
        if not to_user:
            return {"ok": False, "error": "missing 'to'", "code": 400}
        with peer_lock:
            _purge_dead_peers_locked()
            meta = active_peers.get(to_user)
            if not meta or not _is_alive(meta):
                return {"ok": False, "error": "peer not found", "code": 410}
            dest = {"username": to_user, "ip": meta["ip"], "port": meta["port"]}
        return {"ok": True, "peer": dest}
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}", "code": 500}

@app.route('/join', methods=['POST'])
def join_channel(headers, body):
    """(P2P) Peer tham gia 1 kenh."""
    try:
        data = json.loads(body or "{}")
        # SỬA: "id" -> "username" và uid -> username
        username = str(data.get("username", "")).strip()
        ch = str(data.get("channel", "")).strip()
        if not username or not ch:
            return {"ok": False, "error": "missing username/channel", "code": 400}
        with peer_lock:
            meta = active_peers.get(username) # SỬA: uid -> username
            if not meta:
                return {"ok": False, "error": "peer not found", "code": 404}
            channels = set(meta.get("channels", []))
            channels.add(ch)
            meta["channels"] = list(sorted(channels))
            meta["last_seen"] = _now()
            global_channels.add(ch)
            print(f"[Tracker] {username} da tham gia kenh {ch}") # SỬA: uid -> username
        # SỬA: "id" -> "username" và uid -> username
        return {"ok": True, "username": username, "channels": active_peers[username]["channels"]}
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}", "code": 500}
    
@app.route('/get-all-channels', methods=['GET'])
def get_all_channels(headers, body):
    """(P2P) Tra danh sach kenh toan cuc."""
    with peer_lock:
        print("[Tracker] Nhan duoc /get-all-channels")
        return {"ok": True, "channels": sorted(global_channels)}

# --- LOGIC P2P HEARTBEAT (TUONG DUONG /login CUA V10) ---
# Chung ta se alias (dat bi danh) /login cho /submit-info
# de peer_ws.py V10 van chay duoc
app.route('/login', methods=['POST'])(submit_info)


def _gc_loop():
    """Luong don rac (chay nen)."""
    print(f"[TrackerGC] Khoi chay luong don rac (TTL={TTL_SECONDS}s)")
    while True:
        time.sleep(GC_INTERVAL_SECONDS)
        with peer_lock:
            _purge_dead_peers_locked()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(prog="Tracker", description="V11 Hybrid Chat Tracker")
    parser.add_argument("--server-ip", default="0.0.0.0")
    parser.add_argument("--server-port", type=int, default=8000)
    args = parser.parse_args()

    t = threading.Thread(target=_gc_loop, daemon=True)
    t.start()

    app.prepare_address(args.server_ip, args.server_port)
    print(f"[TrackerServer] Khoi chay tai {args.server_ip}:{args.server_port}")
    app.run()