<template>
  <div class="drawing-tools-overlay">
    <!-- Area Display -->
    <div v-if="area > 0" class="area-display">
      <span class="area-label">面积:</span>
      <span class="area-value">{{ formattedArea }}</span>
    </div>

    <!-- Drawing Instructions -->
    <div v-if="isDrawing" class="drawing-instructions">
      <el-icon class="pulse-icon"><Edit /></el-icon>
      <span>点击地图绘制，双击完成</span>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import * as Cesium from 'cesium'
import { Edit } from '@element-plus/icons-vue'

const props = defineProps({
  viewer: {
    type: Object,
    required: true
  }
})

const emit = defineEmits(['drawing-start', 'drawing-end', 'drawing-clear'])

// State
const isDrawing = ref(false)
const points = ref([]) // Array of Cartesian3 positions
const area = ref(0) // Area in square meters
const polygon = ref(null) // Cesium polygon entity
const polyline = ref(null) // Cesium polyline entity for preview

// Event handlers
let handler = null
let pointEntities = []

// Computed
const formattedArea = computed(() => {
  return formatArea(area.value)
})

/**
 * Format area with appropriate units
 * @param {number} areaInSquareMeters - Area in square meters
 * @returns {string} Formatted area string
 */
function formatArea(areaInSquareMeters) {
  if (areaInSquareMeters >= 1000000) {
    return (areaInSquareMeters / 1000000).toFixed(2) + ' km²'
  } else {
    return areaInSquareMeters.toFixed(2) + ' m²'
  }
}

/**
 * Calculate spherical polygon area using Cesium's built-in methods
 * @param {Array<Cesium.Cartesian3>} positions - Array of Cartesian3 positions
 * @returns {number} Area in square meters
 */
function calculatePolygonArea(positions) {
  if (!positions || positions.length < 3) {
    return 0
  }

  try {
    // Convert Cartesian3 to Cartographic (radians)
    const cartographicPositions = positions.map(pos => 
      Cesium.Cartographic.fromCartesian(pos)
    )

    // Use spherical polygon area calculation
    // Based on the spherical excess formula
    const ellipsoid = Cesium.Ellipsoid.WGS84
    
    // Create a polygon hierarchy for area calculation
    const polygonHierarchy = new Cesium.PolygonHierarchy(positions)
    
    // Use Cesium's CoplanarPolygonGeometry to get accurate area
    // Alternative: Use the Shoelace formula adapted for spherical coordinates
    const areaValue = computeSphericalPolygonArea(cartographicPositions, ellipsoid)
    
    return Math.abs(areaValue)
  } catch (error) {
    console.error('Error calculating polygon area:', error)
    return 0
  }
}

/**
 * Compute spherical polygon area using the spherical excess method
 * @param {Array<Cesium.Cartographic>} cartographicPositions - Array of Cartographic positions
 * @param {Cesium.Ellipsoid} ellipsoid - Reference ellipsoid
 * @returns {number} Area in square meters
 */
function computeSphericalPolygonArea(cartographicPositions, ellipsoid) {
  const n = cartographicPositions.length
  if (n < 3) return 0

  // Use the surveyor's formula adapted for spherical coordinates
  // This is more accurate for small to medium polygons
  let totalArea = 0
  
  for (let i = 0; i < n; i++) {
    const j = (i + 1) % n
    const k = (i + 2) % n
    
    const p1 = cartographicPositions[i]
    const p2 = cartographicPositions[j]
    const p3 = cartographicPositions[k]
    
    // Calculate the spherical excess for each triangle
    totalArea += (p2.longitude - p1.longitude) * (2 + Math.sin(p1.latitude) + Math.sin(p2.latitude))
  }
  
  // Convert to area using Earth's radius
  const earthRadius = ellipsoid.maximumRadius
  totalArea = Math.abs(totalArea * earthRadius * earthRadius / 2)
  
  return totalArea
}

/**
 * Toggle drawing mode
 */
function toggleDrawing() {
  if (isDrawing.value) {
    finishDrawing()
  } else {
    startDrawing()
  }
}

/**
 * Start drawing mode
 */
function startDrawing() {
  if (!props.viewer) return
  
  isDrawing.value = true
  points.value = []
  area.value = 0
  
  // Clear previous drawings
  clearEntities()
  
  // Create event handler
  handler = new Cesium.ScreenSpaceEventHandler(props.viewer.scene.canvas)
  
  // Left click to add point
  handler.setInputAction((click) => {
    const cartesian = props.viewer.camera.pickEllipsoid(
      click.position,
      props.viewer.scene.globe.ellipsoid
    )
    
    if (cartesian) {
      addPoint(cartesian)
    }
  }, Cesium.ScreenSpaceEventType.LEFT_CLICK)
  
  // Double click to finish
  handler.setInputAction(() => {
    if (points.value.length >= 3) {
      finishDrawing()
    }
  }, Cesium.ScreenSpaceEventType.LEFT_DOUBLE_CLICK)
  
  // Mouse move to show preview line
  handler.setInputAction((movement) => {
    if (points.value.length > 0) {
      const cartesian = props.viewer.camera.pickEllipsoid(
        movement.endPosition,
        props.viewer.scene.globe.ellipsoid
      )
      
      if (cartesian) {
        updatePreviewLine(cartesian)
      }
    }
  }, Cesium.ScreenSpaceEventType.MOUSE_MOVE)
  
  emit('drawing-start')
}

/**
 * Add a point to the polygon
 * @param {Cesium.Cartesian3} cartesian - Point position
 */
function addPoint(cartesian) {
  points.value.push(cartesian)
  
  // Add point marker
  const pointEntity = props.viewer.entities.add({
    position: cartesian,
    point: {
      pixelSize: 8,
      color: Cesium.Color.YELLOW,
      outlineColor: Cesium.Color.BLACK,
      outlineWidth: 1
    }
  })
  pointEntities.push(pointEntity)
  
  // Update polyline preview
  updatePolyline()
}

/**
 * Update the polyline preview
 */
function updatePolyline() {
  if (polyline.value) {
    props.viewer.entities.remove(polyline.value)
  }
  
  if (points.value.length >= 2) {
    polyline.value = props.viewer.entities.add({
      polyline: {
        positions: new Cesium.CallbackProperty(() => {
          return [...points.value]
        }, false),
        width: 2,
        material: new Cesium.PolylineDashMaterialProperty({
          color: Cesium.Color.YELLOW
        })
      }
    })
  }
}

/**
 * Update preview line to current mouse position
 * @param {Cesium.Cartesian3} currentPosition - Current mouse position
 */
function updatePreviewLine(currentPosition) {
  if (polyline.value && points.value.length > 0) {
    // Update polyline to include current mouse position
    const positions = [...points.value, currentPosition]
    if (points.value.length >= 2) {
      // Close the polygon preview
      positions.push(points.value[0])
    }
    
    props.viewer.entities.remove(polyline.value)
    polyline.value = props.viewer.entities.add({
      polyline: {
        positions: positions,
        width: 2,
        material: new Cesium.PolylineDashMaterialProperty({
          color: Cesium.Color.YELLOW
        })
      }
    })
  }
}

/**
 * Finish drawing and create polygon
 */
function finishDrawing() {
  if (points.value.length < 3) {
    isDrawing.value = false
    destroyHandler()
    return
  }
  
  isDrawing.value = false
  destroyHandler()
  
  // Remove preview polyline
  if (polyline.value) {
    props.viewer.entities.remove(polyline.value)
    polyline.value = null
  }
  
  // Create final polygon
  polygon.value = props.viewer.entities.add({
    polygon: {
      hierarchy: new Cesium.PolygonHierarchy(points.value),
      material: Cesium.Color.BLUE.withAlpha(0.3),
      height: 0
    }
  })
  
  // Calculate area
  area.value = calculatePolygonArea(points.value)
  
  emit('drawing-end', {
    points: points.value.map(p => {
      const carto = Cesium.Cartographic.fromCartesian(p)
      return {
        lng: Cesium.Math.toDegrees(carto.longitude),
        lat: Cesium.Math.toDegrees(carto.latitude)
      }
    }),
    area: area.value,
    areaFormatted: formattedArea.value
  })
}

/**
 * Clear all drawings
 */
function clearDrawing() {
  isDrawing.value = false
  points.value = []
  area.value = 0
  
  destroyHandler()
  clearEntities()
  
  emit('drawing-clear')
}

/**
 * Clear all entities
 */
function clearEntities() {
  // Remove point entities
  pointEntities.forEach(entity => {
    if (props.viewer && props.viewer.entities.contains(entity)) {
      props.viewer.entities.remove(entity)
    }
  })
  pointEntities = []
  
  // Remove polyline
  if (polyline.value && props.viewer) {
    props.viewer.entities.remove(polyline.value)
    polyline.value = null
  }
  
  // Remove polygon
  if (polygon.value && props.viewer) {
    props.viewer.entities.remove(polygon.value)
    polygon.value = null
  }
}

/**
 * Destroy event handler
 */
function destroyHandler() {
  if (handler) {
    handler.destroy()
    handler = null
  }
}

// Cleanup on unmount
onUnmounted(() => {
  destroyHandler()
  clearEntities()
})

// Expose methods for external use
defineExpose({
  startDrawing,
  finishDrawing,
  clearDrawing,
  toggleDrawing,
  isDrawing,
  calculatePolygonArea,
  formatArea
})
</script>

<style scoped>
/* Only overlay styles remain */
.drawing-tools-overlay {
  pointer-events: none; /* Let clicks pass through container */
}

.area-display {
  pointer-events: auto;
  position: absolute;
  top: 140px; /* Adjusted position */
  left: 50%;
  transform: translateX(-50%);
  background: rgba(0, 0, 0, 0.7);
  color: #fff;
  padding: 6px 12px;
  border-radius: 4px;
  font-size: 14px;
  display: flex;
  align-items: center;
  gap: 6px;
  z-index: 1000;
}

.area-label {
  color: #aaa;
}

.area-value {
  font-weight: bold;
  color: #67C23A;
}

.drawing-instructions {
  pointer-events: auto;
  position: absolute;
  top: 180px; /* Adjusted position */
  left: 50%;
  transform: translateX(-50%);
  background: rgba(64, 158, 255, 0.9);
  color: #fff;
  padding: 6px 12px;
  border-radius: 4px;
  font-size: 12px;
  animation: pulse 2s infinite;
  display: flex;
  align-items: center;
  gap: 6px;
  z-index: 1000;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.7; }
}
</style>
