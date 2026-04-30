<template>
  <div class="basemap-switcher" v-if="visible">
    <div class="switcher-header">
      <span class="header-title">地图底图</span>
      <el-button type="text" size="small" @click="$emit('close')" class="close-btn">
        <el-icon><Close /></el-icon>
      </el-button>
    </div>
    
    <div class="switcher-content">
      <div class="basemap-grid">
        <div 
          v-for="basemap in basemaps" 
          :key="basemap.id"
          class="basemap-item"
          :class="{ 'active': currentBasemap === basemap.id }"
          @click="switchBasemap(basemap.id)"
        >
          <div class="basemap-preview">
            <img :src="basemap.thumbnail" :alt="basemap.name" />
          </div>
          <div class="basemap-name">{{ basemap.name }}</div>
          <div class="basemap-check" v-if="currentBasemap === basemap.id">
            <el-icon><Check /></el-icon>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick } from 'vue'
import { Close, Check } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'

const props = defineProps({
  visible: {
    type: Boolean,
    default: false
  },
  viewer: {
    type: Object,
    default: null
  }
})

const emit = defineEmits(['close', 'basemap-changed'])

const currentBasemap = ref('cesium')

// 底图配置
const basemaps = ref([
  {
    id: 'cesium',
    name: 'Cesium 默认',
    thumbnail: 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTAwIiBoZWlnaHQ9IjEwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMTAwIiBoZWlnaHQ9IjEwMCIgZmlsbD0iIzRhOGJkNyIvPjx0ZXh0IHg9IjUwIiB5PSI1NSIgZm9udC1zaXplPSIxNCIgZmlsbD0id2hpdGUiIHRleHQtYW5jaG9yPSJtaWRkbGUiPkNlc2l1bTwvdGV4dD48L3N2Zz4=',
    type: 'cesium'
  },
  {
    id: 'amap-satellite',
    name: '高德卫星',
    thumbnail: 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTAwIiBoZWlnaHQ9IjEwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMTAwIiBoZWlnaHQ9IjEwMCIgZmlsbD0iIzJkNGEzZSIvPjx0ZXh0IHg9IjUwIiB5PSI1NSIgZm9udC1zaXplPSIxMiIgZmlsbD0id2hpdGUiIHRleHQtYW5jaG9yPSJtaWRkbGUiPumrmOW+t+WNq+aYnzwvdGV4dD48L3N2Zz4=',
    type: 'amap',
    url: 'https://webst02.is.autonavi.com/appmaptile?style=6&x={x}&y={y}&z={z}'
  },
  {
    id: 'amap-vector',
    name: '高德矢量',
    thumbnail: 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTAwIiBoZWlnaHQ9IjEwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMTAwIiBoZWlnaHQ9IjEwMCIgZmlsbD0iI2Y1ZjVmNSIvPjx0ZXh0IHg9IjUwIiB5PSI1NSIgZm9udC1zaXplPSIxMiIgZmlsbD0iIzMzMyIgdGV4dC1hbmNob3I9Im1pZGRsZSI+6auY5b636K+t6YePPC90ZXh0Pjwvc3ZnPg==',
    type: 'amap',
    url: 'https://webrd02.is.autonavi.com/appmaptile?lang=zh_cn&size=1&scale=1&style=8&x={x}&y={y}&z={z}'
  },
  {
    id: 'arcgis-satellite',
    name: 'ArcGIS 卫星',
    thumbnail: 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTAwIiBoZWlnaHQ9IjEwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMTAwIiBoZWlnaHQ9IjEwMCIgZmlsbD0iIzFhMzUyOCIvPjx0ZXh0IHg9IjUwIiB5PSI1NSIgZm9udC1zaXplPSIxMCIgZmlsbD0id2hpdGUiIHRleHQtYW5jaG9yPSJtaWRkbGUiPkFyY0dJUyDljavmmJ88L3RleHQ+PC9zdmc+',
    type: 'arcgis',
    url: 'https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'
  },
  {
    id: 'arcgis-street',
    name: 'ArcGIS 街道',
    thumbnail: 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTAwIiBoZWlnaHQ9IjEwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMTAwIiBoZWlnaHQ9IjEwMCIgZmlsbD0iI2VlZWVlZSIvPjx0ZXh0IHg9IjUwIiB5PSI1NSIgZm9udC1zaXplPSIxMCIgZmlsbD0iIzMzMyIgdGV4dC1hbmNob3I9Im1pZGRsZSI+QXJjR0lTIOihl+mBkzwvdGV4dD48L3N2Zz4=',
    type: 'arcgis',
    url: 'https://services.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}'
  }
])

// 当前自定义底图图层引用
let activeCustomLayer = null
// 默认底图引用
let defaultBaseLayer = null

onMounted(() => {
  if (props.viewer && props.viewer.imageryLayers.length > 0) {
    defaultBaseLayer = props.viewer.imageryLayers.get(0)
  }
})

// 切换底图
const switchBasemap = async (basemapId) => {
  if (!props.viewer) {
    ElMessage.warning('地图未初始化')
    return
  }

  const basemap = basemaps.value.find(b => b.id === basemapId)
  if (!basemap) return

  try {
    const Cesium = window.Cesium
    if (!Cesium) {
      ElMessage.error('Cesium 未加载')
      return
    }

    // 如果没有获取到默认底图，尝试获取一次
    if (!defaultBaseLayer && props.viewer.imageryLayers.length > 0) {
      defaultBaseLayer = props.viewer.imageryLayers.get(0)
    }

    if (basemap.type === 'cesium') {
      // 切换回默认底图
      if (defaultBaseLayer) {
        defaultBaseLayer.show = true
        // 确保默认底图在最底层
        try {
          props.viewer.imageryLayers.lowerToBottom(defaultBaseLayer)
        } catch (e) {
          console.warn('调整图层顺序失败:', e)
        }
      }
      
      // 延迟移除当前的自定义底图，避免在渲染过程中销毁图层
      if (activeCustomLayer && !activeCustomLayer.isDestroyed()) {
        const layerToRemove = activeCustomLayer
        activeCustomLayer = null
        
        // 先隐藏图层
        layerToRemove.show = false
        
        // 延迟销毁，给 Cesium 时间完成当前帧的渲染
        setTimeout(() => {
          try {
            if (!layerToRemove.isDestroyed()) {
              props.viewer.imageryLayers.remove(layerToRemove, true)
            }
          } catch (e) {
            console.warn('延迟移除图层时出错:', e)
          }
        }, 100)
      }

      currentBasemap.value = basemapId
      emit('basemap-changed', basemapId)
      // 使用 nextTick 延迟消息显示，避免递归更新
      nextTick(() => {
        ElMessage.success(`已切换到 ${basemap.name}`)
      })
      return
    }

    // 切换到自定义底图
    let imageryProvider

    if (basemap.type === 'amap' || basemap.type === 'arcgis') {
      imageryProvider = new Cesium.UrlTemplateImageryProvider({
        url: basemap.url,
        maximumLevel: 18
      })
    }

    if (imageryProvider) {
      // 添加新底图
      const newLayer = props.viewer.imageryLayers.addImageryProvider(imageryProvider)
      
      // 将新底图移到最底层
      try {
        props.viewer.imageryLayers.lowerToBottom(newLayer)
      } catch (e) {
        console.warn('调整图层顺序失败:', e)
      }

      // 隐藏默认底图
      if (defaultBaseLayer) {
        defaultBaseLayer.show = false
      }

      // 延迟移除旧的自定义底图，避免在渲染过程中销毁图层
      if (activeCustomLayer && !activeCustomLayer.isDestroyed()) {
        const oldLayer = activeCustomLayer
        // 先隐藏旧图层
        oldLayer.show = false
        
        // 延迟销毁
        setTimeout(() => {
          try {
            if (!oldLayer.isDestroyed()) {
              props.viewer.imageryLayers.remove(oldLayer, true)
            }
          } catch (e) {
            console.warn('延迟移除旧图层时出错:', e)
          }
        }, 100)
      }
      
      activeCustomLayer = newLayer
      currentBasemap.value = basemapId
      emit('basemap-changed', basemapId)
      // 使用 nextTick 延迟消息显示，避免递归更新
      nextTick(() => {
        ElMessage.success(`已切换到 ${basemap.name}`)
      })
    }
  } catch (error) {
    console.error('切换底图失败:', error)
    ElMessage.error('切换底图失败')
  }
}
</script>

<style scoped>
.basemap-switcher {
  position: absolute;
  bottom: 30px;
  left: 30px;
  width: 320px;
  max-height: 400px;
  background: rgba(255, 255, 255, 0.95);
  border-radius: 8px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.12);
  backdrop-filter: blur(10px);
  z-index: 150;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.map-theme-active .basemap-switcher {
  background: linear-gradient(180deg, rgba(200, 230, 255, 0.25) 0%, rgba(220, 240, 255, 0.18) 100%);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border: 1px solid rgba(100, 180, 255, 0.3);
  box-shadow: 0 8px 32px rgba(31, 38, 135, 0.15);
}

.switcher-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  border-bottom: 1px solid #ebeef5;
  background: rgba(64, 158, 255, 0.05);
}

.map-theme-active .switcher-header {
  border-bottom: 1px solid rgba(100, 180, 255, 0.3);
  background: rgba(64, 158, 255, 0.1);
}

.header-title {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.map-theme-active .header-title {
  color: #1a5a8e;
}

.close-btn {
  padding: 4px;
  color: #909399;
}

.close-btn:hover {
  color: #409EFF;
}

.switcher-content {
  flex: 1;
  overflow-y: auto;
  padding: 12px;
}

.basemap-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
}

.basemap-item {
  position: relative;
  cursor: pointer;
  border-radius: 6px;
  overflow: hidden;
  border: 2px solid transparent;
  transition: all 0.2s ease;
}

.basemap-item:hover {
  border-color: #409EFF;
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(64, 158, 255, 0.2);
}

.basemap-item.active {
  border-color: #409EFF;
  box-shadow: 0 4px 12px rgba(64, 158, 255, 0.3);
}

.basemap-preview {
  width: 100%;
  height: 80px;
  overflow: hidden;
  background: #f5f7fa;
}

.basemap-preview img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.basemap-name {
  padding: 8px;
  text-align: center;
  font-size: 12px;
  color: #606266;
  background: rgba(255, 255, 255, 0.9);
}

.map-theme-active .basemap-name {
  background: rgba(220, 240, 255, 0.5);
  color: #1a5a8e;
}

.basemap-check {
  position: absolute;
  top: 4px;
  right: 4px;
  width: 24px;
  height: 24px;
  background: #409EFF;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 14px;
}
</style>
