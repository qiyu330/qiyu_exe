import os
import uuid
import json
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from threading import Lock

class TaskManager:
    """任务管理器 - 使用线程池管理评价任务"""
    
    def __init__(self, max_workers=2):
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        self.tasks = {}
        self.lock = Lock()
        self.results_dir = 'task_results'
        os.makedirs(self.results_dir, exist_ok=True)
    
    def create_task(self, task_type):
        """创建新任务"""
        task_id = str(uuid.uuid4())
        task = {
            'id': task_id,
            'type': task_type,
            'status': 'pending',
            'progress': 0,
            'message': '任务已创建',
            'created_at': datetime.now().isoformat(),
            'result': None,
            'error': None
        }
        
        with self.lock:
            self.tasks[task_id] = task
        
        return task_id
    
    def update_task(self, task_id, **kwargs):
        """更新任务状态"""
        with self.lock:
            if task_id in self.tasks:
                self.tasks[task_id].update(kwargs)
    
    def get_task(self, task_id):
        """获取任务信息"""
        with self.lock:
            return self.tasks.get(task_id)
    
    def submit_task(self, task_id, func, *args, **kwargs):
        """提交任务到线程池执行"""
        def wrapped_func():
            try:
                self.update_task(task_id, status='running', progress=5, message='任务执行中...')
                result = func(*args, **kwargs)
                
                # 保存结果到文件
                result_file = os.path.join(self.results_dir, f'{task_id}.json')
                with open(result_file, 'w', encoding='utf-8') as f:
                    json.dump(result, f, ensure_ascii=False, indent=2)
                
                self.update_task(
                    task_id,
                    status='completed',
                    progress=100,
                    message='任务完成',
                    result=result
                )
            except Exception as e:
                self.update_task(
                    task_id,
                    status='failed',
                    progress=0,
                    message=f'任务失败: {str(e)}',
                    error=str(e)
                )
        
        self.executor.submit(wrapped_func)
    
    def get_result(self, task_id):
        """获取任务结果"""
        task = self.get_task(task_id)
        if not task:
            return None
        
        if task['status'] == 'completed':
            # 从文件读取结果
            result_file = os.path.join(self.results_dir, f'{task_id}.json')
            if os.path.exists(result_file):
                with open(result_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        
        return task.get('result')

# 全局任务管理器实例
task_manager = TaskManager(max_workers=2)
