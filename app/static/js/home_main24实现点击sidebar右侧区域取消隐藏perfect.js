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

    // Add event listener for clicking on sidebar right edge to hide it
    sidebar.addEventListener('click', function(event) {
        const sidebarRect = sidebar.getBoundingClientRect();
        if (event.clientX > sidebarRect.right - 10) { // Adjust the number as needed for the edge detection
            sidebar.classList.add('hidden');
            sidebarHidden = true;
            body.style.gridTemplateColumns = '0 1fr';
            toggleBtn.style.opacity = '0';
        }
    });

    function loadContent(url, element) {
        if (url === 'homePageContent') {
            mainContent.innerHTML = homePageContent;
            setSelected(element);
            localStorage.setItem('currentPage', url);
        } else {
            fetch(url)
                .then(response => response.text())
                .then(data => {
                    mainContent.innerHTML = `<div class="external-content">${data}</div>`;
                    executeScripts(mainContent);
                    setSelected(element);
                    localStorage.setItem('currentPage', url);
                })
                .catch(error => {
                    console.error(`Error loading ${url}:`, error);
                    mainContent.innerHTML = homePageContent;
                    setSelected(element);
                });
        }
    }

    document.getElementById('home-link').addEventListener('click', function() {
        loadContent('home_one', this);
    });

    document.getElementById('homedepot-link').addEventListener('click', function() {
        loadContent('check_homedepot', this);
    });

    document.getElementById('walmart-link').addEventListener('click', function() {
        loadContent('check_walmart', this);
    });

    document.getElementById('bestbuy-link').addEventListener('click', function() {
        loadContent('check_bestbuy', this);
    });

    document.getElementById('lululemon-link').addEventListener('click', function() {
        loadContent('check_lululemon', this);
    });

    document.getElementById('amazon-link').addEventListener('click', function() {
        loadContent('check_amazon', this);
    });

    document.getElementById('sephora-link').addEventListener('click', function() {
        loadContent('check_sephora', this);
    });

    document.getElementById('macys-link').addEventListener('click', function() {
        loadContent('homePageContent', this);
    });

    document.getElementById('nike-link').addEventListener('click', function() {
        loadContent('homePageContent', this);
    });

    document.getElementById('razer-link').addEventListener('click', function() {
        loadContent('homePageContent', this);
    });

    document.getElementById('google-link').addEventListener('click', function() {
        loadContent('homePageContent', this);
    });

    document.getElementById('xbox-link').addEventListener('click', function() {
        loadContent('homePageContent', this);
    });

    document.getElementById('my-balance-link').addEventListener('click', function() {
        loadContent('balance', this);
    });

    // No need to add a click event listener for reset-password-link
    // The default behavior of the <a> tag will handle the navigation

    const logoutLink = document.getElementById('logout-link');
    if (logoutLink) {
        logoutLink.addEventListener('click', function() {
            window.location.href = 'login';
        });
    }

    function setSelected(element) {
        const navLinks = document.querySelectorAll('.nav-link');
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

    const currentPage = localStorage.getItem('currentPage') || 'home_one';
    const currentElement = document.querySelector(`[data-url='${currentPage}']`);

    if (currentElement) {
        loadContent(currentPage, currentElement);
    } else {
        loadContent('home_one', document.getElementById('home-link'));
    }
});
