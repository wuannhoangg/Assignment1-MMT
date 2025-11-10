// static/js/chat.js (V9 - Đánh dấu kênh đã tham gia)
document.addEventListener("DOMContentLoaded", () => {
    // Biến toàn cục
    let MY_USERNAME = "";
    let CURRENT_CHANNEL = "general";
    let WS_PORT = 8765, P2P_PORT = 9001;
    let socket;
    
    // (MỚI) Nguồn chân lý (Source of Truth)
    const messageCache = {}; 
    let myJoinedChannels = new Set(["general"]); // Bắt đầu với 'general'
    let globalChannelsList = ["general"]; // Cache danh sách kênh toàn cục

    // DOM Elements (Giữ nguyên)
    const channelList = document.getElementById("channel-list");
    const chatBox = document.getElementById("chat-box");
    const chatForm = document.getElementById("chat-form");
    const messageInput = document.getElementById("message-input");
    const channelNameTitle = document.getElementById("current-channel-name");
    const joinChannelForm = document.getElementById("join-channel-form");
    const joinChannelInput = document.getElementById("join-channel-input");
    const statusLight = document.getElementById("status-light");
    const statusText = document.getElementById("status-text");
    const userList = document.getElementById("user-list");

    // --- HELPER: ĐỌC COOKIE (Giữ nguyên) ---
    function getCookie(name) {
        const value = `; ${document.cookie}`;
        const parts = value.split(`; ${name}=`);
        if (parts.length === 2) return parts.pop().split(';').shift();
    }

    // --- HÀM KHỞI CHẠY (Giữ nguyên) ---
    function init() {
        MY_USERNAME = getCookie("username");
        if (!MY_USERNAME) {
            alert("Lỗi xác thực. Không tìm thấy username cookie.");
            window.location.href = "/login.html"; 
            return;
        }
        try {
            const urlParams = new URLSearchParams(window.location.search);
            WS_PORT = urlParams.get('ws_port') || 8765;
            P2P_PORT = urlParams.get('p2p_port') || 9001;
        } catch (e) { /* Dùng mặc định */ }

        connectWebSocket();
        
        // (Giữ nguyên) Lấy danh sách kênh và user, 
        // và tự động cập nhật mỗi 5 giây
        fetchAllChannels();
        fetchUserList();
        setInterval(fetchUserList, 5000);
        setInterval(fetchAllChannels, 5000); 

        chatForm.addEventListener("submit", handleSendMessage);
        joinChannelForm.addEventListener("submit", handleJoinChannel);
    }

    // --- (MỚI) NÂNG CẤP HÀM LẤY USER LIST ---
    async function fetchUserList() {
        try {
            const response = await fetch("/get-list", { method: 'GET' });
            if (!response.ok) return;
            const data = await response.json();
            if (!data.ok || !data.peers) return;

            userList.innerHTML = ''; 
            
            // --- (MỚI) Lấy danh sách kênh CỦA BẠN ---
            let foundMe = false;
            // --- (KẾT THÚC MỚI) ---

            Object.entries(data.peers).forEach(([peerUsername, peerData]) => { 
                // peerUsername là username (ví dụ: "wuann")
                // peerData là object chứa thông tin (ví dụ: {ip: ..., channels: ...})

                // (Vẽ user list)
                const p = document.createElement("div");
                p.className = "p-2 text-sm rounded-md bg-gray-700";
                // Sửa: Dùng peerUsername
                p.innerHTML = `🟢 ${peerUsername === MY_USERNAME ? `<strong>${peerUsername} (Bạn)</strong>` : peerUsername}`;
                userList.appendChild(p);

                // --- Cập nhật danh sách kênh CỦA BẠN ---
                if (peerUsername === MY_USERNAME) { // Sửa: Dùng peerUsername
                    foundMe = true;
                    // Cập nhật 'myJoinedChannels' từ "nguồn chân lý" (server)
                    // Sửa: Dùng peerData.channels
                    myJoinedChannels = new Set(peerData.channels);
                }
                // --- (KẾT THÚC) ---
            });
            
            // --- (MỚI) Sau khi cập nhật, vẽ lại danh sách kênh ---
            // Điều này đảm bảo list kênh luôn đúng
            if(foundMe) {
                 renderChannelList();
            }
            // --- (KẾT THÚC MỚI) ---

        } catch (error) { console.error("Lỗi Peer Discovery:", error); }
    }
    
    // --- (MỚI) NÂNG CẤP HÀM LẤY KÊNH TOÀN CỤC ---
    async function fetchAllChannels() {
        try {
            const response = await fetch("/get-all-channels", { method: 'GET' });
            if (!response.ok) return;
            const data = await response.json();
            
            if (data.ok && data.channels) {
                // (MỚI) Chỉ cập nhật cache. Không vẽ vội.
                globalChannelsList = data.channels;
                renderChannelList(); // Vẽ lại
            }
        } catch (error) {
            console.error("Lỗi lấy danh sách kênh:", error);
        }
    }

    // --- (MỚI) HÀM VẼ KÊNH TRUNG TÂM (Render) ---
    // Hàm này giờ sẽ "tô màu"
    function renderChannelList() {
        channelList.innerHTML = ''; // Xóa danh sách cũ
        
        globalChannelsList.forEach(channelName => {
            const channelDiv = document.createElement("div");
            channelDiv.className = "channel-item cursor-pointer p-2 rounded-lg text-sm";
            channelDiv.dataset.channel = channelName;
            
            let icon, joinedClass;
            
            // --- (MỚI) LOGIC ICON V10 ---
            if (myJoinedChannels.has(channelName)) {
                icon = "🟢"; // Đã tham gia
                joinedClass = "joined";
            } else {
                icon = "🔴"; // Chưa tham gia
                joinedClass = "not-joined"; 
            }
            channelDiv.classList.add(joinedClass);
            // --- (KẾT THÚC MỚI) ---

            // Giữ lại huy hiệu (MỚI) nếu có
            const oldElement = document.querySelector(`.channel-item[data-channel="${channelName}"]`);
            const newBadgeHTML = oldElement ? oldElement.querySelector('.new-badge')?.outerHTML || '' : '';

            channelDiv.innerHTML = `${icon} #${channelName}${newBadgeHTML}`;
            
            if (channelName === CURRENT_CHANNEL) {
                channelDiv.classList.add("active"); // Thêm class "đang xem"
            }
            
            channelDiv.onclick = () => switchChannel(channelName);
            channelList.appendChild(channelDiv);
        });
    }

    // --- HÀM WEBSOCKET (Giữ nguyên) ---
    function connectWebSocket() {
        // (Không thay đổi)
        const wsUrl = `ws://localhost:${WS_PORT}`;
        socket = new WebSocket(wsUrl);

        socket.onopen = () => {
            statusLight.classList.remove("bg-red-500", "animate-pulse");
            statusLight.classList.add("bg-green-500");
            statusText.textContent = `Online (${MY_USERNAME})`;
            socket.send(JSON.stringify({
                type: "init",
                username: MY_USERNAME,
                p2p_port: parseInt(P2P_PORT)
            }));
            addMessageToBox("system", null, "Đã kết nối với local peer server.");
        };

        socket.onmessage = (event) => {
            // (Không thay đổi)
            try {
                const data = JSON.parse(event.data);
                if (data.type === 'p2p_message') {
                    if (!messageCache[data.channel]) messageCache[data.channel] = [];
                    messageCache[data.channel].push(data);
                    if (data.channel === CURRENT_CHANNEL) {
                        addMessageToBox("received", data.sender, data.message);
                    } else {
                        notifyNewMessage(data.channel);
                    }
                } else if (data.type === 'system_log') {
                    addMessageToBox("system", null, data.message);
                }
            } catch (e) { console.error("Lỗi đọc message:", e); }
        };

        socket.onclose = () => {
            // (Không thay đổi)
        };
    }

    // --- HÀM XỬ LÝ SỰ KIỆN (Giữ nguyên) ---
    
    function handleSendMessage(e) {
        // (Không thay đổi)
        e.preventDefault();
        const messageText = messageInput.value;
        if (!messageText) return;
        socket.send(JSON.stringify({
            type: "send_message",
            channel: CURRENT_CHANNEL,
            message: messageText
        }));
        if (!messageCache[CURRENT_CHANNEL]) messageCache[CURRENT_CHANNEL] = [];
        messageCache[CURRENT_CHANNEL].push({
            type: "p2p_message", sender: MY_USERNAME, message: messageText, channel: CURRENT_CHANNEL
        });
        addMessageToBox("sent", MY_USERNAME, messageText);
        messageInput.value = "";
    }

    async function handleJoinChannel(e) {
        // (MỚI) Tối ưu hóa: Thêm kênh vào 'myJoinedChannels' ngay lập tức
        // để UI phản hồi nhanh
        e.preventDefault();
        const newChannel = joinChannelInput.value.trim().toLowerCase();
        if (!newChannel) return;

        // 1. Cập nhật UI ngay lập tức (cho cảm giác nhanh)
        myJoinedChannels.add(newChannel); 
        if (!globalChannelsList.includes(newChannel)) {
             globalChannelsList.push(newChannel);
        }
        renderChannelList(); // Vẽ lại list
        switchChannel(newChannel); // Chuyển sang kênh mới
        joinChannelInput.value = "";

        // 2. Gửi lệnh join đến server (chạy nền)
        socket.send(JSON.stringify({
            type: "join_channel",
            channel: newChannel
        }));
        
        // 3. (MỚI) Tải lại danh sách kênh toàn cục 
        // (để đảm bảo user khác cũng thấy)
        await fetchAllChannels();
    }

    // --- HÀM UI (Cập nhật để xóa huy hiệu) ---
    
    function switchChannel(channelName) {
        CURRENT_CHANNEL = channelName;
        channelNameTitle.textContent = `# ${channelName}`;
        chatBox.innerHTML = ''; 

        if (messageCache[channelName]) {
            messageCache[channelName].forEach(msg => {
                const type = (msg.sender === MY_USERNAME) ? "sent" : "received";
                addMessageToBox(type, msg.sender, msg.message);
            });
        }
        
        // (MỚI) Xóa huy hiệu (nếu có) khi click
        const channelEl = document.querySelector(`.channel-item[data-channel="${channelName}"]`);
        if (channelEl) {
            const badge = channelEl.querySelector('.new-badge');
            if (badge) badge.remove();
        }

        renderChannelList(); // Vẽ lại để cập nhật class 'active'
    }
    
    // --- (MỚI) HÀM THÔNG BÁO V10 (Dùng huy hiệu) ---
    function notifyNewMessage(channelName) {
        const channelEl = document.querySelector(`.channel-item[data-channel="${channelName}"]`);
        if (channelEl && !channelEl.classList.contains('active')) {
            // Chỉ thêm huy hiệu nếu chưa có
            if (!channelEl.querySelector('.new-badge')) {
                // Dùng innerHTML để thêm thẻ span
                channelEl.innerHTML += ' <span class="new-badge">MỚI</span>';
            }
        }
    }

    function addMessageToBox(type, sender, message) {
        // (Không thay đổi)
        const p = document.createElement("p");
        p.className = "mb-2";
        if (type === "system") {
            p.className = "text-gray-500 italic text-sm text-center mb-2";
            p.textContent = message;
        } else if (type === "sent") {
            p.className = "text-right mb-2";
            p.innerHTML = `<span class="font-bold text-blue-400">${sender} (bạn)</span>: <span>${message}</span>`;
        } else { // 'received'
            p.className = "text-left mb-2";
            p.innerHTML = `<span class="font-bold text-green-400">${sender}</span>: <span>${message}</span>`;
        }
        chatBox.appendChild(p);
        chatBox.scrollTop = chatBox.scrollHeight;
    }

    // --- CHẠY CHƯƠNG TRÌNH ---
    init();
});