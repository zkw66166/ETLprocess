function showFloatingErrorMessage(message) {
    let floatingBar = document.getElementById('floatingErrorBar');
    if (!floatingBar) {
        floatingBar = document.createElement('div');
        floatingBar.id = 'floatingErrorBar';
        floatingBar.className = 'floating-error-bar';
        document.body.appendChild(floatingBar);
    }

    floatingBar.textContent = message;
    floatingBar.style.display = 'block';

    setTimeout(() => {
        floatingBar.style.display = 'none';
    }, 3000);
}

// 将函数添加到全局对象
window.showFloatingErrorMessage = showFloatingErrorMessage;
