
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
