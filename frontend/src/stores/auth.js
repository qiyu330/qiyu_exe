import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useAuthStore = defineStore('auth', () => {
    // 状态
    const isAuthenticated = ref(false)
    const user = ref(null)

    // 硬编码的有效凭据
    const VALID_USERNAME = 'adminqyy'
    const VALID_PASSWORD = '123456'

    // 登录
    const login = (username, password) => {
        // 验证凭据
        if (username === VALID_USERNAME && password === VALID_PASSWORD) {
            isAuthenticated.value = true
            user.value = {
                username: username,
                isAdmin: true
            }
            // 保存到sessionStorage以保持会话
            sessionStorage.setItem('auth', JSON.stringify({
                isAuthenticated: true,
                user: user.value
            }))
            return { success: true }
        }
        return { success: false, message: '用户名或密码错误' }
    }

    // 登出
    const logout = () => {
        isAuthenticated.value = false
        user.value = null
        sessionStorage.removeItem('auth')
    }

    // 检查认证状态（从sessionStorage恢复）
    const checkAuth = () => {
        const authData = sessionStorage.getItem('auth')
        if (authData) {
            try {
                const parsed = JSON.parse(authData)
                if (parsed.isAuthenticated && parsed.user) {
                    isAuthenticated.value = true
                    user.value = parsed.user
                    return true
                }
            } catch (e) {
                console.error('解析认证数据失败:', e)
            }
        }
        return false
    }

    return {
        isAuthenticated,
        user,
        login,
        logout,
        checkAuth
    }
})
