"""
peer.py (Phiên bản chạy Terminal)
Chương trình P2P chat client đơn giản.

Chương trình này sẽ:
1. (Luồng 1) Chạy P2P Server để lắng nghe tin nhắn từ peer khác.
2. (Luồng 2) Chạy Tracker Client để đăng ký và lấy danh sách peer.
3. (Luồng chính) Đọc input từ người dùng để gửi tin nhắn P2P (broadcast).
"""
import socket
import threading
import json
import time
import argparse
import sys

# === CẤU HÌNH ===
# Địa chỉ của Tracker Server (start_sampleapp.py)
# 
# LƯU Ý: Nếu bạn đã làm Bước 2.3 (Put It All Together), 
# hãy đổi TRACKER_PORT thành 8080 (cổng của proxy)
# Nếu chưa, hãy giữ nguyên 8000.
TRACKER_HOST = '127.0.0.1'
TRACKER_PORT = 8000 

# === BIẾN TOÀN CỤC ===
known_peers = {} # Dict lưu trữ các peer: {"username": {"ip": "...", "port": ...}}
peer_lock = threading.Lock() # Lock để bảo vệ biến known_peers
MY_USERNAME = ""

# --- HÀM HTTP HELPER ---
def http_request(method, host, port, path, body=None):
    """
    Hàm helper để gửi một request HTTP đơn giản (GET hoặc POST).
    """
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.connect((host, port))
        
        # Xây dựng request
        request_line = f"{method.upper()} {path} HTTP/1.1\r\n"
        headers = f"Host: {host}:{port}\r\n"
        headers += "Connection: close\r\n"
        
        body_bytes = b""
        
        if body:
            # Gửi dưới dạng JSON
            body_bytes = body.encode('utf-8')
            headers += f"Content-Type: application/json\r\n"
            headers += f"Content-Length: {len(body_bytes)}\r\n"
        
        request_data = (request_line + headers + "\r\n").encode('utf-8') + body_bytes
        
        s.sendall(request_data)
        
        # Nhận phản hồi
        response_raw = b""
        while True:
            chunk = s.recv(4096)
            if not chunk:
                break
            response_raw += chunk
        
        s.close()
        
        # Tách body ra khỏi header
        try:
            _, response_body_raw = response_raw.split(b'\r\n\r\n', 1)
            return response_body_raw.decode('utf-8')
        except ValueError:
            print(f"[HTTP Lỗi] Phản hồi từ server không hợp lệ: {response_raw}")
            return None

    except socket.error as e:
        print(f"[HTTP Lỗi] Không thể kết nối đến {host}:{port}. Lỗi: {e}")
        return None

# --- VAI TRÒ 1: P2P SERVER (Luồng 1) ---

def handle_peer_connection(conn, addr):
    """
    Xử lý kết nối P2P đến từ một peer khác (để nhận tin nhắn).
    """
    print(f"\n[P2P Server] Chấp nhận kết nối P2P từ {addr}")
    try:
        while True:
            data = conn.recv(1024)
            if not data:
                break
            
            # In tin nhắn nhận được với màu vàng
            print(f"\n\033[93m[Nhận từ P2P] {data.decode('utf-8')}\033[0m")
            # In lại dấu nhắc
            print(f"{MY_USERNAME}> ", end="", flush=True)

    except socket.error as e:
        print(f"\n[P2P Lỗi] Lỗi kết nối với {addr}: {e}")
    finally:
        print(f"\n[P2P Server] Đóng kết nối P2P từ {addr}")
        conn.close()

def p2p_server_thread(listen_port):
    """
    Luồng (thread) này chạy server P2P,
    liên tục lắng nghe các kết nối P2P đến.
    """
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        server.bind(('0.0.0.0', listen_port))
        server.listen(10)
        print(f"[P2P Server] Đang lắng nghe P2P trên cổng {listen_port}")
        
        while True:
            conn, addr = server.accept()
            # Tạo luồng mới cho mỗi peer kết nối đến
            threading.Thread(
                target=handle_peer_connection,
                args=(conn, addr),
                daemon=True
            ).start()
            
    except socket.error as e:
        print(f"[P2P Lỗi] Không thể bind P2P Server trên cổng {listen_port}. Lỗi: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        pass # Thoát khi người dùng nhấn Ctrl+C
    finally:
        server.close()

# --- VAI TRÒ 2: TRACKER CLIENT (Luồng 2) ---

def tracker_client_thread(p2p_port):
    """
    Luồng (thread) này chạy client,
    liên tục giao tiếp với Tracker Server.
    """
    global known_peers, MY_USERNAME
    
    # 1. Đăng ký (submit-info)
    print(f"[Tracker Client] Đang đăng ký '{MY_USERNAME}' với cổng P2P {p2p_port}...")
    body_dict = {"username": MY_USERNAME, "port": p2p_port}
    response_body = http_request(
        'POST', TRACKER_HOST, TRACKER_PORT, '/submit-info', body=json.dumps(body_dict)
    )
    
    if response_body:
        print("[Tracker Client] Đăng ký thành công!")
    else:
        print("[Tracker Client] Đăng ký thất bại. Thoát.")
        sys.exit(1)
    
    # 2. Lặp lại việc lấy danh sách (get-list)
    while True:
        try:
            get_list_body = http_request('GET', TRACKER_HOST, TRACKER_PORT, '/get-list')
            
            if get_list_body:
                try:
                    data = json.loads(get_list_body)
                    if data.get('status') == 'success':
                        with peer_lock:
                            known_peers = data.get('peers', {})
                        print(f"\n[Tracker Client] Lấy danh sách peer: {list(known_peers.keys())}")
                        print(f"{MY_USERNAME}> ", end="", flush=True)
                    else:
                        print(f"[Tracker Client] Lỗi khi lấy danh sách: {data.get('message')}")
                except json.JSONDecodeError:
                    print(f"[Tracker Client] Lỗi khi đọc danh sách peer: {get_list_body}")
            
            # Ngủ 10 giây trước khi lấy lại danh sách
            time.sleep(10) 
            
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"[Tracker Client] Lỗi: {e}")
            time.sleep(10)

# --- VAI TRÒ 3: P2P CLIENT (Broadcast - Luồng chính) ---

def broadcast_message(message_text):
    """
    Gửi tin nhắn P2P đến TẤT CẢ các peer đã biết.
    """
    global known_peers, MY_USERNAME
    full_message = f"{MY_USERNAME}: {message_text}"
    
    with peer_lock:
        # Sao chép dict để tránh lỗi "dictionary changed size during iteration"
        peers_to_broadcast = dict(known_peers)
    
    if not peers_to_broadcast:
        print("[Broadcast] Chưa có peer nào trong danh sách.")
        return

    print(f"[Broadcast] Đang gửi '{message_text}' đến {len(peers_to_broadcast)} peer(s)...")
    
    for username, info in peers_to_broadcast.items():
        # Không gửi cho chính mình
        if username == MY_USERNAME:
            continue
            
        peer_ip = info.get('ip')
        peer_port = info.get('port')
        
        if not peer_ip or not peer_port:
            continue
            
        # Mở kết nối P2P mới cho mỗi tin nhắn
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            # Đặt timeout ngắn (vd: 2 giây)
            s.settimeout(2.0)
            s.connect((peer_ip, peer_port))
            s.sendall(full_message.encode('utf-8'))
            s.close()
        except socket.error as e:
            print(f"\n[Broadcast Lỗi] Không thể gửi đến {username} ({peer_ip}:{peer_port}). Lỗi: {e}")
            print(f"{MY_USERNAME}> ", end="", flush=True)

# --- CHẠY CHƯƠNG TRÌNH ---

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="P2P Chat Client (Terminal)")
    parser.add_argument('--username', type=str, required=True, help="Username của bạn")
    parser.add_argument('--p2p-port', type=int, required=True, help="Cổng (port) P2P để bạn lắng nghe")
    
    try:
        args = parser.parse_args()
    except SystemExit:
        sys.exit(1) # Lỗi nếu gõ sai --username hoặc --p2p-port
        
    MY_USERNAME = args.username
    MY_P2P_PORT = args.p2p_port

    print(f"--- CHÀO MỪNG {MY_USERNAME} ĐẾN VỚI P2P CHAT ---")
    print(f"Tracker Server tại: {TRACKER_HOST}:{TRACKER_PORT}")

    try:
        # 1. Khởi chạy luồng P2P Server (để nhận tin nhắn)
        threading.Thread(
            target=p2p_server_thread, 
            args=(MY_P2P_PORT,), 
            daemon=True
        ).start()
        
        # 2. Khởi chạy luồng Tracker Client (để đăng ký và lấy danh sách)
        threading.Thread(
            target=tracker_client_thread, 
            args=(MY_P2P_PORT,), 
            daemon=True
        ).start()
        
        # 3. Luồng chính (Main thread) dùng để đọc input của người dùng
        time.sleep(2) # Chờ 2 giây để các luồng kia khởi động
        print("Gõ tin nhắn của bạn và nhấn Enter để broadcast.")
        
        while True:
            msg = input(f"{MY_USERNAME}> ")
            if msg:
                broadcast_message(msg)
                
    except KeyboardInterrupt:
        print("\n[Peer] Đang tắt chương trình... Tạm biệt!")
        sys.exit(0)