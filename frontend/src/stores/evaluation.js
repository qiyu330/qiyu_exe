import { defineStore } from 'pinia'
import { ref } from 'vue'
import {
    submitLandslideEvaluation,
    submitDebrisFlowEvaluation,
    getTaskStatus,
    getTaskResult,
} from '@/api/evaluation'

export const useEvaluationStore = defineStore('evaluation', () => {
    const tasks = ref([])
    const currentTask = ref(null)
    const loading = ref(false)

    // 提交滑坡评价任务
    const submitLandslideTask = async (formData) => {
        loading.value = true
        try {
            const response = await submitLandslideEvaluation(formData)
            if (response.success) {
                const task = {
                    id: response.task_id,
                    type: 'landslide',
                    status: 'pending',
                    progress: 0,
                    result: null,
                    createdAt: new Date(),
                }
                tasks.value.push(task)
                currentTask.value = task
                return task
            }
            return null
        } catch (error) {
            console.error('提交滑坡评价任务失败:', error)
            return null
        } finally {
            loading.value = false
        }
    }

    // 提交泥石流评价任务
    const submitDebrisFlowTask = async (formData) => {
        loading.value = true
        try {
            const response = await submitDebrisFlowEvaluation(formData)
            if (response.success) {
                const task = {
                    id: response.task_id,
                    type: 'debris_flow',
                    status: 'pending',
                    progress: 0,
                    result: null,
                    createdAt: new Date(),
                }
                tasks.value.push(task)
                currentTask.value = task
                return task
            }
            return null
        } catch (error) {
            console.error('提交泥石流评价任务失败:', error)
            return null
        } finally {
            loading.value = false
        }
    }

    // 查询任务状态
    const checkTaskStatus = async (taskId) => {
        try {
            const response = await getTaskStatus(taskId)
            if (response.success) {
                const task = tasks.value.find((t) => t.id === taskId)
                if (task) {
                    task.status = response.status
                    task.progress = response.progress || 0
                    task.message = response.message
                }
                return response
            }
            return null
        } catch (error) {
            console.error('查询任务状态失败:', error)
            return null
        }
    }

    // 获取任务结果
    const fetchTaskResult = async (taskId) => {
        try {
            const response = await getTaskResult(taskId)
            if (response.success) {
                const task = tasks.value.find((t) => t.id === taskId)
                if (task) {
                    task.result = response.result
                    task.status = 'completed'
                }
                return response.result
            }
            return null
        } catch (error) {
            console.error('获取任务结果失败:', error)
            return null
        }
    }

    // 轮询任务状态
    const pollTaskStatus = async (taskId, interval = 2000) => {
        return new Promise((resolve, reject) => {
            const poll = setInterval(async () => {
                const status = await checkTaskStatus(taskId)
                if (status) {
                    if (status.status === 'completed') {
                        clearInterval(poll)
                        const result = await fetchTaskResult(taskId)
                        resolve(result)
                    } else if (status.status === 'failed') {
                        clearInterval(poll)
                        reject(new Error(status.message || '任务执行失败'))
                    }
                }
            }, interval)
        })
    }

    return {
        tasks,
        currentTask,
        loading,
        submitLandslideTask,
        submitDebrisFlowTask,
        checkTaskStatus,
        fetchTaskResult,
        pollTaskStatus,
    }
})
