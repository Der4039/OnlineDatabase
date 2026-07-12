import os
import sqlite3
import json
import random
from flask import Flask, render_template, request, jsonify, redirect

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

# ----- 业务逻辑函数 -----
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

# API 路由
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

@app.route('/delete', methods=['POST'])
def delete():
    data = request.get_json()
    db_name = data.get('db_name', '')
    key = data.get('key', '')
    try:
        deleted = delete_key(db_name, key)
        return jsonify({'deleted': deleted})
    except Exception as e:
        return jsonify({'error': str(e)})

@app.route('/get', methods=['POST'])
def get_value():
    data = request.get_json()
    db_name = data.get('db_name', '')
    key = data.get('key', '')
    try:
        value = get_key_value(db_name, key)
        return jsonify({'value': value})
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

@app.route('/set', methods=['POST'])
def set_value():
    data = request.get_json()
    db_name = data.get('db_name', '')
    key = data.get('key', '')
    new_value = data.get('new_value', '')
    try:
        affected = SetKeyValue(db_name, key, new_value)
        return jsonify({'affected': affected})
    except Exception as e:
        return jsonify({'error': str(e)})

@app.route('/delete_db', methods=['POST'])
def delete_db():
    from db_delete import DatabaseDelete
    data = request.get_json()
    db_name = data.get('db_name', '')
    try:
        path = DatabaseDelete(db_name)
        return jsonify({'path': path})
    except Exception as e:
        return jsonify({'error': str(e)})

@app.route('/update_vis', methods=['POST'])
def update_vis():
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
        # 只选取 vis=0 的元素
        c.execute('SELECT key, value, vis FROM key_value WHERE vis = 0 ORDER BY RANDOM() LIMIT 1')
        row = c.fetchone()
        conn.close()
        if row is None:
            return jsonify({'error': '没有可见的元素（vis=0）'})
        key, value, vis = row   # 解包三个字段
        random_char = RandomGet(key) if key else ''
        return jsonify({'key': key, 'value': value, 'vis': vis, 'random_char': random_char})
    except Exception as e:
        return jsonify({'error': str(e)})
    
@app.route('/upload_file', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': '未上传文件'})
    file = request.files['file']
    db_name = request.form.get('db_name')
    if not db_name:
        return jsonify({'error': '未指定数据库'})

    try:
        # 1. 提取文字
        text = extract_text_from_file(file)
        if not text:
            return jsonify({'error': '未能提取到有效文字'})
        # 2. 调用 AI 解析
        key_value_list = parse_text_to_key_values(text)
        # 3. 批量添加
        added, errors = add_key_values_to_db(db_name, key_value_list)
        return jsonify({
            'message': f'添加完成，成功 {added} 条',
            'total': len(key_value_list),
            'errors': errors
        })
    except Exception as e:
        return jsonify({'error': str(e)})
    
@app.route('/upload_file_async', methods=['POST'])
def upload_file_async():
    if 'file' not in request.files:
        return jsonify({'error': '未上传文件'})
    file = request.files['file']
    db_name = request.form.get('db_name')
    if not db_name:
        return jsonify({'error': '未指定数据库'})

    # 提前读取文件内容到内存（字节流）
    file_bytes = file.read()          # bytes
    filename = file.filename

    task_id = str(uuid.uuid4())
    create_task(task_id)
    # 将字节流和文件名传给后台线程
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