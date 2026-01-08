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
