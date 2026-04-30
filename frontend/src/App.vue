<template>
  <!-- 登录页面 -->
  <LoginView v-if="!isAuthenticated" @login-success="handleLoginSuccess" />
  
  <!-- 主应用布局 -->
  <div v-else class="app-layout">
    <!-- 左侧导航栏 -->
    <Sidebar :activeKey="activeMenu" @change="handleMenuSelect" />

    <!-- 右侧主内容区 -->
    <div class="main-content">
      <!-- 顶部栏 -->
      <div class="top-bar">
        <div class="page-title">{{ getPageTitle(activeMenu) }}</div>
        <div class="top-actions">
          <el-input
            v-model="searchQuery"
            placeholder="点击输入..."
            prefix-icon="Search"
            class="search-input"
          />
          <div class="user-profile">
            <el-dropdown @command="handleUserCommand">
              <el-avatar :size="32" icon="UserFilled" style="cursor: pointer;" />
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item disabled>
                    <span>{{ authStore.user?.username || '用户' }}</span>
                  </el-dropdown-item>
                  <el-dropdown-item divided command="logout">
                    <el-icon><SwitchButton /></el-icon>
                    退出登录
                  </el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>
        </div>
      </div>

      <!-- 内容区域 -->
      <div class="content-area">
        <!-- 仪表盘视图 -->
        <Dashboard v-if="activeMenu === 'dashboard'" />

        <!-- 数据管理视图 (全屏) -->
        <div v-if="activeMenu === 'data'" class="full-page-view">
           <el-card class="data-manager-card">
             <template #header>数据管理</template>
             <DataManager />
           </el-card>
        </div>

        <!-- 报告管理视图 -->
        <div v-if="activeMenu === 'report'" class="full-page-view">
          <ReportManager />
        </div>

        <!-- 地图容器 (用于地图、滑坡评价、泥石流评价) -->
        <div v-show="['map', 'landslide', 'debris-flow'].includes(activeMenu)" class="map-container">
          <MapView :show-dashboard="activeMenu === 'map'" />
          
          <!-- 悬浮功能面板 -->
          <div class="floating-panel" v-if="activeMenu !== 'map'">
             <LandslideEvaluation v-if="activeMenu === 'landslide'" />
             <DebrisFlowEvaluation v-if="activeMenu === 'debris-flow'" />
          </div>

          <!-- 地图模式下的统计小窗 (已集成到三维地图中，此处隐藏) -->
          <!-- <div class="map-stats-panel" v-if="activeMenu === 'map'">
            <Statistics />
          </div> -->
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { SwitchButton } from '@element-plus/icons-vue'
import Sidebar from './components/Sidebar.vue'
import Dashboard from './components/Dashboard.vue'
import MapView from './components/MapView.vue'
import DataManager from './components/DataManager.vue'
import Statistics from './components/Statistics.vue'
import LandslideEvaluation from './components/LandslideEvaluation.vue'
import DebrisFlowEvaluation from './components/DebrisFlowEvaluation.vue'
import LoginView from './components/LoginView.vue'
import ReportManager from './components/ReportManager.vue'
import { useAuthStore } from './stores/auth'
import { 
  measureThemeSwitch, 
  batchDOMUpdates, 
  detectBrowserCapabilities,
  logPerformanceMetrics 
} from './utils/performance.js'

// 认证状态
const authStore = useAuthStore()
const isAuthenticated = computed(() => authStore.isAuthenticated)

const activeMenu = ref('dashboard')
const searchQuery = ref('')

// 处理登录成功
const handleLoginSuccess = () => {
  // 登录成功后可以执行一些初始化操作
  console.info('用户登录成功')
}

// 处理用户下拉菜单命令
const handleUserCommand = (command) => {
  if (command === 'logout') {
    authStore.logout()
  }
}

// 计算属性：检测是否处于地图主题模式
const isMapThemeActive = computed(() => activeMenu.value === 'map')

// CSS 变量支持检测
const supportsCSSVariables = ref(true)

// Performance monitoring
const performanceMetrics = ref([])
const browserCapabilities = ref(null)

// 检测浏览器是否支持 CSS 变量
const detectCSSVariableSupport = () => {
  try {
    if (typeof window === 'undefined' || typeof document === 'undefined') {
      return false
    }
    
    // 检测 CSS.supports API
    if (window.CSS && window.CSS.supports) {
      return window.CSS.supports('--test-var', '0')
    }
    
    // 降级检测：尝试设置和读取 CSS 变量
    const testElement = document.createElement('div')
    testElement.style.setProperty('--test-var', 'test-value')
    const computedValue = getComputedStyle(testElement).getPropertyValue('--test-var')
    return computedValue === 'test-value'
  } catch (error) {
    console.warn('CSS variable support detection failed:', error)
    return false
  }
}

// 应用内联降级样式（当 CSS 变量不支持时）
const applyInlineThemeStyles = () => {
  try {
    if (!document.documentElement) return
    
    const root = document.documentElement
    const fallbackStyles = {
      backgroundColor: '#e8f4f8',
      color: '#1e5a8e'
    }
    
    Object.entries(fallbackStyles).forEach(([property, value]) => {
      root.style[property] = value
    })
    
    console.info('Applied inline fallback theme styles')
  } catch (error) {
    console.error('Failed to apply inline theme styles:', error)
  }
}

// 移除内联降级样式
const removeInlineThemeStyles = () => {
  try {
    if (!document.documentElement) return
    
    const root = document.documentElement
    root.style.backgroundColor = ''
    root.style.color = ''
    
    console.info('Removed inline fallback theme styles')
  } catch (error) {
    console.error('Failed to remove inline theme styles:', error)
  }
}

// 验证主题状态同步
const verifyThemeState = () => {
  try {
    if (typeof document === 'undefined') return true
    
    const hasThemeClass = document.documentElement.classList.contains('map-theme-active')
    const shouldHaveTheme = isMapThemeActive.value
    
    if (hasThemeClass !== shouldHaveTheme) {
      console.warn('Theme state mismatch detected. Syncing...', {
        hasThemeClass,
        shouldHaveTheme
      })
      
      // 强制同步状态
      if (shouldHaveTheme) {
        applyMapTheme()
      } else {
        removeMapTheme()
      }
      
      return false
    }
    
    return true
  } catch (error) {
    console.error('Theme state verification failed:', error)
    return false
  }
}

// 应用地图主题（增强错误处理和性能优化）
const applyMapTheme = async () => {
  try {
    // 检查 DOM 可用性
    if (typeof document === 'undefined' || !document.documentElement) {
      console.warn('Document not available for theme application')
      return
    }
    
    // 检查 classList API 支持
    if (!document.documentElement.classList) {
      console.warn('classList API not supported, using fallback')
      if (supportsCSSVariables.value) {
        applyInlineThemeStyles()
      }
      return
    }
    
    // Use requestAnimationFrame for batched DOM updates
    await batchDOMUpdates(() => {
      // 应用主题类
      document.documentElement.classList.add('map-theme-active')
      
      // 如果不支持 CSS 变量，应用降级样式
      if (!supportsCSSVariables.value) {
        console.info('CSS variables not supported, applying inline styles')
        applyInlineThemeStyles()
      }
    })
    
    // 验证主题已成功应用
    const applied = document.documentElement.classList.contains('map-theme-active')
    if (!applied) {
      console.error('Theme class application failed, retrying...')
      // 重试一次
      setTimeout(() => {
        document.documentElement.classList.add('map-theme-active')
      }, 50)
    }
  } catch (error) {
    console.error('Failed to apply map theme:', error)
    // 尝试降级方案
    try {
      if (supportsCSSVariables.value) {
        applyInlineThemeStyles()
      }
    } catch (fallbackError) {
      console.error('Fallback theme application also failed:', fallbackError)
    }
  }
}

// 移除地图主题（增强错误处理和性能优化）
const removeMapTheme = async () => {
  try {
    // 检查 DOM 可用性
    if (typeof document === 'undefined' || !document.documentElement) {
      console.warn('Document not available for theme removal')
      return
    }
    
    // 检查 classList API 支持
    if (!document.documentElement.classList) {
      console.warn('classList API not supported, using fallback')
      removeInlineThemeStyles()
      return
    }
    
    // Use requestAnimationFrame for batched DOM updates
    await batchDOMUpdates(() => {
      // 移除主题类
      document.documentElement.classList.remove('map-theme-active')
      
      // 如果使用了降级样式，也要移除
      if (!supportsCSSVariables.value) {
        removeInlineThemeStyles()
      }
    })
    
    // 验证主题已成功移除
    const removed = !document.documentElement.classList.contains('map-theme-active')
    if (!removed) {
      console.error('Theme class removal failed, retrying...')
      // 重试一次
      setTimeout(() => {
        document.documentElement.classList.remove('map-theme-active')
      }, 50)
    }
  } catch (error) {
    console.error('Failed to remove map theme:', error)
    // 尝试降级方案
    try {
      removeInlineThemeStyles()
    } catch (fallbackError) {
      console.error('Fallback theme removal also failed:', fallbackError)
    }
  }
}

// 监听 activeMenu 变化，自动切换主题（带性能监控）
watch(activeMenu, async (newValue, oldValue) => {
  if (newValue === 'map') {
    // Measure performance of theme application
    const metrics = await measureThemeSwitch(applyMapTheme, 'Map Theme')
    performanceMetrics.value.push(metrics)
    logPerformanceMetrics(metrics)
    
    // 延迟验证主题状态
    setTimeout(() => {
      verifyThemeState()
    }, 100)
  } else if (oldValue === 'map') {
    // Measure performance of theme removal
    const metrics = await measureThemeSwitch(removeMapTheme, 'Default Theme')
    performanceMetrics.value.push(metrics)
    logPerformanceMetrics(metrics)
    
    // 延迟验证主题状态
    setTimeout(() => {
      verifyThemeState()
    }, 100)
  }
}, { immediate: true })

// 组件挂载时初始化和验证
onMounted(() => {
  // 检查认证状态（从sessionStorage恢复）
  authStore.checkAuth()
  
  // Detect browser capabilities
  browserCapabilities.value = detectBrowserCapabilities()
  console.info('Browser Capabilities:', browserCapabilities.value)
  
  // 检测 CSS 变量支持
  supportsCSSVariables.value = detectCSSVariableSupport()
  
  if (!supportsCSSVariables.value) {
    console.warn('CSS variables not supported in this browser. Fallback styles will be used.')
  }
  
  // Log compatibility warnings
  if (!browserCapabilities.value.cssVariables) {
    console.warn('⚠️ CSS Variables not supported - using fallback styles')
  }
  if (!browserCapabilities.value.cssTransitions) {
    console.warn('⚠️ CSS Transitions not supported - theme changes will be instant')
  }
  if (!browserCapabilities.value.willChange) {
    console.warn('⚠️ will-change not supported - performance may be reduced')
  }
  
  // 应用初始主题状态
  if (isMapThemeActive.value) {
    applyMapTheme()
  } else {
    removeMapTheme()
  }
  
  // 验证主题状态
  setTimeout(() => {
    verifyThemeState()
  }, 200)
})

const handleMenuSelect = (key) => {
  activeMenu.value = key
}

const getPageTitle = (key) => {
  const titles = {
    dashboard: '系统概览',
    map: '地图展示',
    landslide: '滑坡易发性评价',
    'debris-flow': '泥石流风险评价',
    data: '数据管理',
    report: '工作报告管理'
  }
  return titles[key] || '地质灾害评价系统'
}
</script>

<style scoped>
.app-layout {
  display: flex;
  width: 100vw;
  height: 100vh;
  overflow: hidden;
  background-color: #f0f2f5;
}

.main-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.top-bar {
  height: 60px;
  background: rgb(55, 91, 220);
  border-bottom: 1px solid #e6e6e6;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
  box-shadow: 0 1px 4px rgba(0,0,0,0.05);
  z-index: 10;
}

.page-title {
  font-size: 18px;
  font-weight: bold;
  color: #fcfcfc;
}

.top-actions {
  display: flex;
  align-items: center;
  gap: 20px;
}

.search-input {
  width: 200px;
}

.content-area {
  flex: 1;
  position: relative;
  overflow: hidden;
}

.map-container {
  width: 100%;
  height: 100%;
  position: relative;
}

.floating-panel {
  position: absolute;
  top: 20px;
  left: 20px;
  width: 350px;
  max-height: calc(100% - 40px);
  overflow-y: auto;
  z-index: 1000;
  background: white;
  border-radius: 4px;
  box-shadow: 0 2px 12px 0 rgba(0,0,0,0.1);
}

.map-stats-panel {
  position: absolute;
  top: 20px;
  right: 20px;
  width: 300px;
  z-index: 1000;
}

.full-page-view {
  padding: 20px;
  height: 100%;
  box-sizing: border-box;
  overflow-y: auto;
}

.data-manager-card {
  height: 100%;
}
</style>