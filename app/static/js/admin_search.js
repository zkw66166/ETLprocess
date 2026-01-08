$(document).ready(function() {
    $('.update-btn').on('click', function() {
        var userId = $(this).data('id');
        var userBalance = $(this).data('balance');
        var userStatus = $(this).data('status');

        $('#userId').val(userId);
        $('#balance').val(userBalance);
        $('#status').val(userStatus);

        $('#updateModal').modal('show');
    });
});

function searchUser() {
    var input = document.getElementById('searchInput').value.toLowerCase();
    var rows = document.querySelectorAll('.user-row');
    rows.forEach(function(row) {
        var username = row.getAttribute('data-username').toLowerCase();
        var email = row.getAttribute('data-email').toLowerCase();
        if (username.includes(input) || email.includes(input)) {
            row.scrollIntoView({ behavior: 'smooth', block: 'center' });
            row.classList.add('highlight'); // 高亮显示
        } else {
            row.classList.remove('highlight'); // 移除高亮
        }
    });
}
