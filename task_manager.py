# task_manager.py
import threading

# 全局任务存储
tasks = {}
# 格式: { task_id: { 'status': 'pending', 'progress': 0, 'total': 0, 'message': '', 'result': None, 'error': None } }
tasks_lock = threading.Lock()  # 线程安全锁（可选）

def update_task_progress(task_id, current, total, message=''):
    """更新任务进度，线程安全"""
    with tasks_lock:
        if task_id in tasks:
            tasks[task_id]['progress'] = current
            tasks[task_id]['total'] = total
            tasks[task_id]['message'] = message

def get_task_status(task_id):
    """获取任务状态，返回字典或 None"""
    with tasks_lock:
        return tasks.get(task_id)

def create_task(task_id, initial_status='pending'):
    """创建新任务记录"""
    with tasks_lock:
        tasks[task_id] = {
            'status': initial_status,
            'progress': 0,
            'total': 0,
            'message': '任务已创建',
            'result': None,
            'error': None
        }

def update_task_result(task_id, status, result=None, error=None, message=''):
    """更新任务最终结果"""
    with tasks_lock:
        if task_id in tasks:
            tasks[task_id]['status'] = status
            if result is not None:
                tasks[task_id]['result'] = result
            if error is not None:
                tasks[task_id]['error'] = error
            if message:
                tasks[task_id]['message'] = message