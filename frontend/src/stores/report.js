import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

const API_BASE = '/api'

export const useReportStore = defineStore('report', () => {
    const reports = ref([])
    const loading = ref(false)
    const currentReport = ref(null)

    // 获取报告列表
    const fetchReports = async (filters = {}) => {
        loading.value = true
        try {
            const params = new URLSearchParams()
            if (filters.startTime) params.append('start_time', filters.startTime)
            if (filters.endTime) params.append('end_time', filters.endTime)
            if (filters.category) params.append('category', filters.category)
            if (filters.level) params.append('level', filters.level)
            
            const queryString = params.toString()
            const url = `${API_BASE}/reports${queryString ? '?' + queryString : ''}`
            
            const response = await fetch(url)
            const data = await response.json()
            
            if (data.success) {
                reports.value = data.data || []
                return true
            }
            console.error('获取报告列表失败:', data.error)
            return false
        } catch (error) {
            console.error('获取报告列表失败:', error)
            return false
        } finally {
            loading.value = false
        }
    }

    // 获取单个报告
    const getReport = async (id) => {
        loading.value = true
        try {
            const response = await fetch(`${API_BASE}/reports/${id}`)
            const data = await response.json()
            
            if (data.success) {
                currentReport.value = data.data
                return data.data
            }
            console.error('获取报告详情失败:', data.error)
            return null
        } catch (error) {
            console.error('获取报告详情失败:', error)
            return null
        } finally {
            loading.value = false
        }
    }

    // 创建报告
    const createReport = async (reportData) => {
        loading.value = true
        try {
            const response = await fetch(`${API_BASE}/reports`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(reportData)
            })
            const data = await response.json()
            
            if (data.success) {
                // 刷新列表
                await fetchReports()
                return data.data
            }
            console.error('创建报告失败:', data.error)
            return null
        } catch (error) {
            console.error('创建报告失败:', error)
            return null
        } finally {
            loading.value = false
        }
    }

    // 更新报告
    const updateReport = async (id, reportData) => {
        loading.value = true
        try {
            const response = await fetch(`${API_BASE}/reports/${id}`, {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(reportData)
            })
            const data = await response.json()
            
            if (data.success) {
                // 更新本地列表中的报告
                const index = reports.value.findIndex(r => r.id === id)
                if (index >= 0) {
                    reports.value[index] = { ...reports.value[index], ...reportData }
                }
                return true
            }
            console.error('更新报告失败:', data.error)
            return false
        } catch (error) {
            console.error('更新报告失败:', error)
            return false
        } finally {
            loading.value = false
        }
    }

    // 删除报告
    const deleteReport = async (id) => {
        loading.value = true
        try {
            const response = await fetch(`${API_BASE}/reports/${id}`, {
                method: 'DELETE'
            })
            const data = await response.json()
            
            if (data.success) {
                // 从本地列表中移除
                reports.value = reports.value.filter(r => r.id !== id)
                return true
            }
            console.error('删除报告失败:', data.error)
            return false
        } catch (error) {
            console.error('删除报告失败:', error)
            return false
        } finally {
            loading.value = false
        }
    }

    // 计算持续时间
    const calculateDuration = (startTime, endTime) => {
        if (!startTime || !endTime) return '-'
        const start = new Date(startTime)
        const end = new Date(endTime)
        const diffMs = end - start
        
        if (diffMs < 0) return '-'
        
        const hours = Math.floor(diffMs / (1000 * 60 * 60))
        const minutes = Math.floor((diffMs % (1000 * 60 * 60)) / (1000 * 60))
        
        if (hours > 24) {
            const days = Math.floor(hours / 24)
            const remainingHours = hours % 24
            return `${days}天${remainingHours}小时`
        }
        return `${hours}小时${minutes}分钟`
    }

    return {
        reports,
        loading,
        currentReport,
        fetchReports,
        getReport,
        createReport,
        updateReport,
        deleteReport,
        calculateDuration
    }
})
