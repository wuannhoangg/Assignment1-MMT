# httpadapter.py (V11 - HOAN CHINH)
from .request import Request
from .response import Response
from .dictionary import CaseInsensitiveDict
import json
import os
import threading

# --- CAU HINH DATABASE (Task 1) ---
USER_DB_FILE = 'db/users.json'
user_db_lock = threading.Lock()

def load_user_db():
    with user_db_lock:
        if not os.path.exists(USER_DB_FILE):
            return {}
        try:
            with open(USER_DB_FILE, 'r') as f:
                return json.load(f)
        except json.JSONDecodeError:
            return {}
# --- KET THUC CAU HINH DB ---

class HttpAdapter:
    
    def __init__(self, ip, port, conn, connaddr, routes):
        self.ip = ip
        self.port = port
        self.conn = conn
        self.connaddr = connaddr
        self.routes = routes
        self.request = Request()
        self.response = Response()

    def handle_client(self, conn, addr, routes):
        self.conn = conn        
        self.connaddr = addr
        req = self.request
        resp = self.response

        # Sửa lỗi: Đọc msg bằng Tiếng Việt (utf-8)
        try:
            msg = conn.recv(1024).decode('utf-8')
        except UnicodeDecodeError:
            msg = conn.recv(1024).decode('latin-1', errors='ignore')
            
        if not msg: 
            conn.close()
            return
        
        req.prepare(msg, routes)

        # --- PATCH (FIX-JSON-BODY) ---
        # Patch de sua loi weaprous.request khong tu dong nap JSON body
        # cho cac request tu peer_ws.py
        if req.method == 'POST' and req.path == '/login' and 'application/json' in msg:
            print("[HttpAdapter] Phat hien POST /login (P2P) voi JSON, nap body thu cong.")
            try:
                # msg la toan bo request (header + body)
                _, body_part = msg.split('\r\n\r\n', 1)
                if body_part:
                    req.body = body_part # Nap body bi thieu vao request
            except ValueError:
                print("[HttpAdapter] Loi: khong the tach body cho /login")
                pass # Khong co body (khong co \r\n\r\n), bo qua

        if not req.method:
            conn.close()
            return
        
        response = b""

        # --- LOGIC V11: KET HOP (V-Patch + V10) ---

        # UU TIEN 1: Xu ly API P2P (Task 2) & API Web (/register)
        if req.hook:
            print(f"[HttpAdapter] Uu tien API: {req.method} {req.path}")
            
            client_ip = addr[0]
            hook_headers = {'X-Real-IP': client_ip}
            
            try:
                # Goi ham API (vi du: register, get-list, submit-info)
                result_dict = req.hook(headers=hook_headers, body=req.body)
            except Exception as e:
                print(f"[HttpAdapter] Loi API hook: {e}")
                result_dict = {"ok": False, "error": "Internal Server Error", "code": 500}

            response_body = json.dumps(result_dict).encode('utf-8')

            # Tra ve JSON
            response = (
                b"HTTP/1.1 200 OK\r\n"
                b"Content-Type: application/json\r\n"
                b"Content-Length: " + str(len(response_body)).encode() + b"\r\n"
                b"Connection: close\r\n"
                b"Access-Control-Allow-Origin: *\r\n" # Cho phep JS tu register.html goi
                b"Access-Control-Allow-Headers: Content-Type\r\n"
                b"Access-Control-Allow-Methods: POST, GET, OPTIONS\r\n\r\n"
            ) + response_body

            conn.sendall(response)
            conn.close()
            return
        
        # UU TIEN 2: Xu ly OPTIONS (cho phep CORS)
        # (Can thiet cho API /register tu register.html)
        if req.method == 'OPTIONS':
            print(f"[HttpAdapter] Xu ly OPTIONS (CORS) cho {req.path}")
            response = (
                b"HTTP/1.1 204 No Content\r\n"
                b"Connection: close\r\n"
                b"Access-Control-Allow-Origin: *\r\n"
                b"Access-Control-Allow-Headers: Content-Type\r\n"
                b"Access-Control-Allow-Methods: POST, GET, OPTIONS\r\n\r\n"
            )
            conn.sendall(response)
            conn.close()
            return

        # UU TIEN 3: Xu ly Login WEB (Task 1)
        # (Su dung dieu kien IF cua V-Patch de tranh xung dot)
        if req.method == 'POST' and req.path in ('/login','/login.html') and req.body_params and 'username' in req.body_params and 'password' in req.body_params:
            print("[HttpAdapter] Xu ly Login WEB")
            username = req.body_params.get('username')
            password = req.body_params.get('password')
            
            db = load_user_db()
            
            # Xac thuc tu users.json (Logic V10)
            if username in db and db[username] == password:
                print(f"[HttpAdapter] Login WEB thanh cong: {username}")
                
                # Logic V10: Gui 302 Redirect voi 2 cookies
                cookie_1 = f'auth=true; HttpOnly; Path=/; Max-Age=3600'
                cookie_2 = f'username={username}; Path=/; Max-Age=3600'
                
                response_body = b"<html><body><h1>302 Found</h1><p>Redirecting to <a href='/index.html'>index.html</a>.</p></body></html>"
                
                response_headers = [
                    "HTTP/1.1 302 Found",
                    "Location: /index.html", # Chuyen huong den Sanh cho
                    f"Set-Cookie: {cookie_1}", # Cookie 1 (Ve)
                    f"Set-Cookie: {cookie_2}", # Cookie 2 (The ten)
                    "Connection: close",
                    f"Content-Length: {len(response_body)}"
                ]
                
                response = ("\r\n".join(response_headers) + "\r\n\r\n").encode('utf-8') + response_body
                
                conn.sendall(response)
                conn.close()
                return
                
            else:
                print(f"[HttpAdapter] Login WEB that bai: {username}")
                # Tra ve 401 (Logic V10)
                response_body = b"<html><body><h1>401 Unauthorized</h1><p>Invalid username or password. <a href='/login.html'>Try again</a> or <a href='/register.html'>Register</a>.</p></body></html>"
                response = (
                    b"HTTP/1.1 401 Unauthorized\r\n"
                    b"Content-Type: text/html\r\n"
                    b"Content-Length: " + str(len(response_body)).encode() + b"\r\n"
                    b"Connection: close\r\n\r\n"
                ) + response_body
                conn.sendall(response)
                conn.close()
                return

        # UU TIEN 4: Xu ly GET (Bao ve trang - Logic V10)
        if req.method == 'GET':
            # Trang CONG KHAI
            if req.path == '/login.html' or \
               req.path == '/register.html' or \
               req.path.startswith('/static/') or \
               req.path == '/favicon.ico':
                pass # Cho phep
            
            # Trang DUOC BAO VE
            elif req.path == '/index.html' or \
                 req.path == '/' or \
                 req.path == '/chat.html' or \
                 req.path == '/port.html':
                
                if req.cookies.get('auth') == 'true':
                    print(f"[HttpAdapter] Da xac thuc. Cho phep truy cap {req.path}")
                    pass # Cho phep
                else:
                    print(f"[HttpAdapter] Chua xac thuc. Chuyen huong ve login.")
                    response_body = b"<html><body><h1>302 Found</h1><p>Redirecting to <a href='/login.html'>login.html</a>.</p></body></html>"
                    response = (
                        b"HTTP/1.1 302 Found\r\n"
                        b"Location: /login.html\r\n"
                        b"Connection: close\r\n\r\n"
                    ) + response_body
                    conn.sendall(response)
                    conn.close()
                    return
                
                # --- THÊM LOGIC LOGOUT ---
            elif req.path == '/logout':
                print("[HttpAdapter] Xu ly Logout WEB")
                
                # Tạo cookie 'auth' và 'username' nhưng với Max-Age=0 (hết hạn ngay lập tức)
                cookie_1 = f'auth=; HttpOnly; Path=/; Max-Age=0'
                cookie_2 = f'username=; Path=/; Max-Age=0'
                
                # Chuyển hướng người dùng về trang login
                response_body = b"<html><body>Redirecting to login...</body></html>"
                response_headers = [
                    "HTTP/1.1 302 Found",
                    "Location: /login.html",
                    f"Set-Cookie: {cookie_1}", # Ghi đè cookie auth
                    f"Set-Cookie: {cookie_2}", # Ghi đè cookie username
                    "Connection: close"
                ]
                response = ("\r\n".join(response_headers) + "\r\n\r\n").encode('utf-8') + response_body
                conn.sendall(response)
                conn.close()
                return
            # --- KẾT THÚC LOGIC LOGOUT ---
            
        # Build response (Cho cac trang GET hop le)
        response = resp.build_response(req) 
        conn.sendall(response)
        conn.close()

    @property
    def extract_cookies(self, req, resp):
        pass

    def build_response(self, req, resp):
        return resp.build_response(req)