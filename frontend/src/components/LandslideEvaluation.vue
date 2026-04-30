<template>
  <el-card class="evaluation-card">
    <template #header>
      <div class="card-header">
        <span>🏔️ 滑坡易发性评价</span>
      </div>
    </template>

    <el-steps :active="currentStep" finish-status="success" style="margin-bottom: 20px">
      <el-step title="上传数据" />
      <el-step title="配置参数" />
      <el-step title="执行评价" />
      <el-step title="查看结果" />
    </el-steps>

    <!-- 步骤1: 上传数据 -->
    <div v-if="currentStep === 0">
      <el-alert
        title="数据上传说明"
        type="info"
        :closable="false"
        style="margin-bottom: 15px"
      >
        请上传滑坡点栅格数据和各影响因子栅格数据（TIF格式）
      </el-alert>

      <el-form :model="uploadForm" label-width="120px" size="small">
        <el-form-item label="滑坡点栅格">
          <el-upload
            :auto-upload="false"
            :on-change="(file) => handleFileSelect(file, 'landslide')"
            :file-list="uploadForm.landslideFile ? [uploadForm.landslideFile] : []"
            accept=".tif,.tiff"
            :limit="1"
          >
            <el-button size="small">选择文件</el-button>
          </el-upload>
        </el-form-item>

        <el-divider>影响因子数据</el-divider>

        <el-form-item
          v-for="factor in factorList"
          :key="factor.key"
          :label="factor.label"
        >
          <el-upload
            :auto-upload="false"
            :on-change="(file) => handleFileSelect(file, factor.key)"
            :file-list="uploadForm.factors[factor.key] ? [uploadForm.factors[factor.key]] : []"
            accept=".tif,.tiff"
            :limit="1"
          >
            <el-button size="small">选择文件</el-button>
          </el-upload>
        </el-form-item>
      </el-form>

      <el-button type="primary" @click="nextStep" style="width: 100%; margin-top: 15px">
        下一步
      </el-button>
    </div>

    <!-- 步骤2: 配置参数 -->
    <div v-if="currentStep === 1">
      <el-form :model="configForm" label-width="120px" size="small">
        <el-form-item label="缓冲区距离">
          <el-input-number v-model="configForm.bufferDistance" :min="500" :max="5000" :step="100" />
          <span style="margin-left: 10px">米</span>
        </el-form-item>

        <el-form-item label="分级数量">
          <el-input-number v-model="configForm.numClasses" :min="3" :max="10" />
        </el-form-item>

        <el-form-item label="模型类型">
          <el-select v-model="configForm.modelType">
            <el-option label="FR-SVM" value="FR-SVM" />
            <el-option label="FR-RF" value="FR-RF" />
            <el-option label="SVM" value="SVM" />
            <el-option label="RF" value="RF" />
          </el-select>
        </el-form-item>
      </el-form>

      <el-space style="width: 100%; margin-top: 15px">
        <el-button @click="prevStep" style="flex: 1">上一步</el-button>
        <el-button type="primary" @click="nextStep" style="flex: 1">下一步</el-button>
      </el-space>
    </div>

    <!-- 步骤3: 执行评价 -->
    <div v-if="currentStep === 2">
      <el-alert
        title="准备执行评价"
        type="warning"
        :closable="false"
        style="margin-bottom: 15px"
      >
        评价过程可能需要较长时间，请耐心等待
      </el-alert>

      <div v-if="!evaluating && !taskId">
        <el-button type="primary" @click="startEvaluation" style="width: 100%">
          开始评价
        </el-button>
      </div>

      <div v-if="evaluating || taskId">
        <el-progress :percentage="progress" :status="progressStatus" />
        <p style="text-align: center; margin-top: 10px">{{ progressMessage }}</p>
      </div>

      <el-space style="width: 100%; margin-top: 15px">
        <el-button @click="prevStep" :disabled="evaluating" style="flex: 1">上一步</el-button>
        <el-button type="primary" @click="nextStep" :disabled="!taskCompleted" style="flex: 1">
          查看结果
        </el-button>
      </el-space>
    </div>

    <!-- 步骤4: 查看结果 -->
    <div v-if="currentStep === 3">
      <el-alert
        title="评价完成"
        type="success"
        :closable="false"
        style="margin-bottom: 15px"
      >
        滑坡易发性评价已完成！结果已加载到地图并自动缩放到可见范围。<br/>
        易发性等级分为5级：极低易发（绿色）、低易发（浅绿色）、中易发（黄色）、高易发（橙红色）、极高易发（深红色）。<br/>
        您可以在地图上查看详细的易发性分布情况。
      </el-alert>

      <div v-if="result">
        <div style="margin-bottom: 20px;">
          <h4 style="margin-bottom: 10px; color: #606266;">评价结果统计</h4>
          <table style="width: 100%; border-collapse: collapse; border: 1px solid #EBEEF5;">
            <tbody>
              <tr style="background-color: #FAFAFA;">
                <td style="padding: 12px; border: 1px solid #EBEEF5; font-weight: 500; width: 40%;">模型AUC</td>
                <td style="padding: 12px; border: 1px solid #EBEEF5;">{{ result.auc?.toFixed(4) }}</td>
              </tr>
              <tr>
                <td style="padding: 12px; border: 1px solid #EBEEF5; font-weight: 500;">准确率</td>
                <td style="padding: 12px; border: 1px solid #EBEEF5;">{{ result.accuracy?.toFixed(4) }}</td>
              </tr>
              <tr style="background-color: #FAFAFA;">
                <td style="padding: 12px; border: 1px solid #EBEEF5; font-weight: 500;">保留因子数</td>
                <td style="padding: 12px; border: 1px solid #EBEEF5;">{{ result.selected_factors?.length }}</td>
              </tr>
              <tr>
                <td style="padding: 12px; border: 1px solid #EBEEF5; font-weight: 500;">易发性等级分布</td>
                <td style="padding: 12px; border: 1px solid #EBEEF5;">
                  <el-space wrap>
                    <el-tag type="success" size="small">极低: {{ result.susceptibility_distribution?.very_low || 0 }}</el-tag>
                    <el-tag type="success" size="small">低: {{ result.susceptibility_distribution?.low || 0 }}</el-tag>
                    <el-tag type="warning" size="small">中: {{ result.susceptibility_distribution?.medium || 0 }}</el-tag>
                    <el-tag type="danger" size="small">高: {{ result.susceptibility_distribution?.high || 0 }}</el-tag>
                    <el-tag type="danger" size="small">极高: {{ result.susceptibility_distribution?.very_high || 0 }}</el-tag>
                  </el-space>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <div v-if="result.roc_image" style="margin-top: 20px">
          <h4 style="margin-bottom: 10px; color: #606266;">ROC曲线</h4>
          <img :src="`data:image/png;base64,${result.roc_image}`" style="width: 100%; border-radius: 4px; border: 1px solid #EBEEF5;" alt="ROC曲线" />
        </div>
      </div>

      <el-button type="primary" @click="reset" style="width: 100%; margin-top: 15px">
        重新评价
      </el-button>
    </div>
  </el-card>
</template>

<script setup>
import { ref } from 'vue'
import { useEvaluationStore } from '@/stores/evaluation'
import { useDataStore } from '@/stores/data'
import { ElMessage } from 'element-plus'

const evaluationStore = useEvaluationStore()
const dataStore = useDataStore()

const currentStep = ref(0)
const uploadForm = ref({
  landslideFile: null,
  factors: {},
})

const factorList = [
  { key: 'elevation', label: '高程' },
  { key: 'slope', label: '坡度' },
  { key: 'aspect', label: '坡向' },
  { key: 'curvature', label: '曲率' },
  { key: 'twi', label: '地形湿度指数' },
  { key: 'ndvi', label: 'NDVI' },
  { key: 'lithology', label: '岩性' },
  { key: 'land_use', label: '土地利用' },
  { key: 'dist_to_fault', label: '距断层距离' },
  { key: 'dist_to_river', label: '距水系距离' },
  { key: 'rainfall', label: '降雨量' },
]

const configForm = ref({
  bufferDistance: 1000,
  numClasses: 5,
  modelType: 'FR-SVM',
})

const evaluating = ref(false)
const taskId = ref(null)
const progress = ref(0)
const progressStatus = ref('')
const progressMessage = ref('准备中...')
const taskCompleted = ref(false)
const result = ref(null)

const handleFileSelect = (file, key) => {
  if (key === 'landslide') {
    uploadForm.value.landslideFile = file
  } else {
    uploadForm.value.factors[key] = file
  }
}

const nextStep = () => {
  if (currentStep.value === 0) {
    if (!uploadForm.value.landslideFile) {
      ElMessage.warning('请上传滑坡点栅格数据')
      return
    }
  }
  currentStep.value++
}

const prevStep = () => {
  currentStep.value--
}

const startEvaluation = async () => {
  evaluating.value = true
  progress.value = 0
  progressMessage.value = '正在上传数据...'

  const formData = new FormData()
  formData.append('landslide_file', uploadForm.value.landslideFile.raw)
  
  Object.entries(uploadForm.value.factors).forEach(([key, file]) => {
    if (file) {
      formData.append(`factor_${key}`, file.raw)
    }
  })

  formData.append('buffer_distance', configForm.value.bufferDistance)
  formData.append('num_classes', configForm.value.numClasses)
  formData.append('model_type', configForm.value.modelType)

  const task = await evaluationStore.submitLandslideTask(formData)
  
  if (task) {
    taskId.value = task.id
    progressMessage.value = '评价任务已提交，正在执行...'
    progress.value = 10

    // 轮询任务状态
    try {
      result.value = await evaluationStore.pollTaskStatus(task.id)
      taskCompleted.value = true
      progress.value = 100
      progressStatus.value = 'success'
      progressMessage.value = '评价完成！'
      
      // 加载结果到地图 - 优先使用 GeoTIFF 方式（保留3D效果）
      if (result.value.tif_data && window.cesiumViewer && window.Cesium) {
        try {
          const { loadLandslideTiff } = await import('@/utils/geoTiffLoader')
          const layerInfo = await loadLandslideTiff(
            window.cesiumViewer, 
            window.Cesium, 
            result.value.tif_data,
            { flyTo: true, duration: 2.5 }
          )
          
          dataStore.addLayer({
            id: `landslide_result_${task.id}`,
            name: '滑坡易发性评价结果',
            type: 'tiff',
            imageryLayer: layerInfo.imageryLayer,
            bounds: layerInfo.bounds,
            style: 'landslide',
            visible: true,
            data: result.value.map_data // 添加GeoJSON数据用于统计
          })
          
          console.log('滑坡易发性评价结果已加载为 GeoTIFF 影像图层（保留3D效果）')
          
          // 更新统计信息（计算最高易发性区域数量）
          if (result.value.map_data) {
            dataStore.updateStatistics(result.value.map_data)
          }
        } catch (tiffError) {
          console.warn('GeoTIFF 加载失败，降级到 GeoJSON:', tiffError)
          // 降级到 GeoJSON
          if (result.value.map_data) {
            dataStore.addLayer({
              id: `landslide_result_${task.id}`,
              name: '滑坡易发性评价结果',
              type: 'geojson',
              data: result.value.map_data,
              style: 'landslide'
            })
            // 更新统计信息
            dataStore.updateStatistics(result.value.map_data)
          }
        }
      } else if (result.value.map_data) {
        // 使用 GeoJSON 作为备用
        dataStore.addLayer({
          id: `landslide_result_${task.id}`,
          name: '滑坡易发性评价结果',
          type: 'geojson',
          data: result.value.map_data,
          style: 'landslide'
        })
        // 更新统计信息
        dataStore.updateStatistics(result.value.map_data)
      }
      
      ElMessage.success({
        message: '滑坡易发性评价完成！结果已加载到地图',
        duration: 5000
      })
    } catch (error) {
      progressStatus.value = 'exception'
      progressMessage.value = `评价失败: ${error.message}`
      ElMessage.error('评价失败')
    } finally {
      evaluating.value = false
    }
  } else {
    evaluating.value = false
    ElMessage.error('提交评价任务失败')
  }
}

const reset = () => {
  currentStep.value = 0
  uploadForm.value = { landslideFile: null, factors: {} }
  evaluating.value = false
  taskId.value = null
  progress.value = 0
  taskCompleted.value = false
  result.value = null
}
</script>

<style scoped>
.evaluation-card {
  height: 100%;
}

.card-header {
  font-weight: bold;
  font-size: 16px;
}
</style>
