<template>
  <el-card class="data-manager-card">
    <template #header>
      <div class="card-header">
        <span>📊 数据管理</span>
      </div>
    </template>

    <el-tabs v-model="activeTab">
      <!-- 数据库数据 -->
      <el-tab-pane label="数据库数据" name="database">
        <el-space direction="vertical" :size="15" style="width: 100%">
          <el-button type="primary" @click="loadSusceptibilityData" :loading="loading" style="width: 100%">
            <el-icon><Download /></el-icon>
            加载易发性评价数据
          </el-button>

          <el-form :model="vectorForm" label-width="80px" size="small">
            <el-form-item label="Schema">
              <el-input v-model="vectorForm.schema" placeholder="public" />
            </el-form-item>
            <el-form-item label="表名">
              <el-input v-model="vectorForm.table" placeholder="输入表名" />
            </el-form-item>
            <el-form-item label="几何字段">
              <el-input v-model="vectorForm.geomColumn" placeholder="geom" />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="loadVectorData" :loading="loading" style="width: 100%">
                加载矢量数据
              </el-button>
            </el-form-item>
          </el-form>
        </el-space>
      </el-tab-pane>

      <!-- 加载地理数据 -->
      <el-tab-pane label="加载地理数据" name="local">
        <div class="geo-upload-section">
          <div class="upload-title">
            <el-icon><FolderAdd /></el-icon>
            拖拽或选择地理数据文件
          </div>
          <div class="supported-formats">
            支持格式：TIF/TIFF 栅格、SHP 矢量（含相关文件）、GeoJSON
          </div>
          <el-upload
            class="upload-demo geo-upload"
            drag
            :auto-upload="false"
            :on-change="handleGeoFilesChange"
            :file-list="geoFileList"
            accept=".tif,.tiff,.shp,.shx,.dbf,.prj,.cpg,.geojson"
            multiple
          >
            <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
            <div class="el-upload__text">
              拖拽地理数据文件到此处或 <em>点击选择</em>
            </div>
            <template #tip>
              <div class="el-upload__tip">
                可同时选择多个文件，SHP 格式请选择完整文件组 (.shp/.shx/.dbf/.prj)
              </div>
            </template>
          </el-upload>
          <el-button
            type="success"
            @click="uploadGeoFiles"
            :loading="loading"
            :disabled="geoFileList.length === 0"
            style="width: 100%; margin-top: 15px"
          >
            <el-icon><FolderAdd /></el-icon>
            加载数据
          </el-button>
        </div>
      </el-tab-pane>


      <!-- 已加载数据 -->
      <el-tab-pane label="已加载数据" name="loaded">
        <el-empty v-if="layers.length === 0" description="暂无数据" />
        <el-space v-else direction="vertical" :size="10" style="width: 100%">
          <el-card
            v-for="layer in layers"
            :key="layer.id"
            class="layer-card"
            shadow="hover"
          >
            <div class="layer-info">
              <div class="layer-name">{{ layer.name }}</div>
              <div class="layer-actions">
                <el-button
                  :type="layer.visible ? 'primary' : 'default'"
                  size="small"
                  @click="toggleVisibility(layer.id)"
                  circle
                >
                  <el-icon><View v-if="layer.visible" /><Hide v-else /></el-icon>
                </el-button>
                <el-button
                  type="danger"
                  size="small"
                  @click="removeLayer(layer.id)"
                  circle
                >
                  <el-icon><Delete /></el-icon>
                </el-button>
              </div>
            </div>
          </el-card>
        </el-space>
      </el-tab-pane>
    </el-tabs>
  </el-card>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useDataStore } from '@/stores/data'
import { storeToRefs } from 'pinia'
import { ElMessage } from 'element-plus'
import { Download, UploadFilled, View, Hide, Delete, FolderAdd } from '@element-plus/icons-vue'

const dataStore = useDataStore()
const { layers, loading } = storeToRefs(dataStore)

const activeTab = ref('database')
const vectorForm = ref({
  schema: 'public',
  table: '',
  geomColumn: 'geom',
})

// 地理数据文件上传状态
const geoFileList = ref([])

// 加载易发性数据
const loadSusceptibilityData = async () => {
  const success = await dataStore.loadSusceptibility()
  if (success) {
    ElMessage.success('易发性数据加载成功')
  } else {
    ElMessage.error('易发性数据加载失败')
  }
}

// 加载矢量数据
const loadVectorData = async () => {
  if (!vectorForm.value.table) {
    ElMessage.warning('请输入表名')
    return
  }
  const success = await dataStore.loadVector(
    vectorForm.value.schema,
    vectorForm.value.table,
    vectorForm.value.geomColumn
  )
  if (success) {
    ElMessage.success('矢量数据加载成功')
  } else {
    ElMessage.error('矢量数据加载失败')
  }
}

// ==================== 地理数据统一上传功能 ====================

// 地理数据文件选择
const handleGeoFilesChange = (file, fileListVal) => {
  geoFileList.value = fileListVal
}

// 上传地理数据文件（统一处理 TIF/SHP/GeoJSON）
const uploadGeoFiles = async () => {
  if (geoFileList.value.length === 0) {
    ElMessage.warning('请选择地理数据文件')
    return
  }
  
  // 获取所有原始文件
  const files = geoFileList.value.map(f => f.raw)
  
  // 分类文件
  const tifFiles = files.filter(f => /\.(tif|tiff)$/i.test(f.name))
  const shpFiles = files.filter(f => /\.(shp|shx|dbf|prj|cpg)$/i.test(f.name))
  const geojsonFiles = files.filter(f => /\.geojson$/i.test(f.name))
  
  let loadedCount = 0
  let errorMessages = []
  
  try {
    // 处理 TIF 文件
    for (const tifFile of tifFiles) {
      ElMessage.info(`正在加载 ${tifFile.name}...`)
      const result = await dataStore.uploadLocalTIFFile(tifFile, {
        layerName: tifFile.name.replace(/\.(tif|tiff)$/i, '')
      })
      
      if (result.success) {
        ElMessage.success(`栅格数据 "${result.data.layer_name}" 加载成功`)
        loadedCount++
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
    
    // 处理结果
    if (loadedCount > 0) {
      geoFileList.value = []
      activeTab.value = 'loaded' // 切换到已加载数据选项卡
    }
    
    if (loadedCount === 0 && files.length > 0) {
      ElMessage.warning('未识别到有效的地理数据文件 (支持 TIF/SHP/GeoJSON)')
    }
    
    if (errorMessages.length > 0) {
      console.error('部分文件加载失败:', errorMessages)
    }
    
  } catch (error) {
    console.error('地理数据加载失败:', error)
    ElMessage.error('地理数据加载失败')
  }
}

// 切换图层可见性
const toggleVisibility = (layerId) => {
  dataStore.toggleLayerVisibility(layerId)
}

// 移除图层
const removeLayer = (layerId) => {
  dataStore.removeLayer(layerId)
  ElMessage.success('图层已移除')
}
</script>



<style scoped>
.data-manager-card {
  margin-bottom: 20px;
}

.card-header {
  font-weight: bold;
  font-size: 16px;
}

.layer-card {
  padding: 10px;
}

.layer-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.layer-name {
  font-weight: 500;
  flex: 1;
}

.layer-actions {
  display: flex;
  gap: 5px;
}

:deep(.el-upload-dragger) {
  padding: 20px;
}

/* 地理数据上传样式 */
.geo-upload-section {
  padding: 15px;
  background: linear-gradient(135deg, #f5f7fa 0%, #e8f4f8 100%);
  border-radius: 12px;
  border: 1px solid #e4e7ed;
}

.upload-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 8px;
}

.supported-formats {
  font-size: 12px;
  color: #909399;
  margin-bottom: 15px;
  padding: 8px 12px;
  background: rgba(64, 158, 255, 0.08);
  border-radius: 6px;
  border-left: 3px solid #409EFF;
}

.geo-upload :deep(.el-upload-dragger) {
  padding: 25px 15px;
  border: 2px dashed #c0c4cc;
  border-radius: 10px;
  transition: all 0.3s ease;
}

.geo-upload :deep(.el-upload-dragger:hover) {
  border-color: #409EFF;
  background: rgba(64, 158, 255, 0.02);
}

.geo-upload .el-icon--upload {
  font-size: 36px;
  color: #67C23A;
  margin-bottom: 10px;
}

.geo-upload .el-upload__text {
  font-size: 13px;
  color: #606266;
}

.geo-upload .el-upload__tip {
  font-size: 11px;
  color: #909399;
  margin-top: 8px;
}
</style>


