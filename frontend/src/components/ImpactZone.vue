<template>
  <div class="impact-zone-panel" v-if="visible">
    <div class="panel-header">
      <span class="panel-title">灾害影响范围建模</span>
      <el-switch
        v-model="enabled"
        active-text="启用"
        inactive-text="禁用"
        aria-label="启用或禁用影响范围建模"
        @change="handleEnableChange"
      />
      <el-button type="text" class="close-btn" @click="$emit('close')">
        <el-icon><Close /></el-icon>
      </el-button>
    </div>
    
    <div class="panel-content">
      <!-- Impact Area Settings -->
      <div class="section">
        <div class="section-title">影响区域设置</div>
        <div class="form-item">
          <span class="form-label">中心位置</span>
          <div class="coord-inputs">
            <el-input-number 
              v-model="centerLng" 
              :precision="4" 
              :step="0.01"
              placeholder="经度"
              size="small"
            />
            <el-input-number 
              v-model="centerLat" 
              :precision="4" 
              :step="0.01"
              placeholder="纬度"
              size="small"
            />
          </div>
        </div>
        <div class="form-item">
          <span class="form-label">影响半径 (米)</span>
          <el-slider 
            v-model="impactRadius" 
            :min="100" 
            :max="5000" 
            :step="100"
            show-input
          />
        </div>
      </div>

      <!-- 3D Model Settings -->
      <div class="section">
        <div class="section-title">3D模型显示</div>
        <div class="model-toggles">
          <el-checkbox v-model="showTrees" @change="updateModels">树木</el-checkbox>
          <el-checkbox v-model="showBuildings" @change="updateModels">房屋</el-checkbox>
          <el-checkbox v-model="showSlopes" @change="updateModels">斜坡</el-checkbox>
          <el-checkbox v-model="showTerrain" @change="updateModels">泥土效果</el-checkbox>
        </div>
        <div class="form-item">
          <span class="form-label">模型密度</span>
          <el-slider 
            v-model="modelDensity" 
            :min="1" 
            :max="10" 
            :step="1"
            show-stops
          />
        </div>
      </div>

      <!-- Rainfall Effect -->
      <RainfallEffect
        v-if="viewer"
        ref="rainfallRef"
        :viewer="viewer"
        :enabled="rainfallEnabled"
        :intensity="rainfallIntensity"
        :center-position="centerPosition"
        :radius="impactRadius"
        @update:enabled="rainfallEnabled = $event"
        @update:intensity="rainfallIntensity = $event"
      />

      <!-- Action Buttons -->
      <div class="action-buttons">
        <el-button type="primary" @click="applyImpactZone">
          应用影响范围
        </el-button>
        <el-button @click="clearImpactZone">清除</el-button>
        <el-button @click="flyToImpactZone" :disabled="!hasImpactZone">
          定位
        </el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import * as Cesium from 'cesium'
import { Close } from '@element-plus/icons-vue'
import RainfallEffect from './RainfallEffect.vue'

const props = defineProps({
  viewer: {
    type: Object,
    default: null
  },
  visible: {
    type: Boolean,
    default: false
  },
  impactArea: {
    type: Object,
    default: null
  }
})

const emit = defineEmits(['close', 'update:enabled', 'impact-applied', 'impact-cleared'])

// State
const enabled = ref(false)
const centerLng = ref(104.0)
const centerLat = ref(30.0)
const impactRadius = ref(1000)
const showTrees = ref(true)
const showBuildings = ref(true)
const showSlopes = ref(true)
const showTerrain = ref(true)
const modelDensity = ref(5)
const rainfallEnabled = ref(false)
const rainfallIntensity = ref(50)
const rainfallRef = ref(null)

// Cesium entities - 使用 ref 使其响应式
const impactZoneEntityRef = ref(null)
let modelEntities = []
let terrainPrimitive = null

// Computed
const centerPosition = computed(() => {
  return Cesium.Cartesian3.fromDegrees(centerLng.value, centerLat.value)
})

const hasImpactZone = computed(() => {
  return impactZoneEntityRef.value !== null
})

// Methods
const handleEnableChange = (value) => {
  emit('update:enabled', value)
  if (!value) {
    clearImpactZone()
  }
}

const applyImpactZone = () => {
  if (!props.viewer) {
    console.warn('Viewer not available')
    return
  }
  
  console.log('Applying impact zone...', { centerLng: centerLng.value, centerLat: centerLat.value, radius: impactRadius.value })
  
  // Clear existing
  clearImpactZone()
  
  // Create impact zone circle
  createImpactZoneCircle()
  
  // Add 3D models
  if (showTrees.value || showBuildings.value || showSlopes.value) {
    create3DModels()
  }
  
  // Add terrain effect
  if (showTerrain.value) {
    createTerrainEffect()
  }
  
  // 自动飞到影响区域
  flyToImpactZone()
  
  emit('impact-applied', {
    center: { lng: centerLng.value, lat: centerLat.value },
    radius: impactRadius.value,
    models: {
      trees: showTrees.value,
      buildings: showBuildings.value,
      slopes: showSlopes.value,
      terrain: showTerrain.value
    }
  })
  
  console.log('Impact zone applied successfully')
}

const createImpactZoneCircle = () => {
  if (!props.viewer) return
  
  // Create semi-transparent impact zone circle - 颜色更浅
  impactZoneEntityRef.value = props.viewer.entities.add({
    position: centerPosition.value,
    name: 'Impact Zone',
    ellipse: {
      semiMajorAxis: impactRadius.value,
      semiMinorAxis: impactRadius.value,
      material: Cesium.Color.RED.withAlpha(0.15), // 透明度从0.3降到0.15
      outline: true,
      outlineColor: Cesium.Color.RED.withAlpha(0.5), // 边框也变浅
      outlineWidth: 2,
      height: 0,
      heightReference: Cesium.HeightReference.CLAMP_TO_GROUND
    }
  })
  console.log('Impact zone circle created')
}

const create3DModels = () => {
  if (!props.viewer) return
  
  const numModels = modelDensity.value * 3
  const center = { lng: centerLng.value, lat: centerLat.value }
  
  for (let i = 0; i < numModels; i++) {
    // Random position within impact radius
    const angle = Math.random() * Math.PI * 2
    const distance = Math.random() * impactRadius.value * 0.9
    const offsetLng = (distance * Math.cos(angle)) / 111000 // Approximate degrees
    const offsetLat = (distance * Math.sin(angle)) / 111000
    
    const position = Cesium.Cartesian3.fromDegrees(
      center.lng + offsetLng,
      center.lat + offsetLat
    )
    
    // Randomly select model type
    const modelType = Math.random()
    let entity = null
    
    if (modelType < 0.4 && showTrees.value) {
      // Tree - represented as green cylinder/cone
      entity = createTreeModel(position)
    } else if (modelType < 0.7 && showBuildings.value) {
      // Building - represented as box
      entity = createBuildingModel(position)
    } else if (showSlopes.value) {
      // Slope indicator - represented as tilted polygon
      entity = createSlopeModel(position)
    }
    
    if (entity) {
      modelEntities.push(entity)
    }
  }
}

const createTreeModel = (position) => {
  if (!props.viewer) return null
  
  const cartographic = Cesium.Cartographic.fromCartesian(position)
  const lng = Cesium.Math.toDegrees(cartographic.longitude)
  const lat = Cesium.Math.toDegrees(cartographic.latitude)
  
  // 随机缩放 - 树木模型放大
  const scale = 100 + Math.random() * 150 // 缩放范围 100-250
  
  // 使用 glb 3D 模型，高度设为负值使树木位置降低
  return props.viewer.entities.add({
    position: Cesium.Cartesian3.fromDegrees(lng, lat, -5), // 降低5米
    name: 'Tree',
    model: {
      uri: '/models/tree.glb',
      scale: scale,
      minimumPixelSize: 64,
      maximumScale: 300,
      heightReference: Cesium.HeightReference.RELATIVE_TO_GROUND
    }
  })
}

const createBuildingModel = (position) => {
  if (!props.viewer) return null
  
  const cartographic = Cesium.Cartographic.fromCartesian(position)
  const lng = Cesium.Math.toDegrees(cartographic.longitude)
  const lat = Cesium.Math.toDegrees(cartographic.latitude)
  
  // 随机缩放 - 房屋模型缩小
  const scale = 2 + Math.random() * 5 // 缩放范围 2-7
  
  // 使用 glb 3D 模型
  return props.viewer.entities.add({
    position: Cesium.Cartesian3.fromDegrees(lng, lat, 0),
    name: 'Building',
    model: {
      uri: '/models/house.glb',
      scale: scale,
      minimumPixelSize: 32,
      maximumScale: 10,
      heightReference: Cesium.HeightReference.CLAMP_TO_GROUND
    }
  })
}

const createSlopeModel = (position) => {
  if (!props.viewer) return null
  
  const cartographic = Cesium.Cartographic.fromCartesian(position)
  const lng = Cesium.Math.toDegrees(cartographic.longitude)
  const lat = Cesium.Math.toDegrees(cartographic.latitude)
  
  // 在斜坡位置添加泥土贴图效果
  // 确保 semiMajorAxis >= semiMinorAxis
  const axis1 = 25 + Math.random() * 35
  const axis2 = 20 + Math.random() * 25
  const semiMajorAxis = Math.max(axis1, axis2)
  const semiMinorAxis = Math.min(axis1, axis2)
  
  const mudPatch = props.viewer.entities.add({
    position: Cesium.Cartesian3.fromDegrees(lng, lat, 0),
    name: 'Mud Patch',
    ellipse: {
      semiMajorAxis: semiMajorAxis,
      semiMinorAxis: semiMinorAxis,
      material: '/models/soil.png', // 使用泥土材质贴图
      height: 0,
      heightReference: Cesium.HeightReference.CLAMP_TO_GROUND
    }
  })
  modelEntities.push(mudPatch)
  
  // 使用 Billboard 显示斜坡/危险区域图标
  return props.viewer.entities.add({
    position: Cesium.Cartesian3.fromDegrees(lng, lat, 0),
    name: 'Slope',
    billboard: {
      image: createSlopeIcon(),
      width: 32,
      height: 32,
      verticalOrigin: Cesium.VerticalOrigin.BOTTOM,
      heightReference: Cesium.HeightReference.CLAMP_TO_GROUND,
      disableDepthTestDistance: Number.POSITIVE_INFINITY
    }
  })
}

// 创建斜坡/危险区域图标 (Canvas 绘制) - 保留作为警告标记
const createSlopeIcon = () => {
  const canvas = document.createElement('canvas')
  canvas.width = 64
  canvas.height = 64
  const ctx = canvas.getContext('2d')
  
  // 警告三角形背景
  ctx.fillStyle = '#FF6B35'
  ctx.beginPath()
  ctx.moveTo(32, 4)
  ctx.lineTo(4, 58)
  ctx.lineTo(60, 58)
  ctx.closePath()
  ctx.fill()
  
  // 白色边框
  ctx.strokeStyle = '#FFFFFF'
  ctx.lineWidth = 3
  ctx.stroke()
  
  // 感叹号
  ctx.fillStyle = '#FFFFFF'
  ctx.font = 'bold 28px Arial'
  ctx.textAlign = 'center'
  ctx.fillText('!', 32, 48)
  
  return canvas.toDataURL()
}

const createTerrainEffect = () => {
  if (!props.viewer) return
  
  // Create terrain/mud effect using ground primitive
  const center = Cesium.Cartesian3.fromDegrees(centerLng.value, centerLat.value)
  
  // Add multiple smaller circles for mud/debris effect
  const numPatches = modelDensity.value * 2
  
  for (let i = 0; i < numPatches; i++) {
    const angle = Math.random() * Math.PI * 2
    const distance = Math.random() * impactRadius.value * 0.8
    const offsetLng = (distance * Math.cos(angle)) / 111000
    const offsetLat = (distance * Math.sin(angle)) / 111000
    
    // 确保 semiMajorAxis >= semiMinorAxis
    const axis1 = 30 + Math.random() * 50
    const axis2 = 20 + Math.random() * 40
    const semiMajorAxis = Math.max(axis1, axis2)
    const semiMinorAxis = Math.min(axis1, axis2)
    
    const patchEntity = props.viewer.entities.add({
      position: Cesium.Cartesian3.fromDegrees(
        centerLng.value + offsetLng,
        centerLat.value + offsetLat
      ),
      name: 'Terrain Patch',
      ellipse: {
        semiMajorAxis: semiMajorAxis,
        semiMinorAxis: semiMinorAxis,
        material: Cesium.Color.fromCssColorString('#654321').withAlpha(0.5),
        height: 0,
        heightReference: Cesium.HeightReference.CLAMP_TO_GROUND
      }
    })
    
    modelEntities.push(patchEntity)
  }
}

const clearImpactZone = () => {
  if (!props.viewer) return
  
  // Remove impact zone entity
  if (impactZoneEntityRef.value) {
    props.viewer.entities.remove(impactZoneEntityRef.value)
    impactZoneEntityRef.value = null
  }
  
  // Remove all model entities
  modelEntities.forEach(entity => {
    props.viewer.entities.remove(entity)
  })
  modelEntities = []
  
  // Stop rainfall
  if (rainfallRef.value) {
    rainfallRef.value.stop()
  }
  
  emit('impact-cleared')
}

const flyToImpactZone = () => {
  if (!props.viewer) return
  
  // 直接飞到中心位置，不依赖 entity
  const destination = Cesium.Cartesian3.fromDegrees(
    centerLng.value,
    centerLat.value,
    impactRadius.value * 2.5 // 高度为半径的2.5倍，确保能看到整个区域
  )
  
  props.viewer.camera.flyTo({
    destination: destination,
    orientation: {
      heading: 0,
      pitch: Cesium.Math.toRadians(-45), // 45度俯视角
      roll: 0
    },
    duration: 1.5
  })
}

const updateModels = () => {
  if (enabled.value && hasImpactZone.value) {
    applyImpactZone()
  }
}

// Watch for external impact area changes
watch(() => props.impactArea, (newArea) => {
  if (newArea && newArea.coordinates) {
    // Update center from GeoJSON polygon centroid
    const coords = newArea.coordinates[0]
    if (coords && coords.length > 0) {
      let sumLng = 0, sumLat = 0
      coords.forEach(coord => {
        sumLng += coord[0]
        sumLat += coord[1]
      })
      centerLng.value = sumLng / coords.length
      centerLat.value = sumLat / coords.length
    }
  }
}, { deep: true })

// Cleanup on unmount
onUnmounted(() => {
  clearImpactZone()
})
</script>

<style scoped>
.impact-zone-panel {
  position: absolute;
  top: 84px;
  right: 408px;
  width: 320px;
  max-height: calc(100vh - 120px);
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(10px);
  border-radius: 8px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.1);
  border: 1px solid #e4e7ed;
  z-index: 150;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

/* Map Theme styles */
.map-theme-active .impact-zone-panel {
  background: linear-gradient(180deg, rgba(200, 230, 255, 0.18) 0%, rgba(220, 240, 255, 0.12) 100%);
  backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px);
  border: 1px solid rgba(100, 180, 255, 0.3);
  box-shadow: 0 8px 32px rgba(31, 38, 135, 0.15);
}

.panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  border-bottom: 1px solid #ebeef5;
  background: rgba(64, 158, 255, 0.05);
}

.map-theme-active .panel-header {
  background: rgba(64, 158, 255, 0.1);
  border-bottom: 1px solid rgba(100, 180, 255, 0.3);
}

.panel-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.map-theme-active .panel-title {
  color: #1a5a8e;
}

.close-btn {
  padding: 4px;
  margin-left: 8px;
}

.panel-content {
  padding: 16px;
  overflow-y: auto;
  flex: 1;
}

.section {
  margin-bottom: 20px;
}

.section-title {
  font-size: 14px;
  font-weight: 600;
  color: #606266;
  margin-bottom: 12px;
  padding-bottom: 8px;
  border-bottom: 1px solid #ebeef5;
}

.map-theme-active .section-title {
  color: #1a5a8e;
  border-bottom: 1px solid rgba(100, 180, 255, 0.3);
}

.form-item {
  margin-bottom: 16px;
}

.form-item .form-label {
  display: block;
  font-size: 13px;
  color: #909399;
  margin-bottom: 8px;
}

.coord-inputs {
  display: flex;
  gap: 8px;
}

.coord-inputs .el-input-number {
  flex: 1;
}

.model-toggles {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 16px;
}

.action-buttons {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid #ebeef5;
}

.map-theme-active .action-buttons {
  border-top: 1px solid rgba(100, 180, 255, 0.3);
}

.action-buttons .el-button {
  flex: 1;
  min-width: 80px;
}
</style>
