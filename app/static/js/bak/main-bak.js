// 当整个DOM内容被完全加载和解析时，执行以下函数
document.addEventListener('DOMContentLoaded', function() {
    // 定义一个全局函数changeLanguage，用于切换语言
    window.changeLanguage = function(language) {
        // 使用fetch API发送POST请求到服务器，路径为/change_language
        fetch('/change_language', {
            method: 'POST', // 请求方法为POST
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded', // 设置请求头，表示发送的数据为表单数据
            },
            body: `language=${language}` // 请求体中包含了要切换的语言
        })
        .then(response => response.json()) // 将服务器响应解析为JSON
        .then(data => {
            if (data.message) { // 如果服务器返回的数据中包含message
                // 切换语言成功后刷新页面
                location.reload();
            } else {
                console.error('Failed to change language:', data); // 如果没有message，打印错误信息
            }
        })
        .catch(error => console.error('Error:', error)); // 捕获并打印请求过程中出现的错误
    }

    // 定义显示浮动提示条的函数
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

    // 定义一个异步函数validateEmail，用于验证邮箱地址
    async function validateEmail(email, isRegistration) {
        // 定义基本的邮箱格式正则表达式
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        if (!emailRegex.test(email)) { // 如果邮箱格式不正确
            throw new Error('Please enter a valid email address'); // 抛出错误提示
        }

        // 使用fetch API检查邮箱是否已注册
        try {
            const response = await fetch('/check_email_registered', {
                method: 'POST', // 请求方法为POST
                headers: {
                    'Content-Type': 'application/json', // 设置请求头，表示发送的数据为JSON
                },
                body: JSON.stringify({ email }) // 请求体中包含了邮箱地址
            });

            if (!response.ok) { // 如果服务器响应状态不是OK
                const errorData = await response.json(); // 解析响应为JSON
                throw new Error(errorData.error); // 抛出包含服务器错误信息的错误
            }

            const data = await response.json(); // 将服务器响应解析为JSON
            if (isRegistration && data.registered) { // 如果是注册操作且邮箱已注册
                throw new Error('This email is already registered, please log in or use another email'); // 抛出错误提示用户邮箱已注册
            } else if (!isRegistration && !data.registered) { // 如果是非注册操作且邮箱未注册
                throw new Error('This email is not registered, please sign up first'); // 抛出错误提示用户邮箱未注册
            }
        } catch (error) {
            throw error; // 捕获并重新抛出错误
        }
    }

    // 定义一个异步函数sendVerificationCode，用于发送验证码
    async function sendVerificationCode(email, isRegistration) {
        try {
            await validateEmail(email, isRegistration); // 验证邮箱

            const response = await fetch('/send_verification_code', {
                method: 'POST', // 请求方法为POST
                headers: {
                    'Content-Type': 'application/json', // 设置请求头，表示发送的数据为JSON
                },
                body: JSON.stringify({ email }) // 请求体中包含了邮箱地址
            });

            if (!response.ok) { // 如果服务器响应状态不是OK
                const errorData = await response.json(); // 解析响应为JSON
                throw new Error(errorData.error); // 抛出包含服务器错误信息的错误
            }
            const data = await response.json(); // 将服务器响应解析为JSON
            alert(data.message); // 弹出信息提示用户验证码已发送
        } catch (error) {
            console.error('错误:', error); // 打印错误信息
            showFloatingErrorMessage(error.message); // 显示浮动错误提示
            throw error; // 重新抛出错误，以便在点击事件监听器中捕获
        } finally {
            // 最终步骤，重新启用发送验证码按钮
            sendVerificationCodeButton.disabled = false;
        }
    }

    // 获取发送验证码按钮的DOM元素
    const sendVerificationCodeButton = document.getElementById('sendVerificationCode');
    if (sendVerificationCodeButton) { // 如果按钮存在
        // 为发送验证码按钮绑定点击事件
        sendVerificationCodeButton.addEventListener('click', () => {
            // 获取输入框中的邮箱地址值
            const email = document.getElementById('email').value;
            if (!email) { // 如果邮箱地址为空
                showFloatingErrorMessage('Please enter your email address'); // 显示浮动错误提示
                return; // 结束函数执行
            }
            // 禁用发送验证码按钮以防止多次点击
            sendVerificationCodeButton.disabled = true;

            // 开始倒计时
            let countdown = 60; // 设置倒计时初始值为60秒
            const countdownLabel = document.getElementById('countdown-label'); // 获取倒计时标签元素
            // countdownLabel.textContent = countdown + "秒"; // 显示初始倒计时
            countdownLabel.textContent = countdown ; // 显示初始倒计时
            // 设置一个每秒执行一次的定时器
            const interval = setInterval(() => {
                countdown--; // 每秒减少倒计时
                countdownLabel.textContent = countdown ; // 更新倒计时标签内容
                if (countdown <= 0) { // 如果倒计时结束
                    clearInterval(interval); // 停止定时器
                    sendVerificationCodeButton.disabled = false; // 重新启用发送验证码按钮
                    countdownLabel.textContent = ""; // 清空倒计时标签内容
                }
            }, 1000);

            // 判断当前页面是注册页面还是重置密码页面
            const isRegistration = window.location.pathname.includes('register');

            // 发送验证码的AJAX请求
            sendVerificationCode(email, isRegistration).catch(() => {
                // 如果发送验证码过程中出错，重新启用按钮并清除倒计时
                sendVerificationCodeButton.disabled = false;
                clearInterval(interval); // 停止定时器
                countdownLabel.textContent = ""; // 清空倒计时标签内容
            });
        });
    }
});
