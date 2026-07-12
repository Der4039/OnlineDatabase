import os
import sqlite3
import json
import random
from flask import Flask, render_template, request, jsonify, redirect, g
from db_spawner import DatabaseSpawn
from db_finder import DatabseFind
from ele_add import ElementAdd
from ele_delete import ElementDelete
from ele_set import SetKeyValue
from ele_get_all import GetAllKeys
from ele_update_vis import UpdateVis
from random_get import RandomGet
from file_processor import extract_text_from_bytes, parse_text_to_key_values, add_key_values_to_db
import uuid
import threading
from task_manager import tasks, create_task, get_task_status, update_task_result
from file_processor_task import process_file_task

app = Flask(__name__)

# ----- 从环境变量读取特权 IP -----
PRIVILEGED_IPS = set()
for env_var in ['administor1', 'administor2']:
    ip = os.environ.get(env_var)
    if ip:
        PRIVILEGED_IPS.add(ip)

# ----- 获取客户端真实 IP（适配 Cloudflare Tunnel） -----
def get_real_client_ip():
    """从 Cloudflare 的 CF-Connecting-IP 头获取真实 IP，若无则回退"""
    cf_ip = request.headers.get('CF-Connecting-IP')
    if cf_ip:
        return cf_ip
    # 兼容其他代理
    forwarded = request.headers.get('X-Forwarded-For')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return request.remote_addr

# ----- 请求钩子：注入权限等级 -----
@app.before_request
def before_request():
    client_ip = get_real_client_ip()
    g.client_ip = client_ip
    g.user_level = 2 if client_ip in PRIVILEGED_IPS else 1

# ----- 上下文处理器：模板可直接使用 user_level -----
@app.context_processor
def inject_user_level():
    return dict(user_level=g.get('user_level', 1), client_ip=g.get('client_ip', 'unknown'))

# ----- 业务逻辑函数（保持不变） -----
def get_db_list():
    try:
        return DatabseFind()
    except Exception as e:
        raise RuntimeError(f"获取数据库列表失败: {str(e)}")

def create_database(db_name):
    if not db_name or not db_name.strip():
        raise ValueError("数据库名不能为空")
    return DatabaseSpawn(db_name.strip())

def add_key_value(db_name, key, value):
    if not db_name or not key or value is None:
        raise ValueError("请填写完整字段")
    return ElementAdd(db_name, {key: value})

def delete_key(db_name, key):
    if not db_name or not key:
        raise ValueError("请填写完整字段")
    return ElementDelete(db_name, key)

def get_key_value(db_name, key):
    if not db_name or not key:
        raise ValueError("请填写完整字段")
    if not db_name.endswith('.db'):
        db_name += '.db'
    db_path = os.path.join(os.getcwd(), db_name)
    if not os.path.isfile(db_path):
        raise FileNotFoundError(f"数据库文件 '{db_name}' 不存在")
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute('SELECT value FROM key_value WHERE key = ?', (key,))
    row = c.fetchone()
    conn.close()
    return row[0] if row else None

# ----- 路由 -----
@app.route('/')
def index():
    return redirect('/modify')

@app.route('/modify')
def modify():
    return render_template('modify.html')

@app.route('/view')
def view():
    return render_template('view.html')

# API 路由（公开部分）
@app.route('/list', methods=['POST'])
def list_dbs():
    try:
        files = get_db_list()
        return jsonify({'files': files})
    except Exception as e:
        return jsonify({'error': str(e)})

@app.route('/spawn', methods=['POST'])
def spawn():
    data = request.get_json()
    db_name = data.get('db_name', '')
    try:
        path = create_database(db_name)
        return jsonify({'path': path})
    except Exception as e:
        return jsonify({'error': str(e)})

@app.route('/add', methods=['POST'])
def add():
    data = request.get_json()
    db_name = data.get('db_name', '')
    key = data.get('key', '')
    value = data.get('value', '')
    try:
        affected = add_key_value(db_name, key, value)
        return jsonify({'affected': affected})
    except Exception as e:
        return jsonify({'error': str(e)})

@app.route('/get_all', methods=['POST'])
def get_all():
    data = request.get_json()
    db_name = data.get('db_name', '')
    try:
        items = GetAllKeys(db_name)
        return jsonify({'items': items})
    except Exception as e:
        return jsonify({'error': str(e)})

@app.route('/random_pick', methods=['POST'])
def random_pick():
    data = request.get_json()
    db_name = data.get('db_name', '')
    if not db_name:
        return jsonify({'error': '数据库名不能为空'})
    if not db_name.endswith('.db'):
        db_name += '.db'
    db_path = os.path.join(os.getcwd(), db_name)
    if not os.path.isfile(db_path):
        return jsonify({'error': f'数据库文件 "{db_name}" 不存在'})

    try:
        conn = sqlite3.connect(db_path)
        c = conn.cursor()
        c.execute('SELECT key, value, vis FROM key_value WHERE vis = 0 ORDER BY RANDOM() LIMIT 1')
        row = c.fetchone()
        conn.close()
        if row is None:
            return jsonify({'error': '没有可见的元素（vis=0）'})
        key, value, vis = row
        random_char = RandomGet(key) if key else ''
        return jsonify({'key': key, 'value': value, 'vis': vis, 'random_char': random_char})
    except Exception as e:
        return jsonify({'error': str(e)})

# ----- 敏感路由：需要 Level 2 权限 -----
@app.route('/delete', methods=['POST'])
def delete():
    if g.user_level != 2:
        return jsonify({'error': '权限不足，仅特权用户可删除'}), 403
    data = request.get_json()
    db_name = data.get('db_name', '')
    key = data.get('key', '')
    try:
        deleted = delete_key(db_name, key)
        return jsonify({'deleted': deleted})
    except Exception as e:
        return jsonify({'error': str(e)})

@app.route('/delete_db', methods=['POST'])
def delete_db():
    if g.user_level != 2:
        return jsonify({'error': '权限不足，仅特权用户可删除数据库'}), 403
    from db_delete import DatabaseDelete
    data = request.get_json()
    db_name = data.get('db_name', '')
    try:
        path = DatabaseDelete(db_name)
        return jsonify({'path': path})
    except Exception as e:
        return jsonify({'error': str(e)})

@app.route('/set', methods=['POST'])
def set_value():
    if g.user_level != 2:
        return jsonify({'error': '权限不足，仅特权用户可修改值'}), 403
    data = request.get_json()
    db_name = data.get('db_name', '')
    key = data.get('key', '')
    new_value = data.get('new_value', '')
    try:
        affected = SetKeyValue(db_name, key, new_value)
        return jsonify({'affected': affected})
    except Exception as e:
        return jsonify({'error': str(e)})

@app.route('/update_vis', methods=['POST'])
def update_vis():
    if g.user_level != 2:
        return jsonify({'error': '权限不足，仅特权用户可修改可见性'}), 403
    data = request.get_json()
    db_name = data.get('db_name', '')
    key = data.get('key', '')
    vis = data.get('vis')
    if vis is None:
        return jsonify({'error': '缺少 vis 参数'})
    try:
        affected = UpdateVis(db_name, key, int(vis))
        return jsonify({'affected': affected})
    except Exception as e:
        return jsonify({'error': str(e)})

# ----- 文件上传（普通用户允许） -----
@app.route('/upload_file_async', methods=['POST'])
def upload_file_async():
    if 'file' not in request.files:
        return jsonify({'error': '未上传文件'})
    file = request.files['file']
    db_name = request.form.get('db_name')
    if not db_name:
        return jsonify({'error': '未指定数据库'})

    file_bytes = file.read()
    filename = file.filename

    task_id = str(uuid.uuid4())
    create_task(task_id)
    thread = threading.Thread(target=process_file_task, args=(task_id, file_bytes, filename, db_name))
    thread.daemon = True
    thread.start()
    return jsonify({'task_id': task_id})

@app.route('/progress/<task_id>', methods=['GET'])
def get_progress(task_id):
    task = get_task_status(task_id)
    if not task:
        return jsonify({'error': '任务不存在'}), 404
    return jsonify({
        'status': task['status'],
        'progress': task['progress'],
        'total': task['total'],
        'message': task['message'],
        'result': task['result'],
        'error': task['error']
    })

if __name__ == '__main__':
    print("启动 Web 界面，请访问 http://127.0.0.1:5000")
    app.run(debug=True, host='127.0.0.1', port=5000)
