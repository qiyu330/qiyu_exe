<template>
  <el-card class="evaluation-card">
    <template #header>
      <div class="card-header">
        <span>🌊 泥石流风险评价</span>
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
        请上传研究区边界文件（SHP格式或ZIP压缩包）。系统将基于边界自动生成评价网格，无需单独上传网格数据。评价方法参考原nsl.py脚本，采用随机森林模型进行危险性评价，结合易损性分析计算综合风险。
      </el-alert>

      <el-form :model="uploadForm" size="small" label-width="120px">
        <el-form-item label="研究区边界">
          <el-upload
            :auto-upload="false"
            :on-change="(file) => handleFileSelect(file, 'boundary')"
            :file-list="uploadForm.boundaryFile ? [uploadForm.boundaryFile] : []"
            accept=".shp,.zip"
            :limit="1"
          >
            <el-button size="small">选择文件</el-button>
            <template #tip>
              <div class="el-upload__tip">支持单个.shp文件或包含所有配套文件的.zip压缩包（可选，未上传时使用默认范围）</div>
            </template>
          </el-upload>
        </el-form-item>

        <el-form-item label="网格密度">
          <el-input-number 
            id="grid-size-input"
            v-model="uploadForm.gridSize" 
            :min="50" 
            :max="1000" 
            :step="50"
            controls-position="right"
          />
          <span style="margin-left: 10px; color: #909399; font-size: 12px;">
            ({{ uploadForm.gridSize }}×{{ uploadForm.gridSize }} = {{ uploadForm.gridSize * uploadForm.gridSize }} 个评价单元)
          </span>
        </el-form-item>
      </el-form>

      <el-button type="primary" @click="nextStep" style="width: 100%; margin-top: 15px">
        下一步
      </el-button>
    </div>

    <!-- 步骤2: 配置参数 -->
    <div v-if="currentStep === 1">
      <el-form :model="configForm" size="small">
        <div style="margin-bottom: 20px;">
          <div style="margin-bottom: 8px; font-weight: 500; color: #606266;">降雨敏感度等级</div>
          <el-checkbox-group v-model="configForm.sensitivityLevels">
            <el-checkbox :label="1.0">正常 (1.0)</el-checkbox>
            <el-checkbox :label="1.3">中度极端 (1.3)</el-checkbox>
            <el-checkbox :label="1.6">高度极端 (1.6)</el-checkbox>
          </el-checkbox-group>
        </div>

        <div style="margin-bottom: 20px;">
          <div style="margin-bottom: 8px; font-weight: 500; color: #606266;">风险分级阈值</div>
          <el-space wrap>
            <el-input-number 
              v-model="configForm.thresholds[0]" 
              :min="0" 
              :max="1" 
              :step="0.01" 
              :precision="3"
              size="small"
            />
            <el-input-number 
              v-model="configForm.thresholds[1]" 
              :min="0" 
              :max="1" 
              :step="0.01" 
              :precision="3"
              size="small"
            />
            <el-input-number 
              v-model="configForm.thresholds[2]" 
              :min="0" 
              :max="1" 
              :step="0.01" 
              :precision="3"
              size="small"
            />
            <el-input-number 
              v-model="configForm.thresholds[3]" 
              :min="0" 
              :max="1" 
              :step="0.01" 
              :precision="3"
              size="small"
            />
          </el-space>
          <div style="margin-top: 8px; color: #909399; font-size: 12px;">
            分别对应：极低-低、低-中、中-高、高-极高 的阈值
          </div>
        </div>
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
        泥石流风险评价将执行以下步骤：<br/>
        1. 基于研究区边界生成评价网格<br/>
        2. 使用随机森林模型训练危险性评价模型<br/>
        3. 计算易损性指数（人口密度+GDP）<br/>
        4. 综合计算风险指数（危险性×易损性）<br/>
        5. 进行降雨敏感度情景分析<br/>
        整个过程可能需要1-3分钟，请耐心等待。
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
        泥石流风险评价已完成！结果已加载到地图并自动缩放到可见范围。<br/>
        风险等级分为5级：极低风险（绿色）、低风险（深绿色）、中风险（黄色）、高风险（橙红色）、极高风险（深红色）。<br/>
        您可以在地图上查看详细的风险分布情况。
      </el-alert>

      <div v-if="result">
        <div style="margin-bottom: 20px;">
          <h4 style="margin-bottom: 10px; color: #606266;">评价结果统计</h4>
          <table style="width: 100%; border-collapse: collapse; border: 1px solid #EBEEF5;">
            <tbody>
              <tr style="background-color: #FAFAFA;">
                <td style="padding: 12px; border: 1px solid #EBEEF5; font-weight: 500; width: 40%;">训练集准确率</td>
                <td style="padding: 12px; border: 1px solid #EBEEF5;">{{ result.train_accuracy?.toFixed(4) }}</td>
              </tr>
              <tr>
                <td style="padding: 12px; border: 1px solid #EBEEF5; font-weight: 500;">测试集准确率</td>
                <td style="padding: 12px; border: 1px solid #EBEEF5;">{{ result.test_accuracy?.toFixed(4) }}</td>
              </tr>
              <tr style="background-color: #FAFAFA;">
                <td style="padding: 12px; border: 1px solid #EBEEF5; font-weight: 500;">风险等级分布</td>
                <td style="padding: 12px; border: 1px solid #EBEEF5;">
                  <el-space wrap>
                    <el-tag type="success" size="small">极低: {{ result.risk_distribution?.very_low || 0 }}</el-tag>
                    <el-tag type="success" size="small">低: {{ result.risk_distribution?.low || 0 }}</el-tag>
                    <el-tag type="warning" size="small">中: {{ result.risk_distribution?.medium || 0 }}</el-tag>
                    <el-tag type="danger" size="small">高: {{ result.risk_distribution?.high || 0 }}</el-tag>
                    <el-tag type="danger" size="small">极高: {{ result.risk_distribution?.very_high || 0 }}</el-tag>
                  </el-space>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <div v-if="result.risk_map_image" style="margin-top: 20px">
          <h4 style="margin-bottom: 10px; color: #606266;">风险地图</h4>
          <img :src="`data:image/png;base64,${result.risk_map_image}`" style="width: 100%; border-radius: 4px; border: 1px solid #EBEEF5;" alt="风险地图" />
        </div>

        <div v-if="result.sensitivity_image" style="margin-top: 20px">
          <h4 style="margin-bottom: 10px; color: #606266;">敏感度分析</h4>
          <img :src="`data:image/png;base64,${result.sensitivity_image}`" style="width: 100%; border-radius: 4px; border: 1px solid #EBEEF5;" alt="敏感度分析" />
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
  boundaryFile: null,
  gridSize: 100,
})

const configForm = ref({
  sensitivityLevels: [1.0, 1.3, 1.6],
  thresholds: [0.022, 0.075, 0.155, 0.306],
})

const evaluating = ref(false)
const taskId = ref(null)
const progress = ref(0)
const progressStatus = ref('')
const progressMessage = ref('准备中...')
const taskCompleted = ref(false)
const result = ref(null)

const handleFileSelect = (file, key) => {
  if (key === 'boundary') {
    uploadForm.value.boundaryFile = file
  }
}

const nextStep = () => {
  if (currentStep.value === 0) {
    // 边界文件为可选，如果未上传则使用默认边界
    if (!uploadForm.value.boundaryFile) {
      ElMessage.info('未上传边界文件，将使用默认研究区范围')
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

  try {
    const formData = new FormData()
    if (uploadForm.value.boundaryFile) {
      formData.append('boundary_file', uploadForm.value.boundaryFile.raw)
    }
    formData.append('grid_size', uploadForm.value.gridSize)
    formData.append('sensitivity_levels', JSON.stringify(configForm.value.sensitivityLevels))
    formData.append('thresholds', JSON.stringify(configForm.value.thresholds))

    const task = await evaluationStore.submitDebrisFlowTask(formData)

    if (!task) {
      throw new Error('任务提交失败，请检查网络连接或联系管理员')
    }

    taskId.value = task.id
    progressMessage.value = '评价任务已提交，正在执行...'
    progress.value = 10

    // 轮询任务状态
    result.value = await evaluationStore.pollTaskStatus(task.id)
    
    taskCompleted.value = true
    progress.value = 100
    progressStatus.value = 'success'
    progressMessage.value = '评价完成！正在加载结果到地图...'

    // 加载结果到地图 - 优先使用 GeoTIFF 方式（保留3D效果）
    if (result.value && result.value.tif_data && window.cesiumViewer && window.Cesium) {
      try {
        const { loadDebrisFlowTiff } = await import('@/utils/geoTiffLoader')
        const layerInfo = await loadDebrisFlowTiff(
          window.cesiumViewer, 
          window.Cesium, 
          result.value.tif_data,
          { flyTo: true, duration: 2.5 }
        )
        
        dataStore.addLayer({
          id: `debris_flow_result_${task.id}`,
          name: '泥石流风险评价结果',
          type: 'tiff',
          imageryLayer: layerInfo.imageryLayer,
          bounds: layerInfo.bounds,
          style: 'risk',
          visible: true,
          data: result.value.map_data // 添加GeoJSON数据用于统计
        })
        
        console.log('泥石流风险评价结果已加载为 GeoTIFF 影像图层（保留3D效果）')
        
        // 更新统计信息（计算最高危险性区域数量）
        if (result.value.map_data) {
          dataStore.updateStatistics(result.value.map_data)
        }
        
        ElMessage.success({
          message: '泥石流风险评价完成！结果已加载到地图并自动缩放到可见范围',
          duration: 5000
        })
      } catch (tiffError) {
        console.warn('GeoTIFF 加载失败，降级到 GeoJSON:', tiffError)
        // 降级到 GeoJSON
        if (result.value.map_data) {
          dataStore.addLayer({
            id: `debris_flow_result_${task.id}`,
            name: '泥石流风险评价结果',
            type: 'geojson',
            data: result.value.map_data,
            style: 'risk'
          })
          
          // 更新统计信息
          dataStore.updateStatistics(result.value.map_data)
          
          ElMessage.success({
            message: '泥石流风险评价完成！结果已加载到地图',
            duration: 5000
          })
        }
      }
    } else if (result.value && result.value.map_data) {
      // 使用 GeoJSON 作为备用
      dataStore.addLayer({
        id: `debris_flow_result_${task.id}`,
        name: '泥石流风险评价结果',
        type: 'geojson',
        data: result.value.map_data,
        style: 'risk'
      })
      
      // 更新统计信息
      dataStore.updateStatistics(result.value.map_data)
      
      ElMessage.success({
        message: '泥石流风险评价完成！结果已加载到地图',
        duration: 5000
      })
    }
  } catch (error) {
    console.error('泥石流评价错误:', error)
    progressStatus.value = 'exception'
    progressMessage.value = `评价失败: ${error.message || '未知错误'}`
    ElMessage.error({
      message: `评价失败: ${error.message || '未知错误'}`,
      duration: 5000
    })
    taskCompleted.value = false
  } finally {
    evaluating.value = false
  }
}

const reset = () => {
  currentStep.value = 0
  uploadForm.value = { boundaryFile: null, gridSize: 100 }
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
