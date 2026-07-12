# file_processor_task.py
import io
from file_processor import extract_text_from_bytes, parse_text_to_key_values, add_key_values_to_db
from task_manager import update_task_progress, update_task_result
import tempfile
import os
import sqlite3

def process_file_task(task_id, file_bytes, filename, db_name):
    """
    后台任务：接收文件字节流、文件名和数据库名
    """
    update_task_result(task_id, 'processing', message='开始处理文件...')
    try:
        # 1. 提取文字 (占20%)
        update_task_progress(task_id, 5, 100, '正在提取文字...')
        text = extract_text_from_bytes(file_bytes, filename)   # 新函数
        if not text:
            update_task_result(task_id, 'error', error='未能提取到有效文字')
            return
        update_task_progress(task_id, 20, 100, '文字提取完成，正在解析...')

        # 2. AI 解析 (占40%)
        key_value_list = parse_text_to_key_values(text)
        if not key_value_list:
            update_task_result(task_id, 'error', error='AI 未能解析出键值对')
            return
        total_items = len(key_value_list)
        update_task_progress(task_id, 40, 100, f'解析到 {total_items} 条数据，开始入库...')

        # 3. 入库 (占60%)
        def progress_callback(current, total):
            percent = 40 + int((current / total) * 60)
            update_task_progress(task_id, percent, 100, f'正在添加 {current}/{total}...')

        added, errors = add_key_values_to_db(db_name, key_value_list, progress_callback)

        result = {
            'message': f'添加完成，成功 {added} 条',
            'total': total_items,
            'errors': errors
        }
        update_task_result(task_id, 'completed', result=result, message='处理完成')
    except Exception as e:
        update_task_result(task_id, 'error', error=str(e), message='处理失败')

