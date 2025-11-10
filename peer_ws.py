# -*- coding: utf-8 -*-
"""
peer_ws.py (Phiên bản v3 - Hybrid Peer Client - Đã sửa lỗi Threading)
"""
import socket
import threading
import json
import time
import argparse
import sys
import asyncio
import websockets

# === CẤU HÌNH ===
# Cổng của Tracker Server (start_sampleapp.py)
TRACKER_PORT = 8000
TRACKER_HOST = '127.0.0.1'
TRACKER_BASE = f"http://{TRACKER_HOST}:{TRACKER_PORT}"
DEFAULT_WEBSOCKET_PORT = 8765 # Cổng cho UI (chat.html)
HEARTBEAT_INTERVAL = 30 # Giây

# === BIẾN TOÀN CỤC ===
known_peers_cache = {} # Cache danh sách peer
peer_cache_lock = threading.Lock()
ui_websocket_connection = None
MY_USERNAME = "default_user"
MY_P2P_PORT = 0 # Sẽ được set khi chạy
message_queue = asyncio.Queue() # Dùng để P2P server gửi tin nhắn lên UI

# --- HÀM HTTP HELPER (Gọi Tracker) ---
def http_request(method, path, body_dict=None):
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.connect((TRACKER_HOST, TRACKER_PORT))
        
        body_bytes = b""
        if body_dict:
            body_bytes = json.dumps(body_dict).encode('utf-8')

        # Gửi request với Host header chính xác
        request_lines = [
            f"{method.upper()} {path} HTTP/1.1",
            f"Host: {TRACKER_HOST}:{TRACKER_PORT}", # Header quan trọng cho proxy
            "Connection: close",
            f"Content-Type: application/json",
            f"Content-Length: {len(body_bytes)}",
            "\r\n" # Dòng trống
        ]
        request_data = "\r\n".join(request_lines).encode('utf-8') + body_bytes
        s.sendall(request_data)
        
        response_raw = b""
        while True:
            chunk = s.recv(4096)
            if not chunk:
                break
            response_raw += chunk
        s.close()
        
        try:
            _, response_body_raw = response_raw.split(b'\r\n\r\n', 1)
            return json.loads(response_body_raw.decode('utf-8'))
        except (ValueError, json.JSONDecodeError) as e:
            print(f"[HTTP Lỗi] Đọc JSON thất bại: {e}. Body: {response_body_raw}")
            return {"ok": False, "error": "Invalid JSON response from tracker"}

    except socket.error as e:
        print(f"[HTTP Lỗi] Không thể kết nối Tracker. Lỗi: {e}")
        return {"ok": False, "error": str(e)}

# --- VAI TRÒ 1: P2P SERVER (Lắng nghe P2P) ---
def handle_peer_connection(conn, addr, main_loop):
    """
    Xử lý khi có một peer khác kết nối P2P đến mình.
    [SỬA LỖI]: Thêm tham số 'main_loop'
    """
    print(f"[P2P Server] Chấp nhận kết nối P2P từ {addr}")
    try:
        data = conn.recv(1024)
        if not data:
            return
        
        message_obj = json.loads(data.decode('utf-8'))
        
        # Đẩy tin nhắn P2P nhận được lên UI
        print(f"\033[93m[P2P Nhận] Tin nhắn từ {message_obj['from']} kênh {message_obj['channel']}\033[0m")
        
        # [SỬA LỖI BẮT ĐẦU]
        # Không dùng asyncio.run() từ thread.
        # Dùng 'run_coroutine_threadsafe' để gửi an toàn lên loop chính.
        message_to_send = {
            "type": "p2p_message",
            "channel": message_obj['channel'],
            "sender": message_obj['from'],
            "message": message_obj['message']
        }
        asyncio.run_coroutine_threadsafe(
            message_queue.put(message_to_send),
            main_loop
        )
        # [SỬA LỖI KẾT THÚC]

    except (socket.error, json.JSONDecodeError) as e:
        print(f"[P2P Lỗi] Lỗi kết nối với {addr}: {e}")
    finally:
        conn.close()

def p2p_server_thread(listen_port, main_loop):
    """
    [SỬA LỖI]: Thêm tham số 'main_loop'
    """
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        server.bind(('0.0.0.0', listen_port))
        server.listen(10)
        print(f"[P2P Server] Đang lắng nghe P2P trên cổng {listen_port}")
        
        while True:
            conn, addr = server.accept()
            threading.Thread(
                target=handle_peer_connection,
                args=(conn, addr, main_loop), # [SỬA LỖI]: Truyền 'main_loop'
                daemon=True
            ).start()
    except socket.error as e:
        print(f"[P2P Lỗi] Không thể bind P2P Server trên cổng {listen_port}. Lỗi: {e}")
        sys.exit(1)

# --- VAI TRÒ 2: TRACKER CLIENT (Heartbeat) ---
def heartbeat_thread():
    """
    Gửi "heartbeat" (API /login) đến Tracker định kỳ.
    """
    global MY_USERNAME, MY_P2P_PORT
    
    while MY_USERNAME == "default_user" or MY_P2P_PORT == 0:
        print("[Heartbeat] Đang chờ UI cung cấp username và P2P port...")
        time.sleep(1.0)
    
    print(f"[Heartbeat] Bắt đầu gửi heartbeat cho '{MY_USERNAME}' (P2P port: {MY_P2P_PORT})")
    
    while True:
        body_dict = {"username": MY_USERNAME, "port": MY_P2P_PORT}
        response = http_request('POST', '/login', body_dict=body_dict)
        
        if not response.get('ok'):
            print(f"[Heartbeat Lỗi] {response.get('error', 'Lỗi không xác định')}")
            
            # [SỬA LỖI BẮT ĐẦU]
            # Cần lấy loop chính để chạy 'asyncio.run' một cách an toàn
            # Tuy nhiên, đây là giải pháp 'tạm' vì nó vẫn tạo loop mới.
            # Giải pháp tốt hơn là truyền 'main_loop' vào đây
            # và cũng dùng 'run_coroutine_threadsafe'.
            # Tạm thời giữ nguyên để đơn giản hóa bản sửa lỗi P2P.
            try:
                main_loop = asyncio.get_running_loop()
                asyncio.run_coroutine_threadsafe(
                    message_queue.put({
                        "type": "system_log", 
                        "message": f"Lỗi Tracker: {response.get('error')}"
                    }),
                    main_loop
                )
            except RuntimeError:
                # Nếu không có loop nào đang chạy (trường hợp hiếm),
                # chúng ta dùng asyncio.run() như một giải pháp cuối cùng.
                asyncio.run(message_queue.put({
                    "type": "system_log", 
                    "message": f"Lỗi Tracker: {response.get('error')}"
                }))
            # [SỬA LỖI KẾT THÚC]
            
        else:
            print(f"[Heartbeat] Gửi heartbeat thành công.")
            
        time.sleep(HEARTBEAT_INTERVAL)

# --- VAI TRÒ 3: P2P CLIENT (Gửi tin P2P) ---
def send_to_peer(peer_ip, peer_port, payload_dict):
    """
    Hàm gửi P2P 1-1 có xử lý lỗi.
    """
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.connect((peer_ip, peer_port))
        s.sendall(json.dumps(payload_dict).encode('utf-8'))
        s.close()
        print(f"[P2P Gửi] Gửi P2P đến {peer_ip}:{peer_port} thành công.")
    except (socket.error, json.JSONDecodeError) as e:
        print(f"[P2P Gửi Lỗi] Không thể gửi đến {peer_ip}:{peer_port}. Lỗi: {e}")
        # [SỬA LỖI] Cần sửa tương tự như hàm heartbeat_thread
        try:
            main_loop = asyncio.get_running_loop()
            asyncio.run_coroutine_threadsafe(
                message_queue.put({
                    "type": "system_log", 
                    "message": f"Lỗi: Không thể gửi đến {peer_ip}:{peer_port}"
                }),
                main_loop
            )
        except RuntimeError:
            asyncio.run(message_queue.put({
                "type": "system_log", 
                "message": f"Lỗi: Không thể gửi đến {peer_ip}:{peer_port}"
            }))


def broadcast_to_channel(channel, message_text):
    """
    Lấy danh sách peer trong kênh từ Tracker, sau đó gửi P2P cho từng người.
    """
    global MY_USERNAME
    print(f"[Broadcast] Bắt đầu gửi '{message_text}' đến kênh {channel}")

    # 1. Lấy danh sách peer mới nhất
    response = http_request('GET', '/get-list')
    if not response.get('ok'):
        print("[Broadcast Lỗi] Không thể lấy danh sách peer.")
        return

    # 1. Lấy danh sách peer (Sửa: Lấy DICTIONARY, không phải list)
    all_peers_dict = response.get('peers', {}) # <-- Sửa default value thành {}
    
    # 2. Lọc ra peer trong kênh (Sửa: Lặp qua .items() của dictionary)
    peers_in_channel = []
    for uid, p_object in all_peers_dict.items():
        # uid là key (ví dụ: "svbk3")
        # p_object là value (ví dụ: {"ip":..., "port":...})
        
        # Kiểm tra kênh VÀ kiểm tra không phải là chính mình
        if channel in p_object.get('channels', []) and uid != MY_USERNAME:
            peers_in_channel.append(p_object) # Thêm object peer vào list
            
    if not peers_in_channel:
        print(f"[Broadcast] Kênh {channel} không có ai khác.")
        return

    print(f"[Broadcast] Kênh {channel} có {len(peers_in_channel)} peer(s). Bắt đầu gửi P2P...")

    # 3. Chuẩn bị payload
    payload = {
        "from": MY_USERNAME,
        "channel": channel,
        "message": message_text
    }

    # 4. Gửi P2P (có thể dùng thread pool nếu muốn nhanh hơn)
    for peer in peers_in_channel:
        send_to_peer(peer['ip'], peer['port'], payload)

# --- VAI TRÒ 4: WEBSOCKET SERVER (Cầu nối với UI) ---
async def send_messages_to_ui():
    """
    Task chạy nền, đẩy tin nhắn từ message_queue (P2P server) lên UI.
    """
    global ui_websocket_connection
    while True:
        try:
            message = await message_queue.get()
            if ui_websocket_connection:
                await ui_websocket_connection.send(json.dumps(message))
        except Exception as e:
            print(f"[WebSocket Lỗi] Lỗi khi gửi tin nhắn đến UI: {e}")

async def chat_handler(websocket):
    """
    Xử lý kết nối WebSocket từ UI (chat.html).
    """
    global ui_websocket_connection, MY_USERNAME, MY_P2P_PORT
    
    if ui_websocket_connection:
        print("[WebSocket] Đã từ chối UI, chỉ cho phép 1 kết nối.")
        await websocket.close(1013, "Chỉ cho phép 1 UI")
        return
        
    ui_websocket_connection = websocket
    print(f"[WebSocket] UI đã kết nối từ {websocket.remote_address}")

    try:
        async for message in websocket:
            data = json.loads(message)
            
            if data['type'] == 'init':
                MY_USERNAME = data['username'] 
                MY_P2P_PORT = data['p2p_port'] # UI gửi cổng P2P
                print(f"[WebSocket] UI đã đăng ký: {MY_USERNAME} (P2P port: {MY_P2P_PORT})")
                
            elif data['type'] == 'join_channel':
                channel = data['channel']
                print(f"[WebSocket] UI yêu cầu tham gia kênh {channel}")
                http_request('POST', '/join', {"username": MY_USERNAME, "channel": channel})
            
            elif data['type'] == 'send_message':
                channel = data['channel']
                message_text = data['message']
                print(f"[WebSocket] UI gửi tin nhắn đến kênh {channel}: {message_text}")
                # Chạy broadcast trong thread riêng để không block WebSocket
                threading.Thread(
                    target=broadcast_to_channel,
                    args=(channel, message_text),
                    daemon=True
                ).start()
                
    except websockets.exceptions.ConnectionClosed:
        print("[WebSocket] UI đã ngắt kết nối.")
    finally:
        ui_websocket_connection = None

# --- HÀM MAIN ---
async def main_async(p2p_port, ws_port):
    
    # [SỬA LỖI BẮT ĐẦU]
    # Lấy event loop chính của asyncio
    main_loop = asyncio.get_event_loop()
    # [SỬA LỖI KẾT THÚC]
    
    # 1. Khởi chạy P2P Server (luôn lắng nghe)
    threading.Thread(
        target=p2p_server_thread, 
        args=(p2p_port, main_loop,), # [SỬA LỖI]: Truyền 'main_loop'
        daemon=True
    ).start()
    
    # 2. Khởi chạy luồng Heartbeat (chỉ chạy sau khi UI init)
    threading.Thread(target=heartbeat_thread, daemon=True).start()
    
    # 3. Khởi chạy cầu nối message queue -> UI
    asyncio.create_task(send_messages_to_ui())

    # 4. Khởi chạy WebSocket Server (cho UI)
    print(f"[WebSocket Server] Đang khởi chạy trên cổng {ws_port}...")
    async with websockets.serve(chat_handler, "localhost", ws_port):
        await asyncio.Future()  # Chạy mãi mãi

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Peer-to-Peer Chat Backend (Hybrid)")
    parser.add_argument('--p2p-port', type=int, required=True, help="Cổng (port) P2P để bạn lắng nghe")
    parser.add_argument('--ws-port', type=int, default=DEFAULT_WEBSOCKET_PORT, help="Cổng WebSocket (cho UI) để lắng nghe")
    
    try:
        args = parser.parse_args()
    except SystemExit:
        sys.exit(1)
        
    MY_P2P_PORT = args.p2p_port # Set cổng P2P toàn cục (cho heartbeat)
    MY_WS_PORT = args.ws_port

    print(f"--- P2P CHAT BACKEND (Hybrid v3) ---")
    print(f"Tracker Server tại: {TRACKER_BASE}")

    try:
        asyncio.run(main_async(MY_P2P_PORT, MY_WS_PORT))
    except KeyboardInterrupt:
        print("\n[Peer WS] Đang tắt chương trình... Tạm biệt!")
        sys.exit(0)