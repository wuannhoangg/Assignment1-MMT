# Hướng dẫn Vận hành Hệ thống Chat Hybrid P2P (CO3094)

*Tài liệu này mô tả chi tiết các bước để khởi chạy và kiểm thử toàn bộ hệ thống đồ án, bao gồm **Task 1 (HTTP Server & Cookie)**, **Task 2 (Hybrid P2P Chat)**, và phần **Put it Together (Tích hợp qua Proxy)**.*

---

## 1. 🏛️ Kiến trúc Hệ thống (Hybrid P2P)
Hệ thống áp dụng kiến trúc **Hybrid**: đăng ký/khám phá qua **Server/Tracker**, còn dữ liệu chat đi **trực tiếp P2P** giữa các peer.

**Thành phần chính**
- **Proxy Server** (`start_proxy.py`) — *cổng vào duy nhất* tại **8080**, đọc `config/proxy.conf` và chuyển tiếp đến Backend (Task 1) hoặc Tracker (Task 2).
- **Backend (Web + WeApRous)** (`start_backend.py` + `httpadapter.py` + `weaprous.py`) — phục vụ UI, xử lý đăng ký/đăng nhập (cookie) và móc nối webapp.
- **Hybrid Server / Tracker** (`start_sampleapp.py`) — quản lý danh sách peer/kênh, cung cấp REST API cho P2P discovery.
- **Peer Backend** (`peer_ws.py`) — tiến trình người dùng: lắng nghe TCP P2P, gửi **heartbeat** lên Tracker, giao tiếp giao diện qua **WebSocket**.
- **Giao diện người dùng (UI)**: `register.html`, `login.html`, `index.html`, `chat.html` + `chat.js`.

> Xem sơ đồ chi tiết: **[hybrid_chat_architecture.html](hybrid_chat_architecture.html)** (Mermaid).

**Cổng mặc định**
- Proxy **8080** → định tuyến Host header:  
  `backend.task1.local → 127.0.0.1:9000`, `tracker.task2.local → 127.0.0.1:8000`
- Backend **9000** (Task 1, phục vụ UI)
- Tracker **8000** (Task 2, REST)
- Peers (ví dụ): WS **8765/8766**, P2P **9001/9002**

---

## 2. 🚀 Khởi chạy (4+ Terminal)

### 💻 Terminal A — Tracker (Task 2)
```bash
python3 start_sampleapp.py --server-ip 0.0.0.0 --server-port 8000
```
*Kỳ vọng:* Log khởi chạy Tracker & GC nền.

### 💻 Terminal B — Backend (Task 1 / WeApRous)
```bash
python3 start_backend.py --server-ip 0.0.0.0 --server-port 9000
```

### 💻 Terminal C — Proxy (Put it Together)
```bash
python3 start_proxy.py  # listen 8080, đọc config/proxy.conf
```
> `config/proxy.conf` nên có:
> ```conf
> host backend.task1.local { proxy_pass 127.0.0.1:9000; }
> host tracker.task2.local { proxy_pass 127.0.0.1:8000; }
> # tuỳ chọn:
> host 127.0.0.1:8080 { proxy_pass 127.0.0.1:8000; }
> ```

### 💻 Terminal D/E — Peers (mỗi người một tiến trình)
```bash
python3 peer_ws.py --p2p-port 9001 --ws-port 8765
python3 peer_ws.py --p2p-port 9002 --ws-port 8766
```
*Kỳ vọng:* Log “P2P lắng nghe …”, “WebSocket server …”.

---

## 3. 🧪 Luồng Demo & Kiểm thử

### 3.1. Task 1 — HTTP Server & Cookie Session
**Mục tiêu:** Đăng ký/Đăng nhập & bảo vệ trang bằng cookie.

1) **Đăng ký**
- Truy cập: `http://127.0.0.1:8080/register.html` (Host tự khớp `backend.task1.local` qua proxy).
- Nhập tài khoản (ví dụ) **wuann / 123456** → Submit.  
- *Kết quả:* Thông báo thành công, chuyển sang `login.html`. `users.json` được tạo/cập nhật.

2) **Đăng nhập (Web)**
- Tại `login.html`, nhập **wuann / 123456** → Submit.  
- *Kết quả:* Server trả **302** set cookie (`auth=true`, `username=...`) và chuyển tới `index.html`.

### 3.2. Put it Together — Cookie bảo vệ Task 2
- Mở **cửa sổ ẩn danh** (không cookie).  
- Truy cập thẳng `http://127.0.0.1:8080/chat.html` → **bị chuyển hướng** về `login.html`.  
- *Kết luận:* Tích hợp bảo vệ hợp lệ.

### 3.3. Task 2 — Hybrid P2P Chat (Discovery, Channel, Direct)
**Mục tiêu:** Peer discovery, channel listing/join, gửi P2P trực tiếp.

1) **Vào phòng chat (User 1: wuann)**
- Ở `index.html`, nhập **WS=8765**, **P2P=9001**, bấm *Vào Chat*.  
- *Kỳ vọng:* WebSocket kết nối tới `peer_ws.py`, Tracker nhận heartbeat.

2) **Vào phòng chat (User 2: hoang)**
- Dùng **cửa sổ ẩn danh**: Đăng ký/đăng nhập với **hoang / 123**.  
- Ở `index.html`, nhập **WS=8766**, **P2P=9002**, bấm *Vào Chat*.

3) **Peer Discovery (Online Users)**
- Chờ 5s (tần suất cập nhật). Cả hai phía đều thấy **wuann** & **hoang** trong danh sách online.

4) **Channel Discovery & Join**
- `wuann` **/join** kênh **kenh-test**.  
- `hoang` thấy kênh mới (màu nhạt), bấm để **tham gia** → chuyển màu “đang active”.

5) **P2P trực tiếp**
- `wuann` gửi “Hello Hoang” trong kênh `kenh-test`.  
- *Kết quả:* Tin xuất hiện ngay trên giao diện `hoang`. (Dữ liệu đi **trực tiếp TCP** giữa peers.)

---

## 4. 📁 Cấu trúc tệp chính (repo hiện tại)

```
start_proxy.py
start_backend.py
start_sampleapp.py
peer_ws.py
httpadapter.py
weaprous.py
request.py / response.py / utils.py / dictionary.py
register.html / login.html / index.html / chat.html
register.js   / chat.js
proxy.conf            # nếu dùng ngoài thư mục config/, đảm bảo start_proxy.py đọc đúng đường dẫn
hybrid_chat_architecture.html
README.md
```

> Lưu ý: `start_proxy.py` mặc định đọc `config/proxy.conf`. Nếu để `proxy.conf` ở root, hãy sửa đường dẫn trong code hoặc tạo thư mục `config/`.

---

## 5. 🔌 API Tham chiếu (Tracker — Task 2)

| Method | Path               | Request (JSON)                             | Response (JSON)                                    |
|-------:|--------------------|--------------------------------------------|----------------------------------------------------|
| POST   | `/submit-info`     | `{"username","port","channels":[]}`        | `{"ok":true,"peer":{...}}`                         |
| GET    | `/get-list`        | —                                          | `{"ok":true,"peers":{id:{ip,port,channels,...}}}`  |
| POST   | `/add-list`        | `{"channels":["general","kenhmoi"]}`       | `{"ok":true,"channels":[...]}`                     |
| POST   | `/connect-peer`    | `{"to":"bob"}`                             | `{"ok":true,"peer":{"id","ip","port"}}`            |
| POST   | `/broadcast-peer`  | `{"from":"alice","channel":"general"}`     | `{"ok":true,"fanout":N,"peers":[{ip,port},...]}`   |
| POST   | `/send-peer`       | `{"from":"alice","to":"bob","message":"..."}` | `{"ok":true,"peer":{"ip","port"}}`             |
| POST   | `/join`            | `{"id":"alice","channel":"general"}`       | `{"ok":true,"channels":[...]}`                     |
| GET    | `/get-all-channels`| —                                          | `{"ok":true,"channels":[...]}`                     |

**Web (Task 1)**
- `POST /register` → tạo tài khoản trong `users.json`.
- `POST /login` **hoặc** `/login.html` → nếu body có `username` & `password` thì xử lý **Web Login** (set cookie + 302).  
  (JSON P2P gửi `/login` **không bị** intercept vì không có cặp field trên.)

---

## 6. ⚙️ Kiểm thử nhanh (cURL)

```bash
# Register (qua proxy tới backend)
curl -H 'Host: backend.task1.local'      -d 'username=alice&password=pass'      http://127.0.0.1:8080/register

# Web login
curl -i -H 'Host: backend.task1.local'      -d 'username=alice&password=pass'      http://127.0.0.1:8080/login

# Peer register / heartbeat
curl -H 'Host: tracker.task2.local' -H 'Content-Type: application/json'      -d '{"username":"alice","port":9001,"channels":["general"]}'      http://127.0.0.1:8080/submit-info

# Get peers
curl -H 'Host: tracker.task2.local' http://127.0.0.1:8080/get-list

# Connect to one peer
curl -H 'Host: tracker.task2.local' -H 'Content-Type: application/json'      -d '{"to":"alice"}' http://127.0.0.1:8080/connect-peer

# Broadcast fanout set
curl -H 'Host: tracker.task2.local' -H 'Content-Type: application/json'      -d '{"from":"bob","channel":"general"}'      http://127.0.0.1:8080/broadcast-peer

# Direct send (server returns target address)
curl -H 'Host: tracker.task2.local' -H 'Content-Type: application/json'      -d '{"from":"bob","to":"alice","message":"hi"}'      http://127.0.0.1:8080/send-peer
```

---

## 7. ✅ Mapping Rubric (đối chiếu tiêu chí chấm)
- **Client‑server programming** → `start_backend.py` + `httpadapter.py` + `weaprous.py`
- **REST protocol design** → đủ endpoint: `/login`, `/submit-info`, `/add-list`, `/get-list`, `/connect-peer`, `/broadcast-peer`, `/send-peer`
- **Concurrency** → Backend thread per-connection; Tracker có lock + GC; Proxy xử lý song song socket
- **Error handling** → 401/404/302 (web), JSON `{ok:false,error,code}` (tracker), 404/502 (proxy)
- **Channel management** → join/list kênh, message bất biến, thông báo kênh

---

## 8. 🛠️ Troubleshooting
- **Proxy 404**: đảm bảo `Host` trùng block trong `proxy.conf`.
- **Không vào chat**: chưa login → bị redirect về `/login.html` (đúng chức năng).
- **Peer không lên danh sách**: gọi `/submit-info` (heartbeat) hoặc kiểm tra **TTL=90s**.
- **Lệch cổng**: đảm bảo `ws_port`/`p2p_port` trong URL trùng với tham số lúc chạy `peer_ws.py`.
- **Đọc `proxy.conf`**: mặc định `start_proxy.py` đọc `config/proxy.conf`; nếu để file ở root, chỉnh lại đường dẫn.

---

## 9. 📜 Ghi chú
- Mật khẩu đang lưu **plain-text** trong `users.json` (đủ cho lab). Có thể mở rộng dùng hashing (bcrypt) nếu cần.
- Các endpoint **broadcast/send** ở Tracker chỉ **trả danh sách/địa chỉ** — bản thân **gửi** do peer thực hiện (P2P).

