// static/js/register.js
document.addEventListener("DOMContentLoaded", () => {
    // API URL trỏ đến Proxy
    const REGISTER_API_URL = "/register"; 
    
    const form = document.getElementById("register-form");
    const usernameInput = document.getElementById("username");
    const passwordInput = document.getElementById("password");
    const messageEl = document.getElementById("message");

    form.addEventListener("submit", async (e) => {
        e.preventDefault();
        const username = usernameInput.value;
        const password = passwordInput.value;
        messageEl.textContent = "Đang xử lý...";

        try {
            const response = await fetch(REGISTER_API_URL, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username, password })
            });

            const data = await response.json();

            if (data.ok) {
                messageEl.textContent = "Đăng ký thành công! Đang chuyển đến trang đăng nhập...";
                messageEl.className = "mt-4 text-center text-sm text-green-400";
                setTimeout(() => {
                    window.location.href = "/login.html"; // Tự động chuyển
                }, 2000);
            } else {
                messageEl.textContent = `Lỗi: ${data.error}`;
                messageEl.className = "mt-4 text-center text-sm text-red-400";
            }
        } catch (error) {
            messageEl.textContent = "Lỗi mạng. Không thể kết nối server.";
            messageEl.className = "mt-4 text-center text-sm text-red-400";
        }
    });
});