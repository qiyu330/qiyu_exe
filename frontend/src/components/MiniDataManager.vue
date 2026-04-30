<template>
  <div class="mini-data-manager" v-if="visible" v-bind="$attrs">
    <div class="manager-header">
      <span class="header-title">数据管理</span>
      <el-button type="text" size="small" @click="$emit('close')" class="close-btn">
        <el-icon><Close /></el-icon>
      </el-button>
    </div>
    
    <div class="manager-content">
      <!-- 数据加载区域 -->
      <div class="load-section">
        <el-button 
          type="primary" 
          size="small" 
          @click="loadSusceptibilityData"
          :loading="dataStore.loading"
          class="load-btn"
        >
          <el-icon><Upload /></el-icon>
          加载易发性数据
        </el-button>
        
        <!-- 加载地理数据按钮 -->
        <el-button 
          type="success" 
          size="small" 
          @click="triggerGeoDataUpload"
          :loading="dataStore.loading"
          class="load-btn geo-btn"
        >
          <el-icon><FolderAdd /></el-icon>
          加载地理数据
        </el-button>
        
        <!-- 隐藏的文件输入（支持 TIF 和 SHP 相关文件） -->
        <input 
          ref="geoInputRef" 
          type="file" 
          accept=".tif,.tiff,.shp,.shx,.dbf,.prj,.cpg,.geojson"
          multiple
          style="display: none"
          @change="handleGeoFileChange"
        />
      </div>
      
      <!-- 已加载图层列表 -->
      <div class="layers-section">
        <div class="section-title">已加载图层</div>
        <div class="layers-list" v-if="layers.length > 0">
          <div 
            v-for="layer in layers" 
            :key="layer.id" 
            class="layer-item"
            :class="{ 'layer-hidden': !layer.visible, 'layer-raster': layer.type === 'raster', 'layer-vector': layer.type === 'vector' }"
          >
            <div class="layer-info" @click="handleLayerClick(layer)">
              <el-icon class="layer-icon">
                <Picture v-if="layer.type === 'raster'" />
                <MapLocation v-else />
              </el-icon>
              <span class="layer-name">{{ layer.name }}</span>
              <el-tag v-if="layer.dataType === 'local'" size="small" type="info" class="layer-tag">本地</el-tag>
            </div>
            <div class="layer-actions">
              <el-tooltip content="属性表" placement="top" v-if="layer.type !== 'raster'">
                <el-button 
                  type="text" 
                  size="small" 
                  @click.stop="openAttributeTable(layer)"
                  class="action-btn"
                >
                  <el-icon><Grid /></el-icon>
                </el-button>
              </el-tooltip>
              <el-tooltip content="缩放到图层" placement="top">
                <el-button 
                  type="text" 
                  size="small" 
                  @click.stop="zoomToLayer(layer)"
                  class="action-btn"
                >
                  <el-icon><Aim /></el-icon>
                </el-button>
              </el-tooltip>
              <el-tooltip content="删除图层" placement="top">
                <el-button 
                  type="text" 
                  size="small" 
                  @click.stop="removeLayer(layer)"
                  class="action-btn delete-btn"
                >
                  <el-icon><Delete /></el-icon>
                </el-button>
              </el-tooltip>
            </div>
          </div>
        </div>
        <div class="empty-layers" v-else>
          <el-icon><FolderOpened /></el-icon>
          <span>暂无加载的图层</span>
        </div>
      </div>
    </div>
  </div>

  <!-- 属性表对话框 -->
  <AttributeTable
    v-model:visible="attributeTableVisible"
    :layer-id="selectedLayer?.id || ''"
    :layer-name="selectedLayer?.name || ''"
    :features="selectedLayerFeatures"
    @update="handleAttributeUpdate"
    @delete="handleAttributeDelete"
    @add="handleAttributeAdd"
    @close="closeAttributeTable"
  />
</template>

<script setup>
// 禁用自动继承 attrs，因为组件有多个根节点（主 div + AttributeTable）
defineOptions({
  inheritAttrs: false
})

import { ref, computed, useAttrs } from 'vue'
import { useDataStore } from '@/stores/data'
import { storeToRefs } from 'pinia'
import { Close, Upload, MapLocation, Aim, View, Hide, FolderOpened, Grid, Picture, Files, Delete, FolderAdd } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import AttributeTable from './AttributeTable.vue'
import { updateLayerAttribute, deleteLayerAttribute, addLayerAttribute } from '@/api/data'

const props = defineProps({
  visible: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['close', 'layer-click', 'zoom-to-layer'])

const dataStore = useDataStore()
const { layers } = storeToRefs(dataStore)

// 文件输入引用（统一的地理数据输入）
const geoInputRef = ref(null)


// 属性表状态
const attributeTableVisible = ref(false)
const selectedLayer = ref(null)

// 获取选中图层的要素数据
const selectedLayerFeatures = computed(() => {
  if (!selectedLayer.value || !selectedLayer.value.data) return []
  return selectedLayer.value.data.features || []
})

// 加载易发性数据
const loadSusceptibilityData = async () => {
  const success = await dataStore.loadSusceptibility()
  if (success) {
    ElMessage.success('数据加载成功')
  } else {
    ElMessage.error('数据加载失败')
  }
}

// 处理图层点击
const handleLayerClick = (layer) => {
  emit('layer-click', layer.id)
}

// 缩放到图层
const zoomToLayer = async (layer) => {
  const success = await dataStore.zoomToLayer(layer.id)
  if (success) {
    ElMessage.success('已缩放到图层范围')
  } else {
    ElMessage.warning('无法缩放到图层范围')
  }
}

// 切换图层可见性
const toggleVisibility = (layer) => {
  dataStore.toggleLayerVisibility(layer.id)
}

// 移除图层
const removeLayer = async (layer) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除图层 "${layer.name}" 吗？`,
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )
    
    // 如果是TIF图层，先移除imageryLayer
    if (layer.type === 'tiff' && layer.imageryLayer && window.cesiumViewer) {
      if (!layer.imageryLayer.isDestroyed()) {
        window.cesiumViewer.imageryLayers.remove(layer.imageryLayer, true)
      }
    }
    
    // 从store中移除图层
    dataStore.removeLayer(layer.id)
    ElMessage.success('图层已删除')
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除图层失败:', error)
      ElMessage.error('删除图层失败')
    }
  }
}

// 打开属性表
const openAttributeTable = (layer) => {
  selectedLayer.value = layer
  attributeTableVisible.value = true
}

// 关闭属性表
const closeAttributeTable = () => {
  attributeTableVisible.value = false
  selectedLayer.value = null
}

// 处理属性更新
const handleAttributeUpdate = async (feature) => {
  if (!selectedLayer.value) return
  
  try {
    const response = await updateLayerAttribute(
      selectedLayer.value.id,
      feature.id || feature._id,
      feature.properties
    )
    if (response.success) {
      // 重新加载数据以同步
      await dataStore.loadSusceptibility()
      ElMessage.success('属性更新成功')
    } else {
      ElMessage.error(response.error || '属性更新失败')
    }
  } catch (error) {
    console.error('更新属性失败:', error)
    ElMessage.error('属性更新失败')
  }
}

// 处理属性删除
const handleAttributeDelete = async (featureId) => {
  if (!selectedLayer.value) return
  
  try {
    const response = await deleteLayerAttribute(selectedLayer.value.id, featureId)
    if (response.success) {
      // 重新加载数据以同步
      await dataStore.loadSusceptibility()
      ElMessage.success('记录删除成功')
    } else {
      ElMessage.error(response.error || '记录删除失败')
    }
  } catch (error) {
    console.error('删除记录失败:', error)
    ElMessage.error('记录删除失败')
  }
}

// 处理属性添加
const handleAttributeAdd = async (feature) => {
  if (!selectedLayer.value) return
  
  try {
    const response = await addLayerAttribute(selectedLayer.value.id, feature.properties)
    if (response.success) {
      // 重新加载数据以同步
      await dataStore.loadSusceptibility()
      ElMessage.success('记录添加成功')
    } else {
      ElMessage.error(response.error || '记录添加失败')
    }
  } catch (error) {
    console.error('添加记录失败:', error)
    ElMessage.error('记录添加失败')
  }
}

// ==================== 本地文件上传功能 ====================

// 触发地理数据文件选择
const triggerGeoDataUpload = () => {
  if (geoInputRef.value) {
    geoInputRef.value.click()
  }
}

// 处理地理数据文件选择（自动检测 TIF/SHP/GeoJSON）
const handleGeoFileChange = async (event) => {
  const files = Array.from(event.target.files)
  if (!files || files.length === 0) return
  
  try {
    // 检测文件类型
    const tifFiles = files.filter(f => /\.(tif|tiff)$/i.test(f.name))
    const shpFiles = files.filter(f => /\.(shp|shx|dbf|prj|cpg)$/i.test(f.name))
    const geojsonFiles = files.filter(f => /\.geojson$/i.test(f.name))
    
    let loadedCount = 0
    let errorMessages = []
    
    // 处理 TIF 文件
    for (const tifFile of tifFiles) {
      ElMessage.info(`正在加载 ${tifFile.name}...`)
      const result = await dataStore.uploadLocalTIFFile(tifFile, {
        layerName: tifFile.name.replace(/\.(tif|tiff)$/i, '')
      })
      
      if (result.success) {
        ElMessage.success(`栅格数据 "${result.data.layer_name}" 加载成功`)
        loadedCount++
        // 自动缩放到最后一个图层
        setTimeout(() => {
          dataStore.zoomToLayer(result.layerId)
        }, 500)
      } else {
        errorMessages.push(`${tifFile.name}: ${result.error || '加载失败'}`)
      }
    }
    
    // 处理 SHP 文件组
    if (shpFiles.length > 0) {
      const hasShp = shpFiles.some(f => f.name.toLowerCase().endsWith('.shp'))
      if (hasShp) {
        const shpFile = shpFiles.find(f => f.name.toLowerCase().endsWith('.shp'))
        const layerName = shpFile.name.replace(/\.shp$/i, '')
        
        ElMessage.info(`正在加载 ${layerName}...`)
        const result = await dataStore.uploadLocalSHPFiles(shpFiles, { layerName })
        
        if (result.success) {
          ElMessage.success(`矢量数据 "${result.data.layer_name}" 加载成功`)
          loadedCount++
          setTimeout(() => {
            dataStore.zoomToLayer(result.layerId)
          }, 500)
        } else {
          errorMessages.push(`${layerName}: ${result.error || '加载失败'}`)
        }
      } else {
        errorMessages.push('SHP 文件组缺少主文件 (.shp)')
      }
    }
    
    // 处理 GeoJSON 文件
    for (const geojsonFile of geojsonFiles) {
      ElMessage.info(`正在加载 ${geojsonFile.name}...`)
      const success = await dataStore.uploadGeoJSONFile(geojsonFile)
      
      if (success) {
        ElMessage.success(`GeoJSON 数据加载成功`)
        loadedCount++
      } else {
        errorMessages.push(`${geojsonFile.name}: 加载失败`)
      }
    }
    
    // 显示汇总信息
    if (loadedCount === 0 && files.length > 0) {
      ElMessage.warning('未识别到有效的地理数据文件 (支持 TIF/SHP/GeoJSON)')
    }
    
    // 显示错误信息
    if (errorMessages.length > 0) {
      console.error('部分文件加载失败:', errorMessages)
    }
    
  } catch (error) {
    console.error('地理数据加载失败:', error)
    ElMessage.error('地理数据加载失败')
  } finally {
    // 重置文件输入
    event.target.value = ''
  }
}


// 删除本地图层
const deleteLayer = async (layer) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除图层 "${layer.name}" 吗？此操作不可撤销。`,
      '删除确认',
      {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    const success = await dataStore.deleteLocalLayerById(layer.id)
    if (success) {
      ElMessage.success('图层已删除')
    } else {
      ElMessage.error('删除图层失败')
    }
  } catch (error) {
    // 用户取消删除
    if (error !== 'cancel') {
      console.error('删除图层失败:', error)
      ElMessage.error('删除图层失败')
    }
  }
}
</script>


<style scoped>
.mini-data-manager {
  position: absolute;
  width: 280px;
  max-height: 320px;
  background: rgba(255, 255, 255, 0.95);
  border-radius: 8px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.12);
  backdrop-filter: blur(10px);
  z-index: 150;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

/* Map Theme: Apply glass effect */
.map-theme-active .mini-data-manager {
  background: linear-gradient(180deg, rgba(200, 230, 255, 0.25) 0%, rgba(220, 240, 255, 0.18) 100%);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border: 1px solid rgba(100, 180, 255, 0.3);
  box-shadow: 0 8px 32px rgba(31, 38, 135, 0.15);
}

.manager-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  border-bottom: 1px solid #ebeef5;
  background: rgba(64, 158, 255, 0.05);
}

.map-theme-active .manager-header {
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

.manager-content {
  flex: 1;
  overflow-y: auto;
  padding: 12px 16px;
}

.load-section {
  margin-bottom: 16px;
}

.load-btn {
  width: 100%;
}

.layers-section {
  flex: 1;
}

.section-title {
  font-size: 12px;
  color: #909399;
  margin-bottom: 8px;
  font-weight: 500;
}

.map-theme-active .section-title {
  color: #5a8ab5;
}

.layers-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.layer-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 12px;
  background: #f5f7fa;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.2s ease;
}

.map-theme-active .layer-item {
  background: rgba(220, 240, 255, 0.4);
  border: 1px solid rgba(100, 180, 255, 0.2);
}

.layer-item:hover {
  background: #e6f7ff;
}

.map-theme-active .layer-item:hover {
  background: rgba(64, 158, 255, 0.15);
}

.layer-item.layer-hidden {
  opacity: 0.6;
}

.layer-info {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 1;
  min-width: 0;
}

.layer-icon {
  color: #409EFF;
  font-size: 16px;
}

.layer-name {
  font-size: 13px;
  color: #303133;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.map-theme-active .layer-name {
  color: #1a5a8e;
}

.layer-actions {
  display: flex;
  gap: 4px;
}

.action-btn {
  padding: 4px;
  color: #909399;
}

.action-btn:hover {
  color: #409EFF;
}

.empty-layers {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 24px;
  color: #c0c4cc;
  font-size: 13px;
  gap: 8px;
}

.empty-layers .el-icon {
  font-size: 32px;
}

/* 加载地理数据按钮样式 */
.geo-btn {
  margin-top: 10px;
}

/* 图层类型样式 */
.layer-raster .layer-icon {
  color: #67C23A;
}

.layer-vector .layer-icon {
  color: #409EFF;
}

/* 图层标签 */
.layer-tag {
  margin-left: 4px;
  flex-shrink: 0;
}

/* 删除按钮样式 */
.delete-btn {
  color: #F56C6C !important;
}

.delete-btn:hover {
  color: #f78989 !important;
}

/* 扩展面板高度以适应更多内容 */
.mini-data-manager {
  max-height: 400px;
}
</style>
