<template>
  <div class="map-container">
    <div id="cesiumContainer" ref="cesiumContainer"></div>
    
    <!-- Risk Legend for Debris Flow -->
    <div class="risk-legend" v-if="showRiskLegend">
      <div class="legend-title">泥石流风险等级</div>
      <div class="legend-items">
        <div class="legend-item">
          <span class="legend-color" style="background-color: #1f8873f7"></span>
          <span class="legend-label">极低风险</span>
        </div>
        <div class="legend-item">
          <span class="legend-color" style="background-color: #2ed573"></span>
          <span class="legend-label">低风险</span>
        </div>
        <div class="legend-item">
          <span class="legend-color" style="background-color: #ffa502"></span>
          <span class="legend-label">中风险</span>
        </div>
        <div class="legend-item">
          <span class="legend-color" style="background-color: #ff4757"></span>
          <span class="legend-label">高风险</span>
        </div>
        <div class="legend-item">
          <span class="legend-color" style="background-color: #d63031"></span>
          <span class="legend-label">极高风险</span>
        </div>
      </div>
    </div>
    
    <!-- Landslide Susceptibility Legend -->
    <div class="landslide-legend" v-if="showLandslideLegend" :style="{ bottom: showRiskLegend ? '220px' : '30px' }">
      <div class="legend-title">滑坡易发性等级</div>
      <div class="legend-items">
        <div class="legend-item">
          <span class="legend-color" style="background-color: #00b894"></span>
          <span class="legend-label">极低易发</span>
        </div>
        <div class="legend-item">
          <span class="legend-color" style="background-color: #2ed573"></span>
          <span class="legend-label">低易发</span>
        </div>
        <div class="legend-item">
          <span class="legend-color" style="background-color: #ffa502"></span>
          <span class="legend-label">中易发</span>
        </div>
        <div class="legend-item">
          <span class="legend-color" style="background-color: #ff4757"></span>
          <span class="legend-label">高易发</span>
        </div>
        <div class="legend-item">
          <span class="legend-color" style="background-color: #d63031"></span>
          <span class="legend-label">极高易发</span>
        </div>
      </div>
    </div>
    
    <!-- Header Weather Widget -->
    <div class="map-header" v-if="showOverlays">
      <div class="weather-info">
        <span class="weather-icon">⛅</span>
        <span class="weather-temp">23°C</span>
        <span class="weather-detail">多云</span>
      </div>
      <div class="header-title">地质灾害监测预警平台</div>
      <div class="time-info">
        <span class="date">{{ currentDate }}</span>
        <span class="time">{{ currentTime }}</span>
        <span class="week">{{ currentWeek }}</span>
      </div>
    </div>

    <!-- Left Panel -->
    <div class="overlay-panel left-panel" v-if="showOverlays">
      <div class="panel-header">核心评价指标</div>
      <div class="panel-content">
        <div class="stat-card">
          <div class="stat-title text-secondary-gray">当前滑坡隐患点</div>
          <div class="stat-value text-value-red">{{ statistics.total }} <span class="unit text-secondary-gray">个</span></div>
          <div class="stat-trend text-secondary-gray">
            较昨日 <span class="text-value-green">↑ 12.5%</span>
          </div>
        </div>
        
        <div class="chart-box">
          <div class="chart-title text-value-blue">风险等级占比</div>
          <div ref="riskPieRef" class="chart-container"></div>
        </div>

        <div class="chart-box">
          <div class="chart-title text-value-blue">近期预警趋势</div>
          <div ref="trendLineRef" class="chart-container"></div>
        </div>
      </div>
    </div>

    <!-- Right Panel -->
    <div class="overlay-panel right-panel" v-if="showOverlays">
      <div class="panel-header">关键监测数据</div>
      <div class="panel-content">
        <div class="stat-row">
          <div class="stat-item">
            <div class="label text-secondary-gray">今日预警</div>
            <div class="value text-value-red">15</div>
          </div>
          <div class="stat-item">
            <div class="label text-secondary-gray">已处置</div>
            <div class="value text-value-green">12</div>
          </div>
          <div class="stat-item">
            <div class="label text-secondary-gray">处置率</div>
            <div class="value text-value-blue">80%</div>
          </div>
        </div>

        <div class="chart-box">
          <div class="chart-title text-value-blue">各区域风险统计</div>
          <div ref="districtBarRef" class="chart-container"></div>
        </div>
        
        <div class="alert-list">
          <div class="list-title text-value-blue">实时告警列表</div>
          <div class="list-item" v-for="(alert, index) in alerts" :key="index">
            <div class="alert-time text-secondary-gray">{{ alert.time }}</div>
            <div class="alert-content">{{ alert.content }}</div>
            <div class="alert-status" :class="alert.level">{{ alert.status }}</div>
          </div>
        </div>
      </div>
    </div>

    <!-- Map Controls (Optional, keeping it minimal) -->
    <div class="map-tools">
      <div class="map-toolbar">
        <div class="tool-item" @click="flyHome" title="复位">
          <div class="tool-icon-box" style="color: #409EFF; border-color: rgba(64, 158, 255, 0.3); background: rgba(64, 158, 255, 0.1);">
            <el-icon :size="22"><Aim /></el-icon>
          </div>
          <span class="tool-label">复位</span>
        </div>
        <div class="tool-item" @click="toggleTerrain" title="地形">
           <div class="tool-icon-box" style="color: #95de64; border-color: rgba(149, 222, 100, 0.3); background: rgba(149, 222, 100, 0.1);">
            <el-icon :size="22"><Picture /></el-icon>
           </div>
          <span class="tool-label">地形</span>
        </div>
        <div class="tool-item" @click="toggleOverlays" :title="showOverlays ? '隐藏面板' : '显示面板'">
           <div class="tool-icon-box" style="color: #b37feb; border-color: rgba(179, 127, 235, 0.3); background: rgba(179, 127, 235, 0.1);">
            <el-icon :size="22"><View /></el-icon>
           </div>
          <span class="tool-label">{{ showOverlays ? '隐藏' : '显示' }}</span>
        </div>
        <div class="tool-item" @click="toggleDataManager" title="数据">
           <div class="tool-icon-box" style="color: #36cfc9; border-color: rgba(54, 207, 201, 0.3); background: rgba(54, 207, 201, 0.1);">
            <el-icon :size="22"><FolderOpened /></el-icon>
           </div>
          <span class="tool-label">数据</span>
        </div>
        <div class="tool-item" @click="toggleImpactZone" title="影响范围">
           <div class="tool-icon-box" style="color: #E6A23C; border-color: rgba(230, 162, 60, 0.3); background: rgba(230, 162, 60, 0.1);">
            <el-icon :size="22"><Warning /></el-icon>
           </div>
          <span class="tool-label">影响</span>
        </div>
        <div class="tool-item" @click="toggleDrawing" title="绘制区域">
           <div class="tool-icon-box" style="color: #409EFF; border-color: rgba(64, 158, 255, 0.3); background: rgba(64, 158, 255, 0.1);">
            <el-icon :size="22"><Edit /></el-icon>
           </div>
          <span class="tool-label">绘制</span>
        </div>
        <div class="tool-item" @click="clearDrawing" title="清除所有地图数据和绘制内容">
           <div class="tool-icon-box" style="color: #F56C6C; border-color: rgba(245, 108, 108, 0.3); background: rgba(245, 108, 108, 0.1);">
            <el-icon :size="22"><Delete /></el-icon>
           </div>
          <span class="tool-label">清除全部</span>
        </div>
        <div class="tool-item" @click="toggleBaseMapSwitcher" title="切换底图">
           <div class="tool-icon-box" style="color: #67C23A; border-color: rgba(103, 194, 58, 0.3); background: rgba(103, 194, 58, 0.1);">
            <el-icon :size="22"><Setting /></el-icon>
           </div>
          <span class="tool-label">底图</span>
        </div>
      </div>
      
      <!-- Drawing Tools -->
      <DrawingTools 
        ref="drawingToolsRef"
        v-if="viewer"
        :viewer="viewer"
        @drawing-start="handleDrawingStart"
        @drawing-end="handleDrawingEnd"
        @drawing-clear="handleDrawingClear"
      />
    </div>

    <!-- Mini Data Manager Panel -->
    <MiniDataManager
      :visible="showDataManager"
      :style="dataManagerPosition"
      @close="showDataManager = false"
      @layer-click="handleLayerClick"
      @zoom-to-layer="handleZoomToLayer"
    />

    <!-- Impact Zone Panel -->
    <ImpactZone
      v-if="viewer"
      :viewer="viewer"
      :visible="showImpactZone"
      @close="showImpactZone = false"
      @impact-applied="handleImpactApplied"
      @impact-cleared="handleImpactCleared"
    />

    <!-- BaseMap Switcher Panel -->
    <BaseMapSwitcher
      v-if="viewer"
      :viewer="viewer"
      :visible="showBaseMapSwitcher"
      @close="showBaseMapSwitcher = false"
      @basemap-changed="handleBasemapChanged"
    />
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch, nextTick, computed } from 'vue'
import * as Cesium from 'cesium'
import 'cesium/Build/Cesium/Widgets/widgets.css'
import { useMapStore } from '@/stores/map'
import { useDataStore } from '@/stores/data'
import { storeToRefs } from 'pinia'
import * as echarts from 'echarts'
import dayjs from 'dayjs'
import MiniDataManager from './MiniDataManager.vue'
import DrawingTools from './DrawingTools.vue'
import ImpactZone from './ImpactZone.vue'
import BaseMapSwitcher from './BaseMapSwitcher.vue'
import { FolderOpened, Warning, Aim, Picture, View, Edit, Delete, Setting } from '@element-plus/icons-vue'

const props = defineProps({
  showDashboard: {
    type: Boolean,
    default: true
  }
})

const cesiumContainer = ref(null)
const mapStore = useMapStore()
const dataStore = useDataStore()
const { layers, statistics } = storeToRefs(dataStore)

const showOverlays = ref(props.showDashboard)
const showRiskLegend = ref(false)
const showLandslideLegend = ref(false)
const currentDate = ref('')
const currentTime = ref('')
const currentWeek = ref('')
let timer = null

// Data Manager state
const showDataManager = ref(false)

// Impact Zone state
const showImpactZone = ref(false)

// BaseMap Switcher state
const showBaseMapSwitcher = ref(false)

const dataManagerPosition = computed(() => ({
  top: '84px',
  right: '408px' // Position near the right panel (24px + 360px + 24px gap)
}))

const updateTime = () => {
  const now = dayjs()
  currentDate.value = now.format('YYYY/MM/DD')
  currentTime.value = now.format('HH:mm')
  const weeks = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
  currentWeek.value = weeks[now.day()]
}

watch(() => props.showDashboard, (val) => {
  showOverlays.value = val
  if (val) {
    nextTick(() => {
      // 当面板重新显示时，重新初始化图表（因为 v-if 会移除 DOM 元素）
      initCharts()
    })
  }
})

const viewer = ref(null)
let dataSources = []
let isUpdatingLayers = false // 防止重复调用标志

// Refs for charts
const riskPieRef = ref(null)
const trendLineRef = ref(null)
const districtBarRef = ref(null)
let riskPieChart = null
let trendLineChart = null
let districtBarChart = null

// Mock Alerts
const alerts = ref([
  { time: '10:23', content: 'A区发生地质位移报警', level: 'high', status: '待处理' },
  { time: '09:45', content: 'B区降雨量超标', level: 'medium', status: '处理中' },
  { time: '08:30', content: 'C区传感器离线', level: 'low', status: '已恢复' },
  { time: '08:15', content: 'D区巡查数据异常', level: 'medium', status: '已核实' },
])

const drawingToolsRef = ref(null)

const toggleDrawing = () => {
  drawingToolsRef.value?.toggleDrawing()
}

const clearDrawing = async () => {
  // 导入ElMessageBox
  const { ElMessageBox, ElMessage } = await import('element-plus')
  
  try {
    // 显示确认对话框
    await ElMessageBox.confirm(
      '此操作将清除所有地图数据（包括评价结果、上传的图层等）和绘制内容，是否继续？',
      '确认清除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )
    
    // 用户确认后执行清除操作
    // 清除绘制工具的内容
    drawingToolsRef.value?.clearDrawing()
    
    // 清除所有地图图层数据
    if (viewer.value) {
      // 移除所有实体（包括绘制的点和多边形）
      viewer.value.entities.removeAll()
      
      // 移除所有 GeoJSON 数据源
      viewer.value.dataSources.removeAll()
      
      // 移除所有 TIF 影像图层（保留基础影像图层）
      const imageryLayers = viewer.value.imageryLayers
      const tiffLayersToRemove = []
      for (let i = 1; i < imageryLayers.length; i++) {
        tiffLayersToRemove.push(imageryLayers.get(i))
      }
      tiffLayersToRemove.forEach(layer => imageryLayers.remove(layer))
      
      console.log('已清除所有地图数据源、实体和影像图层')
    }
    
    // 清除数据存储中的所有图层（创建副本以避免迭代时修改数组）
    const layersToRemove = [...dataStore.layers]
    layersToRemove.forEach(layer => {
      dataStore.removeLayer(layer.id)
    })
    
    // 隐藏所有图例
    showRiskLegend.value = false
    showLandslideLegend.value = false
    
    console.log('已清除所有地图内容和图层数据')
    
    // 显示成功消息
    ElMessage.success('已清除所有地图内容')
  } catch (error) {
    // 用户取消操作
    if (error !== 'cancel') {
      console.error('清除操作失败:', error)
    }
  }
}

onMounted(async () => {
  updateTime()
  timer = setInterval(updateTime, 60000)

  // Initialize Cesium with optimizations
  // 尝试加载地形，如果失败则使用默认椭球体
  let terrainProvider
  try {
    terrainProvider = await Cesium.createWorldTerrainAsync()
  } catch (error) {
    console.warn('无法加载Cesium地形数据，使用默认椭球体:', error)
    terrainProvider = new Cesium.EllipsoidTerrainProvider()
  }

  viewer.value = new Cesium.Viewer(cesiumContainer.value, {
    terrainProvider: terrainProvider,
    animation: false,
    baseLayerPicker: false,
    fullscreenButton: false,
    vrButton: false,
    geocoder: false,
    homeButton: false,
    infoBox: true,
    sceneModePicker: false,
    selectionIndicator: true,
    timeline: false,
    navigationHelpButton: false,
    navigationInstructionsInitiallyVisible: false,
    requestRenderMode: true, // Optimize performance
    maximumRenderTimeChange: Infinity,
    contextOptions: {
      webgl: {
        preserveDrawingBuffer: true
      }
    },
    creditContainer: document.createElement('div'), // Hide credit
  })

  // Optimization settings
  viewer.value.scene.fog.enabled = false
  viewer.value.scene.skyAtmosphere.show = false
  viewer.value.scene.globe.enableLighting = false
  viewer.value.scene.debugShowFramesPerSecond = false
  
  // Set default view to Hubei Province (湖北省中心)
  viewer.value.camera.flyTo({
    destination: Cesium.Cartesian3.fromDegrees(114.3, 30.6, 800000), // 湖北省中心点，高度降低
    orientation: {
      heading: 0.0,
      pitch: -Cesium.Math.PI_OVER_TWO,
      roll: 0.0
    }
  })

  // Store viewer in store
  mapStore.setMap(viewer.value)
  
  // Expose viewer to window for other components to access
  window.cesiumViewer = viewer.value
  window.Cesium = Cesium

  // Initialize Charts
  nextTick(() => {
    initCharts()
    // Apply map theme to charts if theme is already active
    if (isMapThemeActive.value) {
      updateChartsTheme()
    }
    window.addEventListener('resize', resizeCharts)
  })

  // Load Layers
  updateLayers()
  
  // Watch for layer changes - 使用 watch 监听 layers 数组的变化
  watch(
    () => layers.value,
    (newLayers, oldLayers) => {
      console.log('layers 变化检测到:', { 
        newCount: newLayers?.length || 0, 
        oldCount: oldLayers?.length || 0,
        newLayers: newLayers?.map(l => ({ id: l.id, name: l.name, type: l.type }))
      })
      updateLayers()
    },
    { deep: true }
  )
})

onUnmounted(() => {
  try {
    // 清理定时器
    if (timer) {
      clearInterval(timer)
      timer = null
    }
    
    // 清理 Cesium viewer
    if (viewer.value) {
      try {
        viewer.value.destroy()
      } catch (error) {
        console.error('Error destroying Cesium viewer:', error)
      }
      viewer.value = null
    }
    
    // 清理 window 上的引用
    window.cesiumViewer = null
    
    // 移除事件监听器
    try {
      window.removeEventListener('resize', resizeCharts)
    } catch (error) {
      console.error('Error removing resize listener:', error)
    }
    
    // 清理图表实例
    const charts = [
      { chart: riskPieChart, name: 'Risk Pie Chart' },
      { chart: trendLineChart, name: 'Trend Line Chart' },
      { chart: districtBarChart, name: 'District Bar Chart' }
    ]
    
    charts.forEach(({ chart, name }) => {
      try {
        if (chart && typeof chart.dispose === 'function' && !chart.isDisposed()) {
          chart.dispose()
          console.info(`${name} disposed successfully`)
        }
      } catch (error) {
        console.error(`Error disposing ${name}:`, error)
      }
    })
    
    // 清空图表引用
    riskPieChart = null
    trendLineChart = null
    districtBarChart = null
    
    console.info('MapView component cleanup completed')
  } catch (error) {
    console.error('Error in onUnmounted cleanup:', error)
  }
})

const flyHome = () => {
  viewer.value.camera.flyTo({
    destination: Cesium.Cartesian3.fromDegrees(114.3, 30.6, 800000) // 湖北省中心点
  })
}

const toggleTerrain = () => {
  viewer.value.scene.globe.terrainExaggeration = viewer.value.scene.globe.terrainExaggeration > 1 ? 1 : 2
}

const toggleOverlays = () => {
  showOverlays.value = !showOverlays.value
  if (showOverlays.value) {
    nextTick(() => {
      // 重新初始化图表，因为 v-if 会移除 DOM 元素
      initCharts()
    })
  }
}

// Toggle Data Manager panel
const toggleDataManager = () => {
  showDataManager.value = !showDataManager.value
}

// Toggle Impact Zone panel
const toggleImpactZone = () => {
  showImpactZone.value = !showImpactZone.value
}

// Handle Impact Zone events
const handleImpactApplied = (data) => {
  console.log('Impact zone applied:', data)
}

const handleImpactCleared = () => {
  console.log('Impact zone cleared')
}

// Toggle BaseMap Switcher panel
const toggleBaseMapSwitcher = () => {
  showBaseMapSwitcher.value = !showBaseMapSwitcher.value
}

// Handle basemap change
const handleBasemapChanged = (basemapId) => {
  console.log('Basemap changed to:', basemapId)
}

// Handle layer click from MiniDataManager
const handleLayerClick = (layerId) => {
  console.log('Layer clicked:', layerId)
}

// Handle zoom to layer from MiniDataManager
const handleZoomToLayer = async (layerId) => {
  await dataStore.zoomToLayer(layerId)
}

// Handle drawing events from DrawingTools
const handleDrawingStart = () => {
  console.log('Drawing started')
}

const handleDrawingEnd = (result) => {
  console.log('Drawing completed:', result)
  // result contains: { points, area, areaFormatted }
}

const handleDrawingClear = () => {
  console.log('Drawing cleared')
}

const updateLayers = async () => {
  if (!viewer.value) return
  
  // 防止重复调用
  if (isUpdatingLayers) {
    console.log('updateLayers 已在执行中，跳过此次调用')
    return
  }
  
  isUpdatingLayers = true
  
  try {
    console.log('updateLayers 被调用，当前图层:', layers.value.map(l => ({ name: l.name, visible: l.visible, type: l.type, dataType: l.dataType })))
    
    // Remove existing GeoJSON data sources (保留影像图层)
    viewer.value.dataSources.removeAll()
    
    // 检查是否有风险评价图层和滑坡易发性图层
    let hasRiskLayer = false
    let hasLandslideLayer = false
    
    for (const layer of layers.value) {
      // 检查图层类型
      const isDebrisFlowLayer = layer.style === 'risk' || layer.name?.includes('泥石流') || layer.name?.includes('风险评价')
      const isLandslideLayer = layer.style === 'landslide' || layer.name?.includes('滑坡') || layer.name?.includes('易发性')
      
      // 处理 TIF 图层的可见性（包括数据库加载的 tiff 和本地上传的 raster）
      if (layer.type === 'tiff' || layer.type === 'raster') {
        const shouldShow = layer.visible
        console.log(`栅格图层 ${layer.name} 状态:`, { shouldShow, type: layer.type, hasImageryLayer: !!layer.imageryLayer, hasTifData: !!layer.tifData, hasBounds: !!layer.bounds })
        
        if (shouldShow) {
          // 对于本地上传的 raster 图层，使用 geoTiffLoader 渲染实际栅格数据
          if (layer.type === 'raster' && layer.dataType === 'local') {
            // 如果有 tifData，使用 geoTiffLoader 渲染
            if (layer.tifData && !layer.imageryLayer) {
              console.log(`开始渲染本地栅格图层: ${layer.name}`)
              try {
                const { loadGenericTiff } = await import('@/utils/geoTiffLoader')
                const layerInfo = await loadGenericTiff(
                  viewer.value,
                  Cesium,
                  layer.tifData,
                  { 
                    flyTo: layer.fitBounds !== false,
                    colorRamp: layer.colorRamp || 'viridis',
                    alpha: 0.85
                  }
                )
                
                // 更新图层引用
                const layerIndex = dataStore.layers.findIndex(l => l.id === layer.id)
                if (layerIndex >= 0) {
                  dataStore.layers[layerIndex].imageryLayer = layerInfo.imageryLayer
                  dataStore.layers[layerIndex].fitBounds = false // 只飞一次
                  console.log(`本地栅格图层 ${layer.name} 渲染成功`)
                }
              } catch (e) {
                console.error(`渲染本地栅格图层 ${layer.name} 失败:`, e)
                // 降级到边界矩形显示
                if (layer.bounds) {
                  const { west, south, east, north } = layer.bounds
                  const rectangle = Cesium.Rectangle.fromDegrees(west, south, east, north)
                  viewer.value.entities.add({
                    name: layer.name,
                    rectangle: {
                      coordinates: rectangle,
                      material: Cesium.Color.CYAN.withAlpha(0.2),
                      outline: true,
                      outlineColor: Cesium.Color.CYAN,
                      outlineWidth: 2
                    }
                  })
                  if (layer.fitBounds) {
                    viewer.value.camera.flyTo({ destination: rectangle, duration: 1.5 })
                  }
                }
              }
            } else if (layer.imageryLayer) {
              // imageryLayer 已存在，确保它在图层列表中
              console.log(`本地栅格图层 ${layer.name} 已有 imageryLayer`)
            } else if (layer.bounds) {
              // 没有 tifData，只显示边界
              const { west, south, east, north } = layer.bounds
              const rectangle = Cesium.Rectangle.fromDegrees(west, south, east, north)
              viewer.value.entities.add({
                name: layer.name,
                rectangle: {
                  coordinates: rectangle,
                  material: Cesium.Color.CYAN.withAlpha(0.2),
                  outline: true,
                  outlineColor: Cesium.Color.CYAN,
                  outlineWidth: 2
                }
              })
              if (layer.fitBounds) {
                viewer.value.camera.flyTo({ destination: rectangle, duration: 1.5 })
              }
            }
          }
          
          // 对于数据库加载的 tiff 图层，处理 imageryLayer
          if (layer.type === 'tiff') {
            // 需要显示但 imageryLayer 不存在，重新加载
            if (!layer.imageryLayer && layer.tifData && window.Cesium && window.cesiumViewer) {
              console.log(`开始重新加载TIF图层: ${layer.name}`)
              // 异步重新加载，但不阻塞当前updateLayers
              import('@/utils/geoTiffLoader').then(({ loadLandslideTiff }) => {
                return loadLandslideTiff(
                  window.cesiumViewer,
                  window.Cesium,
                  layer.tifData,
                  { flyTo: false }
                )
              }).then(layerInfo => {
                // 更新图层引用
                const layerIndex = dataStore.layers.findIndex(l => l.id === layer.id)
                if (layerIndex >= 0) {
                  // 直接修改属性，不触发响应式更新
                  dataStore.layers[layerIndex].imageryLayer = layerInfo.imageryLayer
                  console.log(`TIF图层 ${layer.name} 重新加载成功`)
                }
              }).catch(error => {
                console.error(`重新加载TIF图层失败:`, error)
              })
            }
          }
          
          if (isDebrisFlowLayer) hasRiskLayer = true
          if (isLandslideLayer) hasLandslideLayer = true
        }
        // 栅格图层处理完毕，继续下一个图层
        continue
      }
    
      // 跳过不可见的图层
      if (!layer.visible) {
        console.log(`跳过隐藏图层: ${layer.name}`)
        continue
      }
      
      // 对于矢量图层，检查是否有有效的 GeoJSON 数据
      if (layer.type === 'vector' || layer.type === 'geojson') {
        console.log(`处理矢量图层: ${layer.name}, dataType: ${layer.dataType}, 有数据: ${!!layer.data}`)
        
        if (!layer.data) {
          console.log(`跳过无数据矢量图层: ${layer.name}`)
          continue
        }
        
        // 检查 GeoJSON 格式
        if (!layer.data.features) {
          console.log(`矢量图层 ${layer.name} 数据格式不正确，缺少 features 字段`)
          continue
        }
        
        if (layer.data.features.length === 0) {
          console.log(`矢量图层 ${layer.name} 没有要素`)
          continue
        }
        
        console.log(`加载矢量图层: ${layer.name}, 要素数: ${layer.data.features.length}`)
      } else {
        // 检查是否有有效的 GeoJSON 数据（其他类型图层）
        if (!layer.data || !layer.data.features || layer.data.features.length === 0) {
          console.log(`跳过无数据图层: ${layer.name}`)
          continue
        }
        
        console.log(`加载可见图层: ${layer.name}, 类型: ${layer.type}, 要素数: ${layer.data.features?.length || 0}`)
      }
      
      if (isDebrisFlowLayer) {
        hasRiskLayer = true
      }
      if (isLandslideLayer) {
        hasLandslideLayer = true
      }
      
      // 确定图层类型用于颜色选择
      const layerType = isLandslideLayer ? 'landslide' : 'debris_flow'
      
      // 判断是否是本地上传的矢量图层
      const isLocalVector = layer.type === 'vector' && layer.dataType === 'local'
      
      // Convert GeoJSON to Cesium DataSource
      try {
        const dataSource = await Cesium.GeoJsonDataSource.load(layer.data, {
          stroke: isLocalVector ? Cesium.Color.ORANGE : Cesium.Color.WHITE,
          fill: isLocalVector ? Cesium.Color.ORANGE.withAlpha(0.4) : Cesium.Color.BLUE.withAlpha(0.5),
          strokeWidth: 2
        })
        
        // Custom styling based on properties
        const entities = dataSource.entities.values
        for (let i = 0; i < entities.length; i++) {
          const entity = entities[i]
          const props = entity.properties
          // 支持 level 或 risk_level 或 susceptibility_level 属性
          const levelProp = props && (props.level || props.risk_level || props.susceptibility_level)
          if (levelProp) {
            const levelValue = levelProp.getValue ? levelProp.getValue() : levelProp
            const color = getFeatureColor(levelValue, layerType)
            
            // 对于透明色（极低风险泥石流），设置完全透明
            if (color.equals(Cesium.Color.TRANSPARENT)) {
              if (entity.polygon) {
                entity.polygon.material = Cesium.Color.TRANSPARENT
                entity.polygon.outline = false
              }
            } else {
              // 提高透明度以增强可见性
              if (entity.polygon) {
                entity.polygon.material = color.withAlpha(0.85)
                entity.polygon.outlineColor = Cesium.Color.WHITE.withAlpha(0.8)
                entity.polygon.outlineWidth = 2
                // 确保多边形可见
                entity.polygon.outline = true
              }
            }
          } else if (isLocalVector) {
            // 本地矢量图层使用默认样式，支持不同几何类型
            if (entity.polygon) {
              entity.polygon.material = Cesium.Color.ORANGE.withAlpha(0.4)
              entity.polygon.outlineColor = Cesium.Color.ORANGE
              entity.polygon.outlineWidth = 2
              entity.polygon.outline = true
            }
            if (entity.polyline) {
              entity.polyline.material = Cesium.Color.ORANGE
              entity.polyline.width = 3
            }
            if (entity.point) {
              entity.point.pixelSize = 10
              entity.point.color = Cesium.Color.ORANGE
              entity.point.outlineColor = Cesium.Color.WHITE
              entity.point.outlineWidth = 2
            }
            if (entity.billboard) {
              entity.billboard.color = Cesium.Color.ORANGE
            }
          }
        }
        
        viewer.value.dataSources.add(dataSource)
        if (layer.fitBounds) {
          viewer.value.zoomTo(dataSource)
        }
      } catch (e) {
        console.error(`Failed to load layer ${layer.name}:`, e)
      }
    }
    
    // 显示或隐藏图例
    showRiskLegend.value = hasRiskLayer
    showLandslideLegend.value = hasLandslideLayer
    
  } finally {
    isUpdatingLayers = false
  }
}

const getFeatureColor = (level, layerType = 'debris_flow') => {
  // 泥石流风险评价颜色
  const debrisFlowColors = {
    very_low: Cesium.Color.TRANSPARENT, // 极低风险区域设为透明（无色）
    low: Cesium.Color.fromCssColorString('#2ed573'),
    medium: Cesium.Color.fromCssColorString('#ffa502'),
    high: Cesium.Color.fromCssColorString('#ff4757'),
    very_high: Cesium.Color.fromCssColorString('#d63031'),
  }
  
  // 滑坡易发性评价颜色
  const landslideColors = {
    very_low: Cesium.Color.fromCssColorString('#00b894'),
    low: Cesium.Color.fromCssColorString('#2ed573'),
    medium: Cesium.Color.fromCssColorString('#ffa502'),
    high: Cesium.Color.fromCssColorString('#ff4757'),
    very_high: Cesium.Color.fromCssColorString('#d63031'),
  }
  
  const colors = layerType === 'landslide' ? landslideColors : debrisFlowColors
  return colors[level] || Cesium.Color.GRAY
}

const initCharts = () => {
  try {
    // Risk Pie Chart
    if (riskPieRef.value) {
      try {
        // 如果已存在实例，先销毁
        if (riskPieChart && !riskPieChart.isDisposed()) {
          riskPieChart.dispose()
        }
        
        riskPieChart = echarts.init(riskPieRef.value)
        
        if (!riskPieChart) {
          console.error('Failed to initialize Risk Pie Chart')
        } else {
          riskPieChart.setOption({
            tooltip: { trigger: 'item' },
            legend: { bottom: 0, textStyle: { color: '#333' } },
            series: [{
              type: 'pie',
              radius: ['40%', '70%'],
              center: ['50%', '45%'],
              data: [
                { value: 10, name: '极高', itemStyle: { color: '#F56C6C' } },
                { value: 25, name: '高', itemStyle: { color: '#E6A23C' } },
                { value: 40, name: '中', itemStyle: { color: '#409EFF' } },
                { value: 100, name: '低', itemStyle: { color: '#67C23A' } },
              ],
              label: { show: false }
            }]
          })
        }
      } catch (error) {
        console.error('Error initializing Risk Pie Chart:', error)
        riskPieChart = null
      }
    } else {
      // 图表容器不在 DOM 中（可能因为 showOverlays 为 false），这是预期行为
    }

    // Trend Line Chart
    if (trendLineRef.value) {
      try {
        // 如果已存在实例，先销毁
        if (trendLineChart && !trendLineChart.isDisposed()) {
          trendLineChart.dispose()
        }
        
        trendLineChart = echarts.init(trendLineRef.value)
        
        if (!trendLineChart) {
          console.error('Failed to initialize Trend Line Chart')
        } else {
          trendLineChart.setOption({
            grid: { top: 30, bottom: 20, left: 30, right: 10 },
            xAxis: { 
              type: 'category', 
              data: ['M', 'T', 'W', 'T', 'F', 'S', 'S'], 
              axisLabel: { color: '#666' },
              axisLine: { lineStyle: { color: '#ccc' } }
            },
            yAxis: { 
              type: 'value', 
              splitLine: { show: true, lineStyle: { type: 'dashed', color: '#eee' } }, 
              axisLabel: { color: '#666' } 
            },
            series: [{
              data: [12, 15, 8, 20, 18, 25, 22],
              type: 'line',
              smooth: true,
              areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [{offset: 0, color: 'rgba(64,158,255,0.5)'}, {offset: 1, color: 'rgba(64,158,255,0.1)'}]) },
              itemStyle: { color: '#409EFF' }
            }]
          })
        }
      } catch (error) {
        console.error('Error initializing Trend Line Chart:', error)
        trendLineChart = null
      }
    } else {
      // 图表容器不在 DOM 中（可能因为 showOverlays 为 false），这是预期行为
    }

    // District Bar Chart
    if (districtBarRef.value) {
      try {
        // 如果已存在实例，先销毁
        if (districtBarChart && !districtBarChart.isDisposed()) {
          districtBarChart.dispose()
        }
        
        districtBarChart = echarts.init(districtBarRef.value)
        
        if (!districtBarChart) {
          console.error('Failed to initialize District Bar Chart')
        } else {
          districtBarChart.setOption({
            grid: { top: 30, bottom: 20, left: 30, right: 10 },
            xAxis: { 
              type: 'category', 
              data: ['A县', 'B县', 'C县', 'D县'], 
              axisLabel: { color: '#666' },
              axisLine: { lineStyle: { color: '#ccc' } }
            },
            yAxis: { 
              type: 'value', 
              splitLine: { show: true, lineStyle: { type: 'dashed', color: '#eee' } }, 
              axisLabel: { color: '#666' } 
            },
            series: [{
              data: [120, 200, 150, 80],
              type: 'bar',
              barWidth: '40%',
              itemStyle: { color: '#409EFF', borderRadius: [4, 4, 0, 0] }
            }]
          })
        }
      } catch (error) {
        console.error('Error initializing District Bar Chart:', error)
        districtBarChart = null
      }
    } else {
      // 图表容器不在 DOM 中（可能因为 showOverlays 为 false），这是预期行为
    }
    
    // 记录初始化结果
    const successCount = [riskPieChart, trendLineChart, districtBarChart].filter(c => c !== null).length
    console.info(`Chart initialization completed: ${successCount}/3 charts initialized successfully`)
  } catch (error) {
    console.error('Critical error in initCharts:', error)
  }
}

const resizeCharts = () => {
  riskPieChart?.resize()
  trendLineChart?.resize()
  districtBarChart?.resize()
}

// Get map theme chart options with blue-green color scheme
const getMapThemeChartOptions = () => {
  return {
    // Blue-green color palette for map theme
    color: ['#1890ff', '#52c41a', '#13c2c2', '#2f54eb', '#722ed1', '#eb2f96'],
    
    // Common text style
    textStyle: {
      color: '#3b82d8ff'
    },
    
    // Axis styling
    axisStyle: {
      axisLabel: { color: '#0d6bd7ff' },
      axisLine: { lineStyle: { color: '#b3d9f2' } },
      splitLine: { lineStyle: { color: '#d9ecff', type: 'dashed' } }
    }
  }
}

// 验证图表实例是否就绪
const isChartReady = (chart, chartName) => {
  try {
    if (!chart) {
      console.warn(`${chartName} instance is null or undefined`)
      return false
    }
    
    if (typeof chart.isDisposed !== 'function') {
      console.warn(`${chartName} does not have isDisposed method`)
      return false
    }
    
    if (chart.isDisposed()) {
      console.warn(`${chartName} has been disposed`)
      return false
    }
    
    if (typeof chart.setOption !== 'function') {
      console.warn(`${chartName} does not have setOption method`)
      return false
    }
    
    return true
  } catch (error) {
    console.error(`Error checking ${chartName} readiness:`, error)
    return false
  }
}

// 安全地更新单个图表
const safeUpdateChart = (chart, chartName, options, mergeOptions = {}) => {
  try {
    if (!isChartReady(chart, chartName)) {
      return false
    }
    
    chart.setOption(options, mergeOptions)
    return true
  } catch (error) {
    console.error(`Failed to update ${chartName}:`, error)
    return false
  }
}

// Update all charts to use map theme colors (增强错误处理)
const updateChartsTheme = () => {
  try {
    const themeOptions = getMapThemeChartOptions()
    let successCount = 0
    let failCount = 0
    
    // Update Risk Pie Chart
    const riskPieSuccess = safeUpdateChart(
      riskPieChart,
      'Risk Pie Chart',
      {
        legend: { 
          textStyle: { color: themeOptions.textStyle.color } 
        },
        series: [{
          data: [
            { value: 10, name: '极高', itemStyle: { color: '#ff4d4f' } },
            { value: 25, name: '高', itemStyle: { color: '#faad14' } },
            { value: 40, name: '中', itemStyle: { color: '#1890ff' } },
            { value: 100, name: '低', itemStyle: { color: '#52c41a' } },
          ]
        }]
      },
      { replaceMerge: ['series'] }
    )
    
    if (riskPieSuccess) successCount++
    else failCount++
    
    // Update Trend Line Chart
    const trendLineSuccess = safeUpdateChart(
      trendLineChart,
      'Trend Line Chart',
      {
        xAxis: themeOptions.axisStyle,
        yAxis: {
          ...themeOptions.axisStyle,
          splitLine: themeOptions.axisStyle.splitLine
        },
        series: [{
          itemStyle: { color: '#1890ff' },
          areaStyle: { 
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: 'rgba(24, 144, 255, 0.5)' }, 
              { offset: 1, color: 'rgba(24, 144, 255, 0.1)' }
            ]) 
          }
        }]
      },
      { replaceMerge: ['series'] }
    )
    
    if (trendLineSuccess) successCount++
    else failCount++
    
    // Update District Bar Chart
    const districtBarSuccess = safeUpdateChart(
      districtBarChart,
      'District Bar Chart',
      {
        xAxis: themeOptions.axisStyle,
        yAxis: {
          ...themeOptions.axisStyle,
          splitLine: themeOptions.axisStyle.splitLine
        },
        series: [{
          itemStyle: { 
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: '#40a9ff' },
              { offset: 1, color: '#1890ff' }
            ]),
            borderRadius: [4, 4, 0, 0] 
          }
        }]
      },
      { replaceMerge: ['series'] }
    )
    
    if (districtBarSuccess) successCount++
    else failCount++
    
    // 记录更新结果
    if (failCount > 0) {
      console.warn(`Chart theme update completed with ${successCount} successes and ${failCount} failures`)
    } else {
      console.info(`All ${successCount} charts updated successfully`)
    }
    
    return successCount > 0
  } catch (error) {
    console.error('Critical error in updateChartsTheme:', error)
    return false
  }
}

// Restore charts to default theme (增强错误处理)
const restoreChartsTheme = () => {
  try {
    let successCount = 0
    let failCount = 0
    
    // Restore Risk Pie Chart
    const riskPieSuccess = safeUpdateChart(
      riskPieChart,
      'Risk Pie Chart',
      {
        legend: { 
          textStyle: { color: '#333' } 
        },
        series: [{
          data: [
            { value: 10, name: '极高', itemStyle: { color: '#F56C6C' } },
            { value: 25, name: '高', itemStyle: { color: '#E6A23C' } },
            { value: 40, name: '中', itemStyle: { color: '#409EFF' } },
            { value: 100, name: '低', itemStyle: { color: '#67C23A' } },
          ]
        }]
      },
      { replaceMerge: ['series'] }
    )
    
    if (riskPieSuccess) successCount++
    else failCount++
    
    // Restore Trend Line Chart
    const trendLineSuccess = safeUpdateChart(
      trendLineChart,
      'Trend Line Chart',
      {
        xAxis: { 
          axisLabel: { color: '#666' },
          axisLine: { lineStyle: { color: '#ccc' } }
        },
        yAxis: { 
          splitLine: { lineStyle: { type: 'dashed', color: '#eee' } }, 
          axisLabel: { color: '#666' } 
        },
        series: [{
          itemStyle: { color: '#409EFF' },
          areaStyle: { 
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: 'rgba(64,158,255,0.5)' }, 
              { offset: 1, color: 'rgba(64,158,255,0.1)' }
            ]) 
          }
        }]
      },
      { replaceMerge: ['series'] }
    )
    
    if (trendLineSuccess) successCount++
    else failCount++
    
    // Restore District Bar Chart
    const districtBarSuccess = safeUpdateChart(
      districtBarChart,
      'District Bar Chart',
      {
        xAxis: { 
          axisLabel: { color: '#666' },
          axisLine: { lineStyle: { color: '#ccc' } }
        },
        yAxis: { 
          splitLine: { lineStyle: { type: 'dashed', color: '#eee' } }, 
          axisLabel: { color: '#666' } 
        },
        series: [{
          itemStyle: { 
            color: '#409EFF', 
            borderRadius: [4, 4, 0, 0] 
          }
        }]
      },
      { replaceMerge: ['series'] }
    )
    
    if (districtBarSuccess) successCount++
    else failCount++
    
    // 记录恢复结果
    if (failCount > 0) {
      console.warn(`Chart theme restoration completed with ${successCount} successes and ${failCount} failures`)
    } else {
      console.info(`All ${successCount} charts restored successfully`)
    }
    
    return successCount > 0
  } catch (error) {
    console.error('Critical error in restoreChartsTheme:', error)
    return false
  }
}

// Check if map theme is active by checking for the CSS class
const isMapThemeActive = computed(() => {
  if (typeof document !== 'undefined') {
    return document.documentElement.classList.contains('map-theme-active')
  }
  return false
})

// Watch for theme changes and update charts accordingly (增强错误处理)
watch(isMapThemeActive, (isActive, wasActive) => {
  try {
    // 防止重复触发
    if (isActive === wasActive) {
      return
    }
    
    nextTick(() => {
      try {
        let success = false
        
        if (isActive) {
          console.info('Applying map theme to charts...')
          success = updateChartsTheme()
          
          // 如果首次失败，延迟重试
          if (!success) {
            console.warn('Initial chart theme update failed, retrying in 500ms...')
            setTimeout(() => {
              const retrySuccess = updateChartsTheme()
              if (!retrySuccess) {
                console.error('Chart theme update retry also failed')
              }
            }, 500)
          }
        } else {
          console.info('Restoring default theme to charts...')
          success = restoreChartsTheme()
          
          // 如果首次失败，延迟重试
          if (!success) {
            console.warn('Initial chart theme restoration failed, retrying in 500ms...')
            setTimeout(() => {
              const retrySuccess = restoreChartsTheme()
              if (!retrySuccess) {
                console.error('Chart theme restoration retry also failed')
              }
            }, 500)
          }
        }
      } catch (innerError) {
        console.error('Error in nextTick callback for theme change:', innerError)
      }
    })
  } catch (error) {
    console.error('Error in theme change watcher:', error)
  }
}, { immediate: false })
</script>

<style scoped>
.map-container {
  width: 100%;
  height: 100%;
  position: relative;
  overflow: hidden;
  background: #f0f2f5;
}

/* Map Theme: Apply gradient background to map container */
.map-theme-active .map-container {
  background: var(--bg-primary);
}

#cesiumContainer {
  width: 100%;
  height: 100%;
}

/* Risk Legend */
.risk-legend {
  position: absolute;
  bottom: 30px;
  right: 20px;
  background: rgba(255, 255, 255, 0.98);
  backdrop-filter: blur(10px);
  border-radius: 10px;
  padding: 18px;
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.25);
  border: 2px solid rgba(64, 158, 255, 0.3);
  z-index: 100;
  min-width: 150px;
}

.legend-title {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 12px;
  text-align: center;
}

.legend-items {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.legend-color {
  width: 24px;
  height: 24px;
  border-radius: 4px;
  border: 2px solid rgba(0, 0, 0, 0.15);
  flex-shrink: 0;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

.legend-label {
  font-size: 14px;
  color: #303133;
  font-weight: 500;
  white-space: nowrap;
}

/* Landslide Susceptibility Legend */
.landslide-legend {
  position: absolute;
  right: 20px;
  background: rgba(255, 255, 255, 0.98);
  backdrop-filter: blur(10px);
  border-radius: 10px;
  padding: 18px;
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.25);
  border: 2px solid rgba(230, 162, 60, 0.3);
  z-index: 100;
  min-width: 150px;
}

/* Top Header Widget */
.map-header {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 64px;
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(10px);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.05);
  border-bottom: 1px solid #ebeef5;
  z-index: 200;
}

/* Map Theme: Apply glass effect with deep blue gradient background to header */
.map-theme-active .map-header {
  background: linear-gradient(135deg, rgb(134 227 31 /85%), rgb(11 129 241/85%) 100%);
  backdrop-filter: var(--glass-blur-strong);
  -webkit-backdrop-filter: var(--glass-blur-strong);
  border-bottom: 1px solid var(--glass-border);
  box-shadow: var(--glass-shadow);
}

.weather-info {
  display: flex;
  align-items: center;
  gap: 12px;
  color: #606266;
  font-size: 14px;
}

/* Map Theme: White text for weather info */
.map-theme-active .weather-info {
  color: var(--text-header);
}

.weather-icon {
  font-size: 24px;
}

.weather-temp {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}

/* Map Theme: White text for weather temp */
.map-theme-active .weather-temp {
  color: var(--text-header);
}

.header-title {
  font-size: 24px;
  font-weight: bold;
  color: #1a3b5c;
  letter-spacing: 2px;
  text-shadow: 0 1px 2px rgba(0,0,0,0.1);
}

/* Map Theme: White text for header title */
.map-theme-active .header-title {
  color: var(--text-header);
}

.time-info {
  display: flex;
  align-items: center;
  gap: 12px;
  color: #606266;
  font-size: 16px;
  font-family: 'Helvetica Neue', Helvetica, 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', '微软雅黑', Arial, sans-serif;
}

/* Map Theme: White text for time info */
.map-theme-active .time-info {
  color: var(--text-header);
}

.time {
  font-weight: bold;
  color: #303133;
}

/* Map Theme: White text for time */
.map-theme-active .time {
  color: var(--text-header);
}

/* Panels */
.overlay-panel {
  position: absolute;
  top: 84px; /* Below header */
  bottom: 24px;
  width: 360px;
  background: rgba(255, 255, 255, 0.95);
  border: 1px solid #e4e7ed;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.08);
  backdrop-filter: blur(20px);
  z-index: 100;
  display: flex;
  flex-direction: column;
  padding: 20px;
  color: #303133;
  border-radius: 8px;
}

/* Map Theme: Apply glass effect with semi-transparent light blue background to panels */
.map-theme-active .overlay-panel {
  background:linear-gradient(181deg, rgb(44, 225, 81) 0%, rgb(255, 96, 7) 100%);
  backdrop-filter: var(--glass-blur-strong);
  -webkit-backdrop-filter: var(--glass-blur-strong);
  border: 1px solid var(--glass-border);
  box-shadow: var(--glass-shadow);
}

.left-panel {
  left: 24px;
}

.right-panel {
  right: 24px;
}

.panel-header {
  font-size: 18px;
  font-weight: bold;
  color: #1a3b5c;
  padding-bottom: 12px;
  border-bottom: 2px solid #409EFF;
  margin-bottom: 20px;
  display: flex;
  align-items: center;
}

/* Map Theme: Apply deep blue text to panel header */
.map-theme-active .panel-header {
  color: var(--text-primary);
  border-bottom: 2px solid var(--primary-color);
}

.panel-header::before {
  content: '';
  display: inline-block;
  width: 4px;
  height: 18px;
  background: #409EFF;
  margin-right: 8px;
  border-radius: 2px;
}

/* Map Theme: Apply primary color to panel header accent */
.map-theme-active .panel-header::before {
  background: var(--primary-color);
}

.panel-content {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 24px;
}

/* Card / Table Design */
.stat-card {
  background: #fff;
  padding: 16px;
  border-radius: 6px;
  border: 1px solid #ebeef5;
  box-shadow: 0 2px 8px rgba(0,0,0,0.02);
  text-align: center;
}

/* Map Theme: Apply glass effect with light blue tint to stat-card */
.map-theme-active .stat-card {
  background: linear-gradient(180deg, rgba(220, 240, 255, 0.35) 0%, rgba(200, 230, 255, 0.25) 100%);
  backdrop-filter: var(--glass-blur);
  -webkit-backdrop-filter: var(--glass-blur);
  border: 1px solid var(--glass-border-light);
  box-shadow: var(--glass-shadow-light);
}

.stat-title {
  font-size: 14px;
  margin-bottom: 8px;
}

/* Map Theme: Ensure text contrast on glass background for stat-title */
.map-theme-active .stat-title {
  color: var(--text-secondary);
  text-shadow: 0 1px 2px rgba(255, 255, 255, 0.5);
}

.stat-value {
  font-size: 36px;
  font-weight: bold;
  font-family: 'DIN Alternate', 'Helvetica Neue', sans-serif;
}

/* Map Theme: Ensure text contrast on glass background for stat-value */
.map-theme-active .stat-value {
  text-shadow: 0 1px 3px rgba(255, 255, 255, 0.6);
}

.unit { 
  font-size: 14px; 
  font-weight: normal; 
  margin-left: 4px; 
}

.stat-trend {
  font-size: 12px;
  margin-top: 8px;
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 4px;
}

.chart-box {
  background: #fff;
  border-radius: 6px;
  border: 1px solid #ebeef5;
  padding: 16px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.02);
}

/* Map Theme: Apply glass effect with light blue tint to chart-box */
.map-theme-active .chart-box {
  background: linear-gradient(180deg, rgba(220, 240, 255, 0.35) 0%, rgba(200, 230, 255, 0.25) 100%);
  backdrop-filter: var(--glass-blur);
  -webkit-backdrop-filter: var(--glass-blur);
  border: 1px solid var(--glass-border-light);
  box-shadow: var(--glass-shadow-light);
}

.chart-title {
  font-size: 15px;
  font-weight: 600;
  margin-bottom: 12px;
  display: flex;
  align-items: center;
}

/* Map Theme: Ensure text contrast on glass background for chart-title */
.map-theme-active .chart-title {
  text-shadow: 0 1px 2px rgba(255, 255, 255, 0.5);
}

.chart-container {
  height: 180px;
  width: 100%;
}

.stat-row {
  display: flex;
  justify-content: space-between;
  gap: 12px;
}

.stat-item {
  flex: 1;
  background: #f5f7fa;
  padding: 12px 8px;
  border-radius: 6px;
  text-align: center;
  border: 1px solid #e4e7ed;
}

/* Map Theme: Apply glass effect with light blue tint to stat-item */
.map-theme-active .stat-item {
  background: linear-gradient(180deg, rgba(220, 240, 255, 0.35) 0%, rgba(200, 230, 255, 0.25) 100%);
  backdrop-filter: var(--glass-blur);
  -webkit-backdrop-filter: var(--glass-blur);
  border: 1px solid var(--glass-border-light);
  box-shadow: var(--glass-shadow-light);
}

.stat-item .label { 
  font-size: 12px; 
  margin-bottom: 4px; 
}

.stat-item .value { 
  font-size: 20px; 
  font-weight: bold; 
}

.alert-list {
  background: #fff;
  border-radius: 6px;
  border: 1px solid #ebeef5;
  padding: 0 16px;
}

/* Map Theme: Apply glass effect with light blue tint to alert-list */
.map-theme-active .alert-list {
  background: linear-gradient(180deg, rgba(220, 240, 255, 0.35) 0%, rgba(200, 230, 255, 0.25) 100%);
  backdrop-filter: var(--glass-blur);
  -webkit-backdrop-filter: var(--glass-blur);
  border: 1px solid var(--glass-border-light);
  box-shadow: var(--glass-shadow-light);
}

.list-title {
  font-size: 15px;
  font-weight: 600;
  padding: 16px 0;
  border-bottom: 1px solid #ebeef5;
}

/* Map Theme: Update divider color to light blue */
.map-theme-active .list-title {
  border-bottom: 1px solid var(--border-light);
}

.list-item {
  display: flex;
  align-items: center;
  padding: 12px 0;
  border-bottom: 1px solid #ebeef5;
  font-size: 13px;
  cursor: pointer;
  transition: background-color 200ms ease;
}

.list-item:last-child {
  border-bottom: none;
}

/* Map Theme: Add light blue hover background effect to list-item */
.map-theme-active .list-item {
  border-bottom: 1px solid var(--border-light);
}

.map-theme-active .list-item:hover {
  background-color: var(--hover-bg);
  border-radius: 4px;
}

.map-theme-active .list-item:last-child {
  border-bottom: none;
}

.alert-time { 
  width: 45px; 
  font-size: 12px; 
}

.alert-content { 
  flex: 1; 
  color: #606266; 
  padding: 0 8px; 
}
.alert-status { 
  padding: 2px 8px; 
  border-radius: 10px; 
  font-size: 12px; 
  white-space: nowrap;
}
.alert-status.high { background: #fef0f0; color: #F56C6C; border: 1px solid #fde2e2; }
.alert-status.medium { background: #fdf6ec; color: #E6A23C; border: 1px solid #faecd8; }
.alert-status.low { background: #f0f9eb; color: #67C23A; border: 1px solid #e1f3d8; }

/* Map Toolbar Styles */
.map-tools {
  position: absolute;
  top: 90px;
  left: 50%;
  transform: translateX(-50%);
  z-index: 100;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
}

.map-toolbar {
  display: flex;
  gap: 25px;
  background: rgba(34, 84, 209, 0.85);
  backdrop-filter: blur(12px);
  padding: 12px 30px;
  border-radius: 40px;
  border: 1px solid rgba(64, 158, 255, 0.3);
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.4);
}

.tool-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  cursor: pointer;
  color: #fff;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.tool-item:hover {
  transform: translateY(-4px);
}

.tool-item:hover .tool-icon-box {
  background: linear-gradient(135deg, #409EFF, #2b5de6);
  box-shadow: 0 4px 12px rgba(64, 158, 255, 0.4);
  border-color: rgba(255, 255, 255, 0.5);
}

.tool-item:hover .tool-label {
  color: #409EFF;
}

.tool-icon-box {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.1);
  display: flex;
  align-items: center;
  justify-content: center;
  border: 1px solid rgba(255, 255, 255, 0.1);
  transition: all 0.3s ease;
  margin-bottom: 6px;
}

.tool-label {
  font-size: 12px;
  font-weight: 500;
  color: rgba(255, 255, 255, 0.8);
  transition: all 0.3s;
}

/* Map Theme: Update button components to use blue theme */
.map-theme-active .map-tools :deep(.el-button--primary) {
  background-color: var(--primary-color);
  border-color: var(--primary-color);
}

.map-theme-active .map-tools :deep(.el-button--primary:hover) {
  background-color: #40a9ff;
  border-color: #40a9ff;
}

.map-theme-active .map-tools :deep(.el-button--primary:active) {
  background-color: #096dd9;
  border-color: #096dd9;
}
</style>