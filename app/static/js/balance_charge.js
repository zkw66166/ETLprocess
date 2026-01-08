
function selectAmount(element, points, price) {
    document.querySelectorAll('.amount').forEach(function(el) {
        el.classList.remove('selected');
    });
    element.classList.add('selected');
    console.log(`选定金额: ${points}点数, ${price}元`);
}

function selectPaymentMethod(element, method) {
    document.querySelectorAll('.payment-methods img').forEach(function(el) {
        el.classList.remove('selected');
    });
    element.classList.add('selected');
    console.log(`选定支付方式: ${method}`);
}

function recharge() {
    const selectedAmount = document.querySelector('.amount.selected');
    const selectedPaymentMethod = document.querySelector('.payment-methods img.selected');
    if (selectedAmount && selectedPaymentMethod) {
        alert('无法充值。请联系管理员 service_acchart@hotmail.com');
    } else {
        alert('请选择充值金额和支付方式');
    }
}
