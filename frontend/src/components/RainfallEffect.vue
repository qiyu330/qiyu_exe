<template>
  <div class="rainfall-section">
    <div class="section-title">降雨效果</div>
    <div class="form-item">
      <div class="toggle-row">
        <span class="form-label">启用降雨</span>
        <el-switch
          v-model="localEnabled"
          aria-label="启用或禁用降雨效果"
          @change="handleEnabledChange"
        />
      </div>
    </div>
    <div class="form-item" v-if="localEnabled">
      <span class="form-label">降雨强度</span>
      <el-slider
        v-model="localIntensity"
        :min="0"
        :max="100"
        :step="5"
        show-input
        @change="handleIntensityChange"
      />
    </div>
    <div class="form-item" v-if="localEnabled">
      <span class="form-label">降雨类型</span>
      <el-radio-group v-model="rainfallType" @change="updateRainfall">
        <el-radio-button label="light">小雨</el-radio-button>
        <el-radio-button label="moderate">中雨</el-radio-button>
        <el-radio-button label="heavy">大雨</el-radio-button>
        <el-radio-button label="storm">暴雨</el-radio-button>
      </el-radio-group>
    </div>
    <div class="rainfall-info" v-if="localEnabled">
      <div class="info-item">
        <span class="info-label">粒子数量:</span>
        <span class="info-value">{{ particleCount }}</span>
      </div>
      <div class="info-item">
        <span class="info-label">下落速度:</span>
        <span class="info-value">{{ fallSpeed.toFixed(1) }} m/s</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import * as Cesium from 'cesium'

const props = defineProps({
  viewer: {
    type: Object,
    default: null
  },
  enabled: {
    type: Boolean,
    default: false
  },
  intensity: {
    type: Number,
    default: 50
  },
  centerPosition: {
    type: Object,
    default: null
  },
  radius: {
    type: Number,
    default: 1000
  }
})

const emit = defineEmits(['update:enabled', 'update:intensity'])

// Local state
const localEnabled = ref(props.enabled)
const localIntensity = ref(props.intensity)
const rainfallType = ref('moderate')

// Particle system reference
let particleSystem = null
let rainEntities = []
let animationFrameId = null
let rainAnimationRunning = false

// Computed properties based on intensity
const particleCount = computed(() => {
  // Linear mapping: intensity 0-100 -> particles 100-2000
  return Math.round(100 + (localIntensity.value / 100) * 1900)
})

const fallSpeed = computed(() => {
  // Linear mapping: intensity 0-100 -> speed 2-15 m/s
  return 2 + (localIntensity.value / 100) * 13
})

const particleSize = computed(() => {
  // Size based on rainfall type
  const sizes = {
    light: 1,
    moderate: 2,
    heavy: 3,
    storm: 4
  }
  return sizes[rainfallType.value] || 2
})

// Methods
const handleEnabledChange = (value) => {
  emit('update:enabled', value)
  if (value) {
    start()
  } else {
    stop()
  }
}

const handleIntensityChange = (value) => {
  emit('update:intensity', value)
  updateRainfall()
}

const start = () => {
  if (!props.viewer || !props.centerPosition) return
  
  stop() // Clear existing
  createRainfallEffect()
}

const stop = () => {
  // 停止动画
  rainAnimationRunning = false
  if (animationFrameId) {
    cancelAnimationFrame(animationFrameId)
    animationFrameId = null
  }
  
  if (!props.viewer) return
  
  // Remove particle system
  if (particleSystem) {
    try {
      props.viewer.scene.primitives.remove(particleSystem)
    } catch (e) {
      console.warn('Error removing particle system:', e)
    }
    particleSystem = null
  }
  
  // Remove rain entities
  rainEntities.forEach(entity => {
    try {
      props.viewer.entities.remove(entity)
    } catch (e) {
      console.warn('Error removing rain entity:', e)
    }
  })
  rainEntities = []
}

const updateRainfall = () => {
  if (localEnabled.value) {
    start()
  }
}

const createRainfallEffect = () => {
  if (!props.viewer || !props.centerPosition) return
  
  // Get center position
  const center = props.centerPosition
  const cartographic = Cesium.Cartographic.fromCartesian(center)
  const lng = Cesium.Math.toDegrees(cartographic.longitude)
  const lat = Cesium.Math.toDegrees(cartographic.latitude)
  
  // 添加降雨图标标记在中心位置
  const rainIcon = props.viewer.entities.add({
    position: Cesium.Cartesian3.fromDegrees(lng, lat, 200), // 在空中200米处
    name: 'Rain Icon',
    billboard: {
      image: createRainCloudIcon(),
      width: 64,
      height: 48,
      verticalOrigin: Cesium.VerticalOrigin.BOTTOM,
      disableDepthTestDistance: Number.POSITIVE_INFINITY
    },
    label: {
      text: getRainfallLabel(),
      font: '14px sans-serif',
      fillColor: Cesium.Color.WHITE,
      outlineColor: Cesium.Color.BLACK,
      outlineWidth: 2,
      style: Cesium.LabelStyle.FILL_AND_OUTLINE,
      verticalOrigin: Cesium.VerticalOrigin.TOP,
      pixelOffset: new Cesium.Cartesian2(0, 10),
      disableDepthTestDistance: Number.POSITIVE_INFINITY
    }
  })
  rainEntities.push(rainIcon)
  
  // 创建持续动画的雨滴
  const numRaindrops = Math.min(particleCount.value, 300) // 限制数量以保证性能
  const maxHeight = 400 // 雨滴最大高度
  const dropLength = 15 + particleSize.value * 8
  
  // 存储雨滴数据用于动画
  const raindropsData = []
  
  for (let i = 0; i < numRaindrops; i++) {
    // 随机位置
    const angle = Math.random() * Math.PI * 2
    const distance = Math.random() * props.radius
    const offsetLng = (distance * Math.cos(angle)) / 111000
    const offsetLat = (distance * Math.sin(angle)) / 111000
    
    const dropLng = lng + offsetLng
    const dropLat = lat + offsetLat
    const initialHeight = Math.random() * maxHeight
    
    raindropsData.push({
      lng: dropLng,
      lat: dropLat,
      height: initialHeight,
      speed: fallSpeed.value * (0.8 + Math.random() * 0.4), // 随机速度变化
      length: dropLength
    })
    
    // 创建雨滴实体
    const raindrop = props.viewer.entities.add({
      polyline: {
        positions: new Cesium.CallbackProperty(() => {
          const data = raindropsData[i]
          return Cesium.Cartesian3.fromDegreesArrayHeights([
            data.lng, data.lat, data.height,
            data.lng, data.lat, Math.max(0, data.height - data.length)
          ])
        }, false),
        width: particleSize.value + 1,
        material: new Cesium.PolylineGlowMaterialProperty({
          glowPower: 0.3,
          color: Cesium.Color.fromCssColorString('rgba(150, 180, 220, 0.7)')
        })
      }
    })
    
    rainEntities.push(raindrop)
  }
  
  // 启动雨滴动画
  rainAnimationRunning = true
  const animateRain = () => {
    if (!rainAnimationRunning) return
    
    const deltaTime = 0.05 // 每帧时间间隔（秒）
    
    for (let i = 0; i < raindropsData.length; i++) {
      const data = raindropsData[i]
      data.height -= data.speed * deltaTime * 10 // 下落
      
      // 如果雨滴落到地面，重置到顶部
      if (data.height <= 0) {
        data.height = maxHeight + Math.random() * 100
        // 随机新位置
        const angle = Math.random() * Math.PI * 2
        const distance = Math.random() * props.radius
        data.lng = lng + (distance * Math.cos(angle)) / 111000
        data.lat = lat + (distance * Math.sin(angle)) / 111000
      }
    }
    
    // 请求渲染更新
    if (props.viewer && props.viewer.scene) {
      props.viewer.scene.requestRender()
    }
    
    animationFrameId = requestAnimationFrame(animateRain)
  }
  
  animateRain()
  
  // 同时创建粒子系统增强效果
  createParticleRain(center)
}

// 创建降雨云朵图标
const createRainCloudIcon = () => {
  const canvas = document.createElement('canvas')
  canvas.width = 64
  canvas.height = 48
  const ctx = canvas.getContext('2d')
  
  // 云朵
  ctx.fillStyle = '#6B7280'
  ctx.beginPath()
  ctx.arc(20, 20, 12, 0, Math.PI * 2)
  ctx.arc(35, 15, 15, 0, Math.PI * 2)
  ctx.arc(50, 20, 10, 0, Math.PI * 2)
  ctx.arc(30, 25, 10, 0, Math.PI * 2)
  ctx.fill()
  
  // 雨滴
  ctx.fillStyle = '#60A5FA'
  ctx.beginPath()
  ctx.moveTo(18, 32)
  ctx.lineTo(15, 42)
  ctx.lineTo(21, 42)
  ctx.closePath()
  ctx.fill()
  
  ctx.beginPath()
  ctx.moveTo(32, 32)
  ctx.lineTo(29, 45)
  ctx.lineTo(35, 45)
  ctx.closePath()
  ctx.fill()
  
  ctx.beginPath()
  ctx.moveTo(46, 32)
  ctx.lineTo(43, 42)
  ctx.lineTo(49, 42)
  ctx.closePath()
  ctx.fill()
  
  return canvas.toDataURL()
}

// 获取降雨标签文字
const getRainfallLabel = () => {
  const labels = {
    light: '小雨',
    moderate: '中雨',
    heavy: '大雨',
    storm: '暴雨'
  }
  return labels[rainfallType.value] || '降雨'
}

const createParticleRain = (center) => {
  if (!props.viewer) return
  
  try {
    // Create a simple particle system for rain
    const scene = props.viewer.scene
    
    // Calculate emitter position above the center
    const cartographic = Cesium.Cartographic.fromCartesian(center)
    const emitterPosition = Cesium.Cartesian3.fromRadians(
      cartographic.longitude,
      cartographic.latitude,
      cartographic.height + 300
    )
    
    // Create particle system
    particleSystem = new Cesium.ParticleSystem({
      image: createRaindropImage(),
      startColor: Cesium.Color.fromCssColorString('rgba(180, 200, 255, 0.8)'),
      endColor: Cesium.Color.fromCssColorString('rgba(180, 200, 255, 0.2)'),
      startScale: particleSize.value * 0.5,
      endScale: particleSize.value,
      minimumParticleLife: 1.0,
      maximumParticleLife: 3.0,
      minimumSpeed: fallSpeed.value * 0.8,
      maximumSpeed: fallSpeed.value * 1.2,
      imageSize: new Cesium.Cartesian2(2, 10),
      emissionRate: particleCount.value / 10,
      emitter: new Cesium.CircleEmitter(props.radius),
      modelMatrix: Cesium.Transforms.eastNorthUpToFixedFrame(emitterPosition),
      emitterModelMatrix: computeEmitterModelMatrix(),
      lifetime: 16.0,
      loop: true
    })
    
    scene.primitives.add(particleSystem)
  } catch (error) {
    console.warn('Particle system creation failed, using fallback rain effect:', error)
  }
}

const createRaindropImage = () => {
  // Create a simple raindrop image using canvas
  const canvas = document.createElement('canvas')
  canvas.width = 4
  canvas.height = 16
  const ctx = canvas.getContext('2d')
  
  // Draw raindrop
  const gradient = ctx.createLinearGradient(2, 0, 2, 16)
  gradient.addColorStop(0, 'rgba(180, 200, 255, 0.8)')
  gradient.addColorStop(1, 'rgba(180, 200, 255, 0.2)')
  
  ctx.fillStyle = gradient
  ctx.fillRect(1, 0, 2, 16)
  
  return canvas.toDataURL()
}

const computeEmitterModelMatrix = () => {
  // Rotate particles to fall downward
  const hpr = new Cesium.HeadingPitchRoll(0, Cesium.Math.PI_OVER_TWO, 0)
  const trs = new Cesium.TranslationRotationScale()
  trs.rotation = Cesium.Quaternion.fromHeadingPitchRoll(hpr)
  return Cesium.Matrix4.fromTranslationRotationScale(trs)
}

// Watch for prop changes
watch(() => props.enabled, (newVal) => {
  localEnabled.value = newVal
  if (newVal) {
    start()
  } else {
    stop()
  }
})

watch(() => props.intensity, (newVal) => {
  localIntensity.value = newVal
  if (localEnabled.value) {
    updateRainfall()
  }
})

watch(() => props.centerPosition, () => {
  if (localEnabled.value) {
    updateRainfall()
  }
})

watch(() => props.radius, () => {
  if (localEnabled.value) {
    updateRainfall()
  }
})

// Auto-update rainfall type based on intensity
watch(localIntensity, (newVal) => {
  if (newVal <= 25) {
    rainfallType.value = 'light'
  } else if (newVal <= 50) {
    rainfallType.value = 'moderate'
  } else if (newVal <= 75) {
    rainfallType.value = 'heavy'
  } else {
    rainfallType.value = 'storm'
  }
})

// Cleanup
onUnmounted(() => {
  rainAnimationRunning = false
  if (animationFrameId) {
    cancelAnimationFrame(animationFrameId)
    animationFrameId = null
  }
  stop()
})

// Expose methods for parent component
defineExpose({
  start,
  stop,
  updateRainfall
})
</script>

<style scoped>
.rainfall-section {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid #ebeef5;
}

.map-theme-active .rainfall-section {
  border-top: 1px solid rgba(100, 180, 255, 0.3);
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

.toggle-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.toggle-row .form-label {
  margin-bottom: 0;
}

.rainfall-info {
  background: rgba(64, 158, 255, 0.05);
  border-radius: 6px;
  padding: 12px;
  margin-top: 12px;
}

.map-theme-active .rainfall-info {
  background: rgba(64, 158, 255, 0.1);
}

.info-item {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
}

.info-item:last-child {
  margin-bottom: 0;
}

.info-label {
  font-size: 12px;
  color: #909399;
}

.info-value {
  font-size: 12px;
  font-weight: 600;
  color: #409EFF;
}

.el-radio-group {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.el-radio-button {
  flex: 1;
  min-width: 60px;
}
</style>
