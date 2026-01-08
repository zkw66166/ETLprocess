function changeLanguage(language) {
    fetch('/change_language', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/x-www-form-urlencoded',
        },
        body: `language=${language}`
    })
    .then(response => response.json())
    .then(data => {
        if (data.message) {
            location.reload();
        } else {
            console.error('Failed to change language:', data);
        }
    })
    .catch(error => console.error('Error:', error));
}

// 将函数添加到全局对象
window.changeLanguage = changeLanguage;
