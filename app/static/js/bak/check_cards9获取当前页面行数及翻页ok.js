// let currentPage = 1;
// const rowsPerPage = 30;
// let totalPages = 1;
// let data = [];
if (typeof window.currentPage === 'undefined') {
    window.currentPage = 1;
} else {
    window.currentPage = 1;
}

if (typeof window.rowsPerPage === 'undefined') {
    window.rowsPerPage = 30;
}

if (typeof window.totalPages === 'undefined') {
    window.totalPages = 1;
} else {
    window.totalPages = 1;
}

if (typeof window.data === 'undefined') {
    window.data = [];
} else {
    window.data = [];
}


function switchTab(index) {
    var tabs = document.getElementsByClassName('tab');
    for (var i = 0; i < tabs.length; i++) {
        tabs[i].classList.remove('active');
    }
    tabs[index].classList.add('active');
}

function addTab() {
    alert('无法添加新标签页');
}

function openModal() {
    document.getElementById('myModal').style.display = "block";
}

function closeModal() {
    document.getElementById('myModal').style.display = "none";
}

function addItem() {
    openModal();
}

// 保存到Excel文件 （同时保存到服务器和本地，因为浏览器限制http需要https，暂时放弃）
// function getActiveTabText() {
//     var activeTab = document.querySelector('.tab.active');
//     return activeTab ? activeTab.textContent : 'Unknown';
// }
//
// function exportItems() {
//     var username = document.getElementById('username').textContent;
//     var activeTabText = getActiveTabText(); // 获取当前激活的标签文字
//
//     // 获取所有数据
//     $.ajax({
//         type: 'GET',
//         url: '/fetch_data',
//         success: function(response) {
//             var data = response;
//
//             // 发送数据到后端
//             $.ajax({
//                 type: 'POST',
//                 url: '/export',
//                 contentType: 'application/json',
//                 data: JSON.stringify({ data: data, username: username, activeTabText: activeTabText }),
//                 success: function(response) {
//                     alert('Export successful. File saved as: ' + response.filename);
//                 },
//                 error: function(jqXHR, textStatus, errorThrown) {
//                     console.error('Export error:', textStatus, errorThrown);
//                 }
//             });
//         },
//         error: function(jqXHR, textStatus, errorThrown) {
//             console.error('Fetch data error:', textStatus, errorThrown);
//         }
//     });
// }

//保存数据到excel（只保存到本地）
function getActiveTabText() {
    var activeTab = document.querySelector('.tab.active');
    return activeTab ? activeTab.textContent : 'Unknown';
}

function exportItems() {
    var table = document.getElementById('data-table');
    var username = document.getElementById('username').textContent;
    // var username = document.getElementById('username').getAttribute('data-username');
    // var username = document.getElementById('username').getAttribute('data-username');
    var activeTabText = getActiveTabText();

    var now = new Date();
    var datetime = now.getFullYear() + '-' +
                   ('0' + (now.getMonth() + 1)).slice(-2) + '-' +
                   ('0' + now.getDate()).slice(-2) + ' ' +
                   ('0' + now.getHours()).slice(-2) + '-' +
                   ('0' + now.getMinutes()).slice(-2) + '-' +
                   ('0' + now.getSeconds()).slice(-2);

    var filename = username + ' ' + activeTabText + ' ' + datetime + '.xlsx';

    var workbook = XLSX.utils.table_to_book(table, {sheet: "Sheet1"});
    XLSX.writeFile(workbook, filename);
}
//保存数据到excel（同时保存到服务器和本地）
// function exportItems() {
//     var username = document.getElementById('username').textContent;
//     var activeTabText = getActiveTabText(); // 获取当前激活的标签文字
//
//     // 获取所有数据
//     $.ajax({
//         type: 'GET',
//         url: '/fetch_data',
//         success: function(response) {
//             var data = response;
//
//             // 发送数据到后端
//             $.ajax({
//                 type: 'POST',
//                 url: '/export',
//                 contentType: 'application/json',
//                 data: JSON.stringify({ data: data, username: username, activeTabText: activeTabText }),
//                 success: function(response) {
//                     alert('Export successful. File saved as: ' + response.filename);
//
//                     // 创建一个隐藏的<a>标签用于下载文件
//                     var a = document.createElement('a');
//                     a.href = window.location.origin + '/download/' + encodeURIComponent(response.filename);
//                     a.download = response.filename;
//                     document.body.appendChild(a);
//                     a.click();
//                     document.body.removeChild(a);
//                 },
//                 error: function(jqXHR, textStatus, errorThrown) {
//                     console.error('Export error:', textStatus, errorThrown);
//                 }
//             });
//         },
//         error: function(jqXHR, textStatus, errorThrown) {
//             console.error('Fetch data error:', textStatus, errorThrown);
//         }
//     });
// }

function clearItems() {
    var tableBody = document.getElementById('table-body');
    if (confirm("您确定要清空所有数据吗？")) {
    tableBody.innerHTML = '';
    // alert('已清空所有条目');
  }
}


function submitCards() {
    var input = document.getElementById('cardInput').value;
    var lines = input.split('\n');
    var isValid = true;
    var message = '';

    lines.forEach(function(line, index) {
        var parts = line.trim().split(/\s+/);
        if (parts.length !== 2) {
            isValid = false;
            message += `格式错误在第 ${index + 1} 行: ${line}<br>`;
            return;
        }

        var cardNumber = parts[0];
        var pin = parts[1];

        if (!/^\d{10,20}$/.test(cardNumber)) {
            isValid = false;
            message += `卡号错误在第 ${index + 1} 行: ${cardNumber}<br>`;
        }
        if (!/^\d{3,6}$/.test(pin)) {
            isValid = false;
            message += `PIN错误在第 ${index + 1} 行: ${pin}<br>`;
        }
    });

    if (isValid) {
        // message = '提交成功';
        if (confirm("您确定要提交吗？")) {
          fetchAndDisplayData();
          fetchStats()
          closeModal()
      }
    }

    document.getElementById('message').innerHTML = message;
}


// function updateRowCount() {
//     var rows = document.querySelectorAll('tbody tr');
//     var visibleRowCount = 0;
//
//     rows.forEach(function(row) {
//         if (row.style.display !== 'none') {
//             visibleRowCount++;
//         }
//     });
//
//     document.getElementById('rowCount').innerText = visibleRowCount;
// }
//
// // Initial row count update
// updateRowCount();

// 新增的函数，用于从数据库获取数据并显示在表格中

function fetchAndDisplayData() {
    // console.log('Fetching data...');

    fetch('/fetch_data')
        .then(response => {
            if (!response.ok) {
                throw new Error('Network response was not ok');
            }
            return response.json();
        })
        .then(fetchedData => {
            // console.log('Data received:', fetchedData);
            data = fetchedData;
            totalPages = Math.ceil(data.length / rowsPerPage);
            document.getElementById('rowCount').textContent = data.length;
            document.getElementById('totalPages').textContent = totalPages;
            displayPage(1);
        })
        .catch(error => {
            console.error('Error fetching data:', error);
        });
}


function displayPage(page) {
    currentPage = page;
    document.getElementById('currentPage').textContent = currentPage;

    const tableBody = document.getElementById('table-body');
    tableBody.innerHTML = ''; // 清空表格内容

    const start = (currentPage - 1) * rowsPerPage;
    const end = start + rowsPerPage;
    const pageData = data.slice(start, end);

    pageData.forEach(row => {
        const tr = document.createElement('tr');

        const columns = ['ID', 'user', 'card', 'Pin', 'country', 'result', 'balance', 'query_time', 'completion_time'];
        columns.forEach(column => {
            const td = document.createElement('td');
            td.textContent = row[column];
            tr.appendChild(td);
        });

        tableBody.appendChild(tr);
    });

    // 获取当前页面表格的行数并显示
    const currentPageRowCount = tableBody.getElementsByTagName('tr').length;
    document.getElementById('currentPageRowCount').textContent = currentPageRowCount;

}

function prevPage() {
    if (currentPage > 1) {
        displayPage(currentPage - 1);
    }
}

function nextPage() {
    if (currentPage < totalPages) {
        displayPage(currentPage + 1);
    }
}

// })(); //自执行函数结尾

// document.addEventListener('DOMContentLoaded', function() {
//     console.log('DOM fully loaded and parsed');
//     var fetchDataButton = document.getElementById('fetchDataButton');
//     if (fetchDataButton) {
//         console.log('Button found, attaching event listener');
//         fetchDataButton.addEventListener('click', fetchAndDisplayData);
//     } else {
//         console.error('Button with ID fetchDataButton not found.');
//     }
// });

//统计卡从数据库取数
function fetchStats() {
    fetch('/stats')
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(stats => {
            document.getElementById('totalBalance').textContent = stats.total_balance.toLocaleString();
            document.getElementById('queryProgress').textContent = `${stats.total_cards}/${stats.total_cards}`;
            document.getElementById('normalCount').textContent = stats.normal_count;
            document.getElementById('redeemedCount').textContent = stats.redeemed_count;
            document.getElementById('suspiciousCount').textContent = stats.suspicious_count;
            document.getElementById('invalidCount').textContent = stats.invalid_count;
        })
        .catch(error => {
            console.error('Error fetching stats:', error);
        });
}

//


//下拉筛选（直接从数据库中筛选）
function filterTable() {

    let filterElement = document.getElementById('filter');
    if (filterElement) {
        let filterValue = filterElement.value;
        // console.log('查询条件:', filterValue);

        // 使用 fetch 发送请求到 Flask 服务器
        fetch(`/filter?filter=${encodeURIComponent(filterValue)}`)
            .then(response => {
                if (!response.ok) {
                    throw new Error(`HTTP error! status: ${response.status}`);
                }
                return response.json();
            })
            .then(data => {
                // 处理返回的数据
                let tableBody = document.getElementById('table-body');
                let rowCountElement = document.getElementById('rowCount');
                if (tableBody && rowCountElement) {
                    tableBody.innerHTML = ''; // 清空之前的结果
                    data.forEach(card => {
                        let row = document.createElement('tr');
                        row.innerHTML = `
                            <td>${card.id}</td>
                            <td>${card.user}</td>
                            <td>${card.card_number}</td>
                            <td>${card.pin}</td>
                            <td>${card.country}</td>
                            <td>${card.result}</td>
                            <td>${card.balance}</td>
                            <td>${card.query_time}</td>
                            <td>${card.completion_time}</td>
                        `;
                        tableBody.appendChild(row);
                    });
                    rowCountElement.textContent = data.length; // 更新行数
                    // 获取当前页面表格的行数并显示
                    const currentPageRowCount = tableBody.getElementsByTagName('tr').length;
                    document.getElementById('currentPageRowCount').textContent = currentPageRowCount;

                } else {
                    console.error('Element with id "table-body" or "rowCount" not found.');
                }
            })
            .catch(error => {
                console.error('Error:', error);
                let tableBody = document.getElementById('table-body');
                let rowCountElement = document.getElementById('rowCount');
                if (tableBody && rowCountElement) {
                    tableBody.innerHTML = `<tr><td colspan="9" style="color: red;">查询失败: ${error.message}</td></tr>`;
                    rowCountElement.textContent = 0; // 查询失败时将行数设为0
                } else {
                    console.error('Element with id "table-body" or "rowCount" not found.');
                }
            });
    } else {
        console.error('Element with id "filter" not found.');
    }
}



// 确保在 DOM 完全加载后执行
// 确保在 DOM 完全加载后执行
// document.addEventListener('DOMContentLoaded', function() {
//     // let currentPage = 1;
//
//     window.filterTable = function() {
//         let filterElement = document.getElementById('filter');
//         if (filterElement) {
//             let filterValue = filterElement.value;
//             console.log('查询条件:', filterValue);
//
//             fetch(`/filter?filter=${encodeURIComponent(filterValue)}`)
//                 .then(response => {
//                     if (!response.ok) {
//                         throw new Error(`HTTP error! status: ${response.status}`);
//                     }
//                     return response.json();
//                 })
//                 .then(data => {
//                     // console.log('Filtered data:', data);
//                     let tableBody = document.getElementById('table-body');
//                     let rowCountElement = document.getElementById('rowCount');
//                     if (tableBody && rowCountElement) {
//                         tableBody.innerHTML = ''; // 清空之前的结果
//                         data.forEach(card => {
//                             let row = document.createElement('tr');
//                             row.innerHTML = `
//                                 <td>${card.id}</td>
//                                 <td>${card.user}</td>
//                                 <td>${card.card_number}</td>
//                                 <td>${card.pin}</td>
//                                 <td>${card.country}</td>
//                                 <td>${card.result}</td>
//                                 <td>${card.balance}</td>
//                                 <td>${card.query_time}</td>
//                                 <td>${card.completion_time}</td>
//                             `;
//                             tableBody.appendChild(row);
//                         });
//                         rowCountElement.textContent = data.length; // 更新行数
//                     } else {
//                         console.error('Element with id "table-body" or "rowCount" not found.');
//                     }
//                 })
//                 .catch(error => {
//                     console.error('Error:', error);
//                     let tableBody = document.getElementById('table-body');
//                     let rowCountElement = document.getElementById('rowCount');
//                     if (tableBody && rowCountElement) {
//                         tableBody.innerHTML = `<tr><td colspan="9" style="color: red;">查询失败: ${error.message}</td></tr>`;
//                         rowCountElement.textContent = 0; // 查询失败时将行数设为0
//                     } else {
//                         console.error('Element with id "table-body" or "rowCount" not found.');
//                     }
//                 });
//         } else {
//             console.error('Element with id "filter" not found.');
//         }
//     };
//
//     window.fetchStats = function() {
//         fetch('/stats')
//             .then(response => {
//                 if (!response.ok) {
//                     throw new Error(`HTTP error! status: ${response.status}`);
//                 }
//                 return response.json();
//             })
//             .then(stats => {
//                 document.getElementById('totalBalance').textContent = stats.total_balance.toLocaleString();
//                 document.getElementById('queryProgress').textContent = `${stats.total_cards}/${stats.total_cards}`;
//                 document.getElementById('normalCount').textContent = stats.normal_count;
//                 document.getElementById('redeemedCount').textContent = stats.redeemed_count;
//                 document.getElementById('suspiciousCount').textContent = stats.suspicious_count;
//                 document.getElementById('invalidCount').textContent = stats.invalid_count;
//             })
//             .catch(error => {
//                 console.error('Error fetching stats:', error);
//             });
//     };
//
// });

// 给“查询”按钮添加事件监听器，点击时触发 filterTable 和 fetchStats 函数
// const queryButton = document.getElementById('query-button');
// if (queryButton) {
//     queryButton.addEventListener('click', function() {
//         fetchAndDisplayData();
//         fetchStats();
//     });
// } else {
//     console.error('Element with id "query-button" not found.');
// }

//改为全局变量 避免浏览器报错
window.queryButton = document.getElementById('query-button');
if (window.queryButton) {
    window.queryButton.addEventListener('click', function() {
        fetchAndDisplayData();
        fetchStats();
    });
} else {
    console.error('Element with id "query-button" not found.');
}

// });
