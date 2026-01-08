document.addEventListener('DOMContentLoaded', function() {

    async function validateEmail(email, isRegistration) {
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        if (!emailRegex.test(email)) {
            throw new Error('Please enter a valid email address');
        }

        try {
            const response = await fetch('/check_email_registered', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ email })
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.error);
            }

            const data = await response.json();
            if (isRegistration && data.registered) {
                throw new Error('This email is already registered, please log in or use another email');
            } else if (!isRegistration && !data.registered) {
                throw new Error('This email is not registered, please sign up first');
            }
        } catch (error) {
            throw error;
        }
    }

    async function sendVerificationCode(email, isRegistration) {
        try {
            await validateEmail(email, isRegistration);

            const response = await fetch('/send_verification_code', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ email })
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.error);
            }
            const data = await response.json();
            alert(data.message);
        } catch (error) {
            console.error('错误:', error);
            showFloatingErrorMessage(error.message);
            throw error;
        } finally {
            sendVerificationCodeButton.disabled = false;
        }
    }

    const sendVerificationCodeButton = document.getElementById('sendVerificationCode');
    if (sendVerificationCodeButton) {
        sendVerificationCodeButton.addEventListener('click', () => {
            const email = document.getElementById('email').value;
            if (!email) {
                showFloatingErrorMessage('Please enter your email address');
                return;
            }
            sendVerificationCodeButton.disabled = true;

            let countdown = 60;
            const countdownLabel = document.getElementById('countdown-label');
            countdownLabel.textContent = countdown;
            const interval = setInterval(() => {
                countdown--;
                countdownLabel.textContent = countdown;
                if (countdown <= 0) {
                    clearInterval(interval);
                    sendVerificationCodeButton.disabled = false;
                    countdownLabel.textContent = "";
                }
            }, 1000);

            const isRegistration = window.location.pathname.includes('register');

            sendVerificationCode(email, isRegistration).catch(() => {
                sendVerificationCodeButton.disabled = false;
                clearInterval(interval);
                countdownLabel.textContent = "";
            });
        });
    }
});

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

document.addEventListener('DOMContentLoaded', function () {
    const passwordInputs = document.querySelectorAll('.password-input');
    passwordInputs.forEach((input, index) => {
        const togglePassword = document.getElementById(`togglePassword${index + 1}`);
        if (togglePassword) {
            togglePassword.addEventListener('click', function () {
                const type = input.type === 'password' ? 'text' : 'password';
                input.type = type;
                this.src = type === 'password'
                    ? '/static/images/visible.png '
                    : '/static/images/invisible.png ';
                this.alt = type === 'password'
                    ? '显示密码图标'
                    : '隐藏密码图标';
            });
        }
    });
});
