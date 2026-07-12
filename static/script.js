// static/script.js (功能不变)
function post(url, data, callback) {
    fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
    })
    .then(res => res.json())
    .then(callback)
    .catch(err => alert('请求失败: ' + err));
}

function populateDbSelects(files) {
    const selectIds = ['addDb', 'delDb', 'updDb', 'viewGetDb'];
    selectIds.forEach(id => {
        const select = document.getElementById(id);
        if (!select) return;
        const currentVal = select.value;
        select.innerHTML = '';
        if (files.length === 0) {
            const opt = document.createElement('option');
            opt.value = '';
            opt.textContent = '（无 .db 文件）';
            select.appendChild(opt);
        } else {
            files.forEach(f => {
                const opt = document.createElement('option');
                opt.value = f;
                opt.textContent = f;
                select.appendChild(opt);
            });
            if (files.includes(currentVal)) {
                select.value = currentVal;
            } else {
                select.selectedIndex = 0;
            }
        }
    });
}

function refreshDbList() {
    post('/list', {}, function(data) {
        if (data.error) {
            const listEl = document.getElementById('listResult');
            if (listEl) {
                listEl.innerHTML = '<span class="error">' + data.error + '</span>';
            }
            return;
        }
        const files = data.files || [];
        populateDbSelects(files);
        const listEl = document.getElementById('listResult');
        if (listEl) {
            if (files.length === 0) {
                listEl.innerHTML = '当前目录没有 .db 文件';
            } else {
                let html = '<ul>';
                files.forEach(f => html += '<li>' + f + '</li>');
                html += '</ul>';
                listEl.innerHTML = html;
            }
        }
    });
}