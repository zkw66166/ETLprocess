

document.addEventListener('DOMContentLoaded', function() {
    const flashMessage = document.getElementById('flash-message');
    const flashLinks = document.querySelectorAll('.flash-link');
    const userMenuButton = document.querySelector('.user-menu button');
    const userMenuContent = document.querySelector('.user-menu-content');
    const mainContent = document.getElementById('main-content');
    const homePageContent = document.getElementById('home-page-content');
    const homeLink = document.getElementById('home-link');
    const myBalanceLink = document.getElementById('my-balance-link');

    document.body.addEventListener('click', function(event) {
        if (flashMessage.style.display === 'block' && !event.target.closest('a')) {
            flashMessage.style.display = 'none';
        }

        if (userMenuContent.classList.contains('show') && !event.target.closest('.user-menu')) {
            userMenuContent.classList.remove('show');
        }
    });

    flashLinks.forEach(link => {
        link.addEventListener('click', function(event) {
            event.preventDefault();
            flashMessage.style.display = 'block';
        });
    });

    userMenuButton.addEventListener('click', function(event) {
        event.stopPropagation();
        userMenuContent.classList.toggle('show');
    });

    homeLink.addEventListener('click', function(event) {
        event.preventDefault();
        mainContent.innerHTML = homePageContent.innerHTML;
    });

    myBalanceLink.addEventListener('click', function(event) {
        event.preventDefault();
        fetch('{{ url_for("routes.balance") }}')
            .then(response => response.text())
            .then(data => {
                mainContent.innerHTML = data;
                // 需要在新的内容加载后重新附加事件监听器
                attachBalanceEventListeners();
            })
            .catch(error => console.error('Error loading balance:', error));
    });

    function attachBalanceEventListeners() {
        const amountOptions = document.querySelectorAll('.amount');
        const paymentMethods = document.querySelectorAll('.payment-methods img');

        amountOptions.forEach(option => {
            option.addEventListener('click', function() {
                amountOptions.forEach(opt => opt.classList.remove('selected'));
                option.classList.add('selected');
            });
        });

        paymentMethods.forEach(method => {
            method.addEventListener('click', function() {
                paymentMethods.forEach(mth => mth.classList.remove('selected'));
                method.classList.add('selected');
            });
        });
    }

    // Initial setup to ensure event listeners are attached if balance page is already loaded
    attachBalanceEventListeners();
});
