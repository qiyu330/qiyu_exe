import axios from 'axios'

const api = axios.create({
    baseURL: '/api',
    timeout: 300000, // 5分钟超时，评价任务可能需要较长时间
})

// 添加响应拦截器，自动提取 response.data
api.interceptors.response.use(
    (response) => {
        // 直接返回 response.data，这样调用方可以直接访问 success、task_id 等字段
        return response.data
    },
    (error) => {
        // 处理错误响应
        console.error('API请求错误:', error)
        if (error.response) {
            // 服务器返回了错误状态码
            return Promise.reject(error.response.data || { success: false, error: '服务器错误' })
        } else if (error.request) {
            // 请求已发送但没有收到响应
            return Promise.reject({ success: false, error: '网络连接失败，请检查网络' })
        } else {
            // 请求配置出错
            return Promise.reject({ success: false, error: error.message })
        }
    }
)

// 提交滑坡易发性评价任务
export const submitLandslideEvaluation = (formData) => {
    return api.post('/landslide/evaluate', formData, {
        headers: {
            'Content-Type': 'multipart/form-data',
        },
    })
}

// 提交泥石流风险评价任务
export const submitDebrisFlowEvaluation = (formData) => {
    return api.post('/debris-flow/evaluate', formData, {
        headers: {
            'Content-Type': 'multipart/form-data',
        },
    })
}

// 查询任务状态
export const getTaskStatus = (taskId) => {
    return api.get(`/task/status/${taskId}`)
}

// 获取任务结果
export const getTaskResult = (taskId) => {
    return api.get(`/task/result/${taskId}`)
}

// 获取任务结果地图数据
export const getTaskResultMap = (taskId) => {
    return api.get(`/task/result/${taskId}/map`)
}

export default api
