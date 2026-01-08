function loadIframe(url) {
    document.getElementById('content-frame').src = url;
    document.getElementById('navigation-bar').style.display = 'none';
    document.getElementById('content-frame').style.height = 'calc(100vh - 80px)';
}

document.addEventListener('DOMContentLoaded', (event) => {
    const userMenuButton = document.querySelector('.user-menu button');
    const userMenuContent = document.querySelector('.user-menu-content');

    if (userMenuButton) {
        userMenuButton.addEventListener('click', () => {
            userMenuContent.classList.toggle('show');
        });

        document.addEventListener('click', (e) => {
            if (!userMenuButton.contains(e.target) && !userMenuContent.contains(e.target)) {
                userMenuContent.classList.remove('show');
            }
        });
    }
});

function changeLanguage(lang) {
    console.log('Language changed to:', lang);
}
</script>
