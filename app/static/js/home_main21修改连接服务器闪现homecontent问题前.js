document.addEventListener('DOMContentLoaded', function() {
    const toggleBtn = document.querySelector('.toggle-btn');
    const sidebar = document.querySelector('.sidebar');
    const clickableArea = document.querySelector('.clickable-area');
    const body = document.body;
    const mainContent = document.getElementById('main-content');
    const homePageContent = `
        <h1>Welcome to Acchart</h1>
        <p>Sorry, you are not authorized to access this page, please contact the administrator at: <a href="mailto:service_acchart@hotmail.com?subject=Balance%20Inquiry">service_acchart@hotmail.com</a></p>
    `;

    let sidebarHidden = false;

    toggleBtn.addEventListener('click', function() {
        sidebar.classList.toggle('hidden');
        sidebarHidden = !sidebarHidden;
        body.style.gridTemplateColumns = sidebarHidden ? '0 1fr' : '180px 1fr';

        if (sidebarHidden) {
            toggleBtn.style.opacity = '0';
        } else {
            toggleBtn.style.opacity = '1';
        }
    });

    // 监听点击扩大的透明区域事件
    clickableArea.addEventListener('click', function() {
        if (sidebarHidden) {
            sidebar.classList.remove('hidden');
            sidebarHidden = false;
            body.style.gridTemplateColumns = '180px 1fr';
            toggleBtn.style.opacity = '1';
        }
    });

    document.body.addEventListener('mousemove', function(event) {
        if (sidebarHidden && event.clientX < 50) {
            toggleBtn.style.opacity = '1';
        } else if (sidebarHidden) {
            toggleBtn.style.opacity = '0';
        }
    });

    document.getElementById('home-link').addEventListener('click', function() {
        fetch('home_one')
            .then(response => response.text())
            .then(data => {
                mainContent.innerHTML = `<div class="external-content">${data}</div>`;
                executeScripts(mainContent);
                setSelected(this);
            })
            .catch(error => console.error('Error loading home_one:', error));
    });

    document.getElementById('my-balance-link').addEventListener('click', function() {
        fetch('/balance')
            .then(response => response.text())
            .then(data => {
                mainContent.innerHTML = `<div class="external-content">${data}</div>`;
                executeScripts(mainContent);
                setSelected(this);
            })
            .catch(error => console.error('Error loading balance:', error));
    });

    document.getElementById('homedepot-link').addEventListener('click', function() {
        fetch('check_homedepot')
            .then(response => response.text())
            .then(data => {
                mainContent.innerHTML = `<div class="external-content">${data}</div>`;
                executeScripts(mainContent);
                setSelected(this);
            })
            .catch(error => console.error('Error loading check_homedepot:', error));
    });

    document.getElementById('walmart-link').addEventListener('click', function() {
        fetch('check_walmart')
            .then(response => response.text())
            .then(data => {
                mainContent.innerHTML = `<div class="external-content">${data}</div>`;
                executeScripts(mainContent);
                setSelected(this);
            })
            .catch(error => console.error('Error loading check_walmart:', error));
    });

    document.getElementById('bestbuy-link').addEventListener('click', function() {
        fetch('check_bestbuy')
            .then(response => response.text())
            .then(data => {
                mainContent.innerHTML = `<div class="external-content">${data}</div>`;
                executeScripts(mainContent);
                setSelected(this);
            })
            .catch(error => console.error('Error loading check_bestbuy:', error));
    });

    document.getElementById('lululemon-link').addEventListener('click', function() {
        fetch('check_lululemon')
            .then(response => response.text())
            .then(data => {
                mainContent.innerHTML = `<div class="external-content">${data}</div>`;
                executeScripts(mainContent);
                setSelected(this);
            })
            .catch(error => console.error('Error loading check_lululemon:', error));
    });

    document.getElementById('amazon-link').addEventListener('click', function() {
        fetch('check_amazon')
            .then(response => response.text())
            .then(data => {
                mainContent.innerHTML = `<div class="external-content">${data}</div>`;
                executeScripts(mainContent);
                setSelected(this);
            })
            .catch(error => console.error('Error loading check_amazon:', error));
    });

    document.getElementById('sephora-link').addEventListener('click', function() {
        fetch('check_sephora')
            .then(response => response.text())
            .then(data => {
                mainContent.innerHTML = `<div class="external-content">${data}</div>`;
                executeScripts(mainContent);
                setSelected(this);
            })
            .catch(error => console.error('Error loading check_sephora:', error));
    });

    const logoutLink = document.getElementById('logout-link');
    if (logoutLink) {
        logoutLink.addEventListener('click', function() {
            window.location.href = 'login';
        });
    }

    const navLinks = document.querySelectorAll('.nav-link');
    navLinks.forEach(link => {
        link.addEventListener('click', function() {
            mainContent.innerHTML = homePageContent;
            setSelected(this);
        });
    });

    function setSelected(element) {
        navLinks.forEach(link => link.classList.remove('selected'));
        element.classList.add('selected');
    }

    function executeScripts(container) {
        const scripts = container.querySelectorAll('script');
        scripts.forEach(script => {
            const newScript = document.createElement('script');
            if (script.src) {
                newScript.src = script.src;
                newScript.onload = () => {
                    if (script.dataset.onload) {
                        eval(script.dataset.onload);
                    }
                };
            } else {
                newScript.textContent = script.textContent;
            }
            document.head.appendChild(newScript).parentNode.removeChild(newScript);
        });
    }

    // 默认加载 home_one 页面
    fetch('home_one')
        .then(response => response.text())
        .then(data => {
            mainContent.innerHTML = `<div class="external-content">${data}</div>`;
            executeScripts(mainContent);
        })
        .catch(error => console.error('Error loading home_one:', error));
});
