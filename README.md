# Hướng dẫn Vận hành Hệ thống Chat Hybrid P2P (CO3094)

## 1. 🏛️ Kiến trúc Hệ thống

Hệ thống áp dụng kiến trúc **Hybrid**: phần **đăng ký/khám phá (discovery)** được xử lý qua **Server/Tracker**, còn **dữ liệu chat** đi **trực tiếp P2P** giữa các peer.

### Thành phần chính

- **Proxy Server** (`start_proxy.py`): Cổng vào duy nhất tại **8080**. Đọc `config/proxy.conf` và **chuyển tiếp tất cả request** đến Backend/Tracker.
- **Backend / Tracker (All‑in‑One)** (`start_sampleapp.py`): Server tại **8000**.
  - **Task 1:** Phục vụ UI, xử lý đăng ký/đăng nhập (cookie) thông qua `httpadapter.py`.
  - **Task 2:** Cung cấp REST API cho P2P discovery (`/submit-info`, `/get-list`, `/join`, …).
- **Peer Backend** (`peer_ws.py`): Tiến trình chạy ở máy người dùng; lắng nghe **TCP P2P**, gửi **heartbeat** lên Tracker, giao tiếp UI qua **WebSocket**.
- **Giao diện người dùng (UI)**:
  - `register.html`, `login.html` (Task 1)
  - `index.html` (trang welcome, được bảo vệ)
  - `port.html` (sảnh chọn cổng, được bảo vệ)
  - `chat.html` + `chat.js` (Task 2)

### Cổng mặc định

- **Proxy**: `8080`
- **Backend**: `9000` (Theo đề bài, không dùng trong thiết kế này)
- **Tracker**: `8000` (Server All-in-One)
- **Peers (ví dụ)**:
  - User 1: WS `8765`, P2P `9001`
  - User 2: WS `8766`, P2P `9002`

---

## 2. 🚀 Khởi chạy (Yêu cầu: 3+ Terminal)

### 💻 Terminal A — Backend / Tracker (Task 1 & 2)

Chạy server all‑in‑one.

```bash
python start_sampleapp.py --server-port 8000
```

_Kỳ vọng:_ Log khởi chạy Tracker & GC nền.

### 💻 Terminal B — Proxy

```bash
python start_proxy.py --server-port 8080
```

_Kỳ vọng:_ Log khởi chạy Proxy. Đảm bảo `config/proxy.conf` đã cấu hình:

```conf
# Chuyển tiếp tất cả request từ 8080 đến server 8000
host "127.0.0.1:8080" {
    proxy_pass http://127.0.0.1:8000;
}
```

### 💻 Terminal C, D, ... — Peers (mỗi người dùng 1 terminal)

```bash
# Terminal C (User 1)
python peer_ws.py --p2p-port 9001 --ws-port 8765

# Terminal D (User 2)
python peer_ws.py --p2p-port 9002 --ws-port 8766
```

_Kỳ vọng:_ Log “P2P Server đang lắng nghe…” và “WebSocket Server đang khởi chạy…”.

---

## 3. 🧪 Luồng Demo & Kiểm thử

### 3.1. Task 1 — HTTP Server & Cookie Session

**Mục tiêu:** Đăng ký, đăng nhập và kiểm tra bảo vệ trang bằng cookie.

1. **Đăng ký**

   - Truy cập: `http://127.0.0.1:8080/register.html`
   - Nhập tài khoản (ví dụ) **wuannn / 123** → Submit.
   - _Kết quả:_ Thông báo thành công, chuyển sang `login.html`. File `db/users.json` được tạo/cập nhật.

2. **Đăng nhập (Web)**

   - Tại `login.html`, nhập **wuannn / 123** → Submit.
   - _Kết quả:_ Server trả **302 Found**, set cookie (`auth=true`, `username=...`) và chuyển hướng tới `index.html` (trang Welcome).

3. **Kiểm tra bảo vệ (Access Control)**

   - Mở **cửa sổ ẩn danh** (không có cookie).
   - Truy cập `http://127.0.0.1:8080/port.html` → **bị chuyển hướng** về `login.html`.
   - Truy cập `http://127.0.0.1:8080/chat.html` → **bị chuyển hướng** về `login.html`.
   - _Kết luận:_ Task 1B (bảo vệ trang) hoạt động.

4. **Đăng xuất**

   - Nhấp “Đăng xuất” ở `port.html`/`chat.html`.
   - _Kết quả:_ Về `login.html`. Tải lại `port.html` sẽ bị chặn.

### 3.2. Task 2 — Hybrid P2P Chat

**Mục tiêu:** Peer discovery, quản lý kênh, và gửi tin nhắn P2P trực tiếp.

1. **Vào sảnh (User 1: wuannn)**

   - Từ `index.html` → `port.html`. Nhập **WS=8765**, **P2P=9001** (khớp Terminal C) → _Vào Chat_.
   - _Kỳ vọng:_ Chuyển sang `chat.html`. Server nhận heartbeat (`Nhận heartbeat P2P...`).

2. **Vào sảnh (User 2: svbk1)**

   - Ở **cửa sổ ẩn danh**: Đăng ký/đăng nhập **svbk1 / 123**.
   - `port.html` nhập **WS=8766**, **P2P=9002** (khớp Terminal D) → _Vào Chat_.

3. **Peer Discovery (Online Users)**

   - Chờ ~5 giây. Cả hai phía đều thấy **wuannn** & **svbk1** trong danh sách “Online Users”.

4. **Channel Discovery & Join**

   - `wuannn` gõ `kenh-test` vào ô “Tên Kênh” và bấm **Tham Gia Kênh**.
   - `svbk1` chờ ~5 giây, thấy kênh đó xuất hiện (màu đỏ 🔴). Bấm vào để **tham gia**.

5. **P2P trực tiếp**

   - `wuannn` gửi “Hello” trong kênh `kenh-test`.
   - _Kết quả:_ Tin xuất hiện ngay trên giao diện `svbk1`. (Dữ liệu đi **TCP trực tiếp** giữa port 9001 ↔ 9002; server không mang nội dung.)

---

## 4. 📁 Cấu trúc tệp chính

```
.
├── config/
│   └── proxy.conf          # Cấu hình cho Proxy
├── daemon/
│   ├── weaprous.py         # Core WeApRous
│   ├── httpadapter.py      # HTTP adapter, cookie (Task 1)
│   ├── request.py
│   ├── response.py
│   └── utils.py
├── db/
│   └── users.json          # (tự tạo) CSDL user
├── static/
│   ├── css/
│   │   └── styles.css
│   ├── images/
│   │   └── welcome.png
│   └── js/
│       ├── chat.js
│       └── register.js
├── www/
│   ├── index.html          # Welcome (được bảo vệ)
│   ├── port.html           # Sảnh chọn cổng (được bảo vệ)
│   ├── login.html          # Đăng nhập (công khai)
│   ├── register.html       # Đăng ký (công khai)
│   └── chat.html           # Chat (được bảo vệ)
├── start_proxy.py          # Proxy (8080)
├── start_sampleapp.py      # Backend/Tracker (8000)
├── peer_ws.py              # Peer P2P (client)
└── README.md
```

> Lưu ý: `start_proxy.py` mặc định đọc `config/proxy.conf`.

---

## 5. 🔌 API Tham chiếu (Tracker — Task 2)

Các API do server 8000 cung cấp; được gọi bởi `peer_ws.py` / `chat.js`.

| Method | Path                | Request (JSON)                   | Response (JSON)                  |
| -----: | ------------------- | -------------------------------- | -------------------------------- |
|   POST | `/submit-info`      | `{"username","port","channels"}` | `{"ok":true,"peer":{...}}`       |
|    GET | `/get-list`         | —                                | `{"ok":true,"peers":{id:{...}}}` |
|   POST | `/join`             | `{"username":"alice", ...}`      | `{"ok":true,"channels":[...]}`   |
|    GET | `/get-all-channels` | —                                | `{"ok":true,"channels":[...]}`   |
|   POST | `/connect-peer`     | `{"to":"bob"}`                   | `{"ok":true,"peer":{...}}`       |
|   POST | `/broadcast-peer`   | `{"from":"alice", ...}`          | `{"ok":true,"peers":[{...}]}`    |
|   POST | `/send-peer`        | `{"to":"bob", ...}`              | `{"ok":true,"peer":{...}}`       |

**Web (Task 1)**

- `POST /register` — Tạo tài khoản trong `db/users.json`.
- `POST /login.html` — **Web Login** (nhận `form-urlencoded`, set cookie + 302).
- `POST /login` — **P2P Heartbeat** (nhận `JSON`), **không xung đột** với Web Login.
- `GET /logout` — Xoá cookie, chuyển về `login.html`.

---

## 6. ⚙️ Kiểm thử nhanh (cURL)

Các lệnh mô phỏng request đi qua proxy `8080`:

```bash
# Đăng nhập Web (Task 1): trả 302 Found + Set-Cookie
curl -i -d "username=wuannn&password=123" http://127.0.0.1:8080/login.html

# Peer Heartbeat (Task 2)
curl -H "Content-Type: application/json"      -d '{"username":"wuannn","port":9001,"channels":["general"]}'      http://127.0.0.1:8080/login

# Lấy danh sách Peer (Task 2)
curl http://127.0.0.1:8080/get-list
```

---

## 7. ✅ Mapping Rubric (Đối chiếu Tiêu chí chấm)

- **Client‑server programming**: `start_sampleapp.py` + `httpadapter.py`
- **REST protocol design**: Đủ endpoint (`/submit-info`, `/get-list`, `/join`, …)
- **Concurrency**: Tracker có `peer_lock` + GC nền; Proxy xử lý song song socket
- **Error handling**: 401/404/302 (Web), JSON `{ok:false,error}` (Tracker), 404/502 (Proxy)
- **Channel management**: `/join`, `/get-all-channels` (+ UI không sửa/xoá tin; có thông báo)

---

## 8. 🛠️ Troubleshooting (Gỡ lỗi)

- **Proxy 404/502**: Đảm bảo `start_sampleapp.py` (8000) đã chạy _trước_ khi bật proxy.
- **Không vào được `port.html` / `chat.html`**: Bị redirect về `login.html` là **đúng** (phải đăng nhập để lấy cookie).
- **Peer không lên danh sách**: Xem log Tracker (Terminal A) có “Nhận heartbeat P2P thành công…” không (nếu không, kiểm tra `peer_ws.py`).
- **Lệch cổng**: Các cổng ở `port.html` (WS/P2P) phải **khớp** với tham số khi chạy `peer_ws.py`.
- **User/Kênh cũ vẫn hiển thị**: Đây là **hành vi đúng**. Peer (`peer_ws.py`) và Kênh (`global_channels`) tồn tại trong bộ nhớ (RAM) của server/peer. Cần **Tắt (Ctrl+C)** các tiến trình `peer_ws.py` (C, D, ...) và **Khởi động lại (Ctrl+C)** server `start_sampleapp.py` (A) để reset hoàn toàn.

---

## 9. 📜 Ghi chú

- Mật khẩu đang lưu **plain‑text** trong `db/users.json` (phù hợp cho mục đích lab).
- Các endpoint `broadcast/send` ở Tracker chỉ **trả địa chỉ/danh sách**; việc gửi tin nhắn do **peer thực hiện P2P** (server không mang payload).
