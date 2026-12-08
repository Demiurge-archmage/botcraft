// Подтверждение действий через data-confirm
document.addEventListener("submit", (event) => {
    const form = event.target;
    const message = form.dataset?.confirm;
    if (message && !window.confirm(message)) {
        event.preventDefault();
    }
});

// Автоскрытие сообщений через 5 секунд
window.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll(".message").forEach((el) => {
        setTimeout(() => {
            el.style.transition = "opacity .5s";
            el.style.opacity = "0";
            setTimeout(() => el.remove(), 500);
        }, 5000);
    });
});
