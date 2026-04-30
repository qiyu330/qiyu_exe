<template>
  <div class="sidebar-container">
    <!-- Logo区域 -->
    <div class="sidebar-logo">
      <div class="logo-icon">🌍</div>
    </div>
    
    <!-- 导航按钮 -->
    <div class="sidebar-nav">
      <div 
        v-for="item in navItems" 
        :key="item.key"
        class="nav-item"
        :class="{ active: activeKey === item.key }"
        @click="handleNavClick(item.key)"
        :title="item.title"
      >
        <div class="nav-icon">{{ item.icon }}</div>
      </div>
    </div>
    
    <!-- 底部设置按钮 -->
    <div class="sidebar-footer">
      <div class="nav-item" title="设置">
        <div class="nav-icon">⚙️</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'

const props = defineProps({
  activeKey: {
    type: String,
    default: 'dashboard'
  }
})

const emit = defineEmits(['change'])

const navItems = [
  { key: 'dashboard', icon: '📊', title: '数据面板' },
  { key: 'map', icon: '🗺️', title: '地图展示' },
  { key: 'landslide', icon: '⛰️', title: '滑坡易发性评价' },
  { key: 'debris-flow', icon: '🌊', title: '泥石流风险评价' },
  { key: 'data', icon: '📁', title: '数据管理' },
  { key: 'report', icon: '📋', title: '工作报告' },
]

const handleNavClick = (key) => {
  emit('change', key)
}
</script>

<style scoped>
.sidebar-container {
  width: 60px;
  height: 100vh;
  background: linear-gradient(180deg, #2563eb 0%, #1e40af 100%);
  display: flex;
  flex-direction: column;
  align-items: center;
  box-shadow: 2px 0 8px rgba(0, 0, 0, 0.1);
  position: relative;
  z-index: 1000;
}

.sidebar-logo {
  width: 100%;
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
  margin-bottom: 10px;
}

.logo-icon {
  font-size: 28px;
  cursor: pointer;
  transition: transform 0.3s ease;
}

.logo-icon:hover {
  transform: scale(1.1);
}

.sidebar-nav {
  flex: 1;
  width: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 10px 0;
  gap: 5px;
}

.nav-item {
  width: 44px;
  height: 44px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  border-radius: 12px;
  transition: all 0.3s ease;
  position: relative;
  background: rgba(255, 255, 255, 0.05);
  margin: 2px 0;
}

.nav-item:hover {
  background: rgba(255, 255, 255, 0.15);
  transform: translateX(2px);
}

.nav-item.active {
  background: rgba(255, 255, 255, 0.25);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}

.nav-item.active::before {
  content: '';
  position: absolute;
  left: -8px;
  top: 50%;
  transform: translateY(-50%);
  width: 4px;
  height: 24px;
  background: white;
  border-radius: 0 2px 2px 0;
}

.nav-icon {
  font-size: 20px;
  filter: drop-shadow(0 2px 4px rgba(0, 0, 0, 0.2));
}

.sidebar-footer {
  width: 100%;
  padding: 10px 0 20px;
  display: flex;
  flex-direction: column;
  align-items: center;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
}
</style>
