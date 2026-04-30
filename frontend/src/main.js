import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import 'leaflet/dist/leaflet.css'
import './style.css'
import App from './App.vue'

// 检测 CSS 变量支持并加载降级样式
const detectAndLoadFallback = () => {
  try {
    // 检测 CSS.supports API
    const supportsCSSVariables = window.CSS && 
      window.CSS.supports && 
      window.CSS.supports('--test-var', '0')
    
    if (!supportsCSSVariables) {
      console.warn('CSS variables not supported. Loading fallback stylesheet...')
      
      // 动态加载降级样式表
      const link = document.createElement('link')
      link.rel = 'stylesheet'
      link.href = '/src/style-fallback.css'
      link.onerror = () => {
        console.error('Failed to load fallback stylesheet')
      }
      link.onload = () => {
        console.info('Fallback stylesheet loaded successfully')
      }
      document.head.appendChild(link)
    } else {
      console.info('CSS variables are supported')
    }
  } catch (error) {
    console.error('Error detecting CSS variable support:', error)
  }
}

// 在应用挂载前检测并加载降级样式
detectAndLoadFallback()

const app = createApp(App)
const pinia = createPinia()

app.use(pinia)
app.use(ElementPlus)
app.mount('#app')
