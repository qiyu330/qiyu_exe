<template>
  <div class="report-manager">
    <!-- 筛选条件 -->
    <el-card class="filter-card" shadow="never">
      <el-form :inline="true" :model="filters" class="filter-form">
        <el-form-item label="时间范围">
          <el-date-picker
            v-model="filters.dateRange"
            type="datetimerange"
            range-separator="至"
            start-placeholder="开始时间"
            end-placeholder="结束时间"
            format="YYYY-MM-DD HH:mm"
            value-format="YYYY-MM-DD HH:mm:ss"
            :shortcuts="dateShortcuts"
          />
        </el-form-item>
        <el-form-item label="类别">
          <el-select v-model="filters.category" placeholder="全部类别" clearable style="width: 120px">
            <el-option label="滑坡" value="滑坡" />
            <el-option label="泥石流" value="泥石流" />
            <el-option label="崩塌" value="崩塌" />
            <el-option label="地面塌陷" value="地面塌陷" />
          </el-select>
        </el-form-item>
        <el-form-item label="预警级别">
          <el-select v-model="filters.level" placeholder="全部级别" clearable style="width: 120px">
            <el-option label="红色" value="红色">
              <span class="level-option level-red">红色</span>
            </el-option>
            <el-option label="橙色" value="橙色">
              <span class="level-option level-orange">橙色</span>
            </el-option>
            <el-option label="黄色" value="黄色">
              <span class="level-option level-yellow">黄色</span>
            </el-option>
            <el-option label="蓝色" value="蓝色">
              <span class="level-option level-blue">蓝色</span>
            </el-option>
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSearch">
            <el-icon><Search /></el-icon>
            搜索
          </el-button>
          <el-button @click="handleReset">
            <el-icon><Refresh /></el-icon>
            重置
          </el-button>
          <el-button type="success" @click="handleAdd">
            <el-icon><Plus /></el-icon>
            新增报告
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 报告列表表格 -->
    <el-card class="table-card" shadow="never">
      <el-table
        :data="reports"
        v-loading="loading"
        stripe
        border
        style="width: 100%"
      >
        <el-table-column prop="序号" label="序号" width="70" align="center" />
        <el-table-column prop="发布时间" label="发布时间" width="170" />
        <el-table-column prop="结束时间" label="结束时间" width="170">
          <template #default="{ row }">
            {{ row.结束时间 || '进行中' }}
          </template>
        </el-table-column>
        <el-table-column prop="类别" label="类别" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="getCategoryType(row.类别)">{{ row.类别 }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="预警级别" label="预警级别" width="100" align="center">
          <template #default="{ row }">
            <el-tag :class="'level-tag-' + row.预警级别">{{ row.预警级别 }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="影响范围" label="影响范围" min-width="150" />
        <el-table-column prop="发布作者" label="发布作者" width="120" align="center" />
        <el-table-column prop="持续时间" label="持续时间" width="120" align="center" />
        <el-table-column label="操作" width="200" align="center" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click="handleView(row)">
              <el-icon><View /></el-icon>
              查看
            </el-button>
            <el-button type="warning" link size="small" @click="handleEdit(row)">
              <el-icon><Edit /></el-icon>
              修改
            </el-button>
            <el-button type="danger" link size="small" @click="handleDelete(row)">
              <el-icon><Delete /></el-icon>
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 查看详情对话框 -->
    <el-dialog
      v-model="viewDialogVisible"
      title="报告详情"
      width="700px"
      destroy-on-close
    >
      <el-descriptions :column="2" border v-if="currentReport">
        <el-descriptions-item label="序号">{{ currentReport.序号 }}</el-descriptions-item>
        <el-descriptions-item label="类别">
          <el-tag :type="getCategoryType(currentReport.类别)">{{ currentReport.类别 }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="发布时间">{{ currentReport.发布时间 }}</el-descriptions-item>
        <el-descriptions-item label="结束时间">{{ currentReport.结束时间 || '进行中' }}</el-descriptions-item>
        <el-descriptions-item label="预警级别">
          <el-tag :class="'level-tag-' + currentReport.预警级别">{{ currentReport.预警级别 }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="持续时间">{{ currentReport.持续时间 }}</el-descriptions-item>
        <el-descriptions-item label="发布作者">{{ currentReport.发布作者 }}</el-descriptions-item>
        <el-descriptions-item label="影响范围" :span="2">{{ currentReport.影响范围 }}</el-descriptions-item>
      </el-descriptions>
      
      <!-- 关联地图预览区域 -->
      <div class="map-preview" v-if="currentReport && currentReport.地图数据">
        <h4>关联地图</h4>
        <div class="map-placeholder">
          <el-icon :size="48"><MapLocation /></el-icon>
          <p>地图数据预览</p>
        </div>
      </div>
      
      <template #footer>
        <el-button @click="viewDialogVisible = false">关闭</el-button>
        <el-button type="primary" @click="handleEditFromView">编辑</el-button>
      </template>
    </el-dialog>

    <!-- 编辑/新增对话框 -->
    <el-dialog
      v-model="editDialogVisible"
      :title="isEditing ? '编辑报告' : '新增报告'"
      width="600px"
      destroy-on-close
    >
      <el-form
        ref="formRef"
        :model="editForm"
        :rules="formRules"
        label-width="100px"
      >
        <el-form-item label="类别" prop="类别">
          <el-select v-model="editForm.类别" placeholder="请选择类别" style="width: 100%">
            <el-option label="滑坡" value="滑坡" />
            <el-option label="泥石流" value="泥石流" />
            <el-option label="崩塌" value="崩塌" />
            <el-option label="地面塌陷" value="地面塌陷" />
          </el-select>
        </el-form-item>
        <el-form-item label="预警级别" prop="预警级别">
          <el-select v-model="editForm.预警级别" placeholder="请选择预警级别" style="width: 100%">
            <el-option label="红色" value="红色" />
            <el-option label="橙色" value="橙色" />
            <el-option label="黄色" value="黄色" />
            <el-option label="蓝色" value="蓝色" />
          </el-select>
        </el-form-item>
        <el-form-item label="发布时间" prop="发布时间">
          <el-date-picker
            v-model="editForm.发布时间"
            type="datetime"
            placeholder="选择发布时间"
            format="YYYY-MM-DD HH:mm:ss"
            value-format="YYYY-MM-DD HH:mm:ss"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="结束时间">
          <el-date-picker
            v-model="editForm.结束时间"
            type="datetime"
            placeholder="选择结束时间（可选）"
            format="YYYY-MM-DD HH:mm:ss"
            value-format="YYYY-MM-DD HH:mm:ss"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="影响范围" prop="影响范围">
          <el-input
            v-model="editForm.影响范围"
            type="textarea"
            :rows="2"
            placeholder="请输入影响范围描述"
          />
        </el-form-item>
        <el-form-item label="发布作者" prop="发布作者">
          <el-input v-model="editForm.发布作者" placeholder="请输入发布作者" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSave" :loading="saving">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Refresh, Plus, View, Edit, Delete, MapLocation } from '@element-plus/icons-vue'
import { useReportStore } from '@/stores/report'
import { useAuthStore } from '@/stores/auth'

const reportStore = useReportStore()
const authStore = useAuthStore()

// 状态
const loading = computed(() => reportStore.loading)
const reports = computed(() => reportStore.reports)
const viewDialogVisible = ref(false)
const editDialogVisible = ref(false)
const currentReport = ref(null)
const isEditing = ref(false)
const saving = ref(false)
const formRef = ref(null)

// 筛选条件
const filters = reactive({
  dateRange: null,
  category: '',
  level: ''
})

// 编辑表单
const editForm = reactive({
  id: null,
  类别: '',
  预警级别: '',
  发布时间: '',
  结束时间: '',
  影响范围: '',
  发布作者: ''
})

// 表单验证规则
const formRules = {
  类别: [{ required: true, message: '请选择类别', trigger: 'change' }],
  预警级别: [{ required: true, message: '请选择预警级别', trigger: 'change' }],
  发布时间: [{ required: true, message: '请选择发布时间', trigger: 'change' }],
  影响范围: [{ required: true, message: '请输入影响范围', trigger: 'blur' }],
  发布作者: [{ required: true, message: '请输入发布作者', trigger: 'blur' }]
}

// 日期快捷选项
const dateShortcuts = [
  {
    text: '最近一周',
    value: () => {
      const end = new Date()
      const start = new Date()
      start.setTime(start.getTime() - 3600 * 1000 * 24 * 7)
      return [start, end]
    }
  },
  {
    text: '最近一个月',
    value: () => {
      const end = new Date()
      const start = new Date()
      start.setTime(start.getTime() - 3600 * 1000 * 24 * 30)
      return [start, end]
    }
  },
  {
    text: '最近三个月',
    value: () => {
      const end = new Date()
      const start = new Date()
      start.setTime(start.getTime() - 3600 * 1000 * 24 * 90)
      return [start, end]
    }
  }
]

// 获取类别标签类型
const getCategoryType = (category) => {
  const types = {
    '滑坡': 'warning',
    '泥石流': 'danger',
    '崩塌': 'info',
    '地面塌陷': ''
  }
  return types[category] || ''
}

// 搜索
const handleSearch = async () => {
  const filterParams = {}
  if (filters.dateRange && filters.dateRange.length === 2) {
    filterParams.startTime = filters.dateRange[0]
    filterParams.endTime = filters.dateRange[1]
  }
  if (filters.category) {
    filterParams.category = filters.category
  }
  if (filters.level) {
    filterParams.level = filters.level
  }
  await reportStore.fetchReports(filterParams)
}

// 重置筛选
const handleReset = () => {
  filters.dateRange = null
  filters.category = ''
  filters.level = ''
  reportStore.fetchReports()
}

// 新增报告
const handleAdd = () => {
  isEditing.value = false
  Object.assign(editForm, {
    id: null,
    类别: '',
    预警级别: '',
    发布时间: new Date().toISOString().slice(0, 19).replace('T', ' '),
    结束时间: '',
    影响范围: '',
    发布作者: authStore.user?.username || 'adminqyy'
  })
  editDialogVisible.value = true
}

// 查看报告
const handleView = (row) => {
  currentReport.value = row
  viewDialogVisible.value = true
}

// 从查看页面进入编辑
const handleEditFromView = () => {
  viewDialogVisible.value = false
  handleEdit(currentReport.value)
}

// 编辑报告
const handleEdit = (row) => {
  isEditing.value = true
  Object.assign(editForm, {
    id: row.id,
    类别: row.类别,
    预警级别: row.预警级别,
    发布时间: row.发布时间,
    结束时间: row.结束时间 || '',
    影响范围: row.影响范围,
    发布作者: row.发布作者
  })
  editDialogVisible.value = true
}

// 保存报告
const handleSave = async () => {
  if (!formRef.value) return
  
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    
    saving.value = true
    try {
      const reportData = {
        类别: editForm.类别,
        预警级别: editForm.预警级别,
        发布时间: editForm.发布时间,
        结束时间: editForm.结束时间 || null,
        影响范围: editForm.影响范围,
        发布作者: editForm.发布作者
      }
      
      let success
      if (isEditing.value) {
        success = await reportStore.updateReport(editForm.id, reportData)
        if (success) {
          ElMessage.success('报告更新成功')
          // 刷新列表
          await reportStore.fetchReports()
        } else {
          ElMessage.error('报告更新失败')
        }
      } else {
        const result = await reportStore.createReport(reportData)
        if (result) {
          ElMessage.success('报告创建成功')
        } else {
          ElMessage.error('报告创建失败')
        }
      }
      
      if (success !== false) {
        editDialogVisible.value = false
      }
    } finally {
      saving.value = false
    }
  })
}

// 删除报告
const handleDelete = async (row) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除序号为 ${row.序号} 的报告吗？`,
      '删除确认',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    const success = await reportStore.deleteReport(row.id)
    if (success) {
      ElMessage.success('报告删除成功')
    } else {
      ElMessage.error('报告删除失败')
    }
  } catch {
    // 用户取消删除
  }
}

// 初始化加载数据
onMounted(() => {
  reportStore.fetchReports()
})
</script>


<style scoped>
.report-manager {
  padding: 20px;
  height: 100%;
  overflow-y: auto;
}

.filter-card {
  margin-bottom: 20px;
}

.filter-form {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.table-card {
  height: calc(100% - 120px);
}

.level-option {
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
}

.level-red {
  background-color: #fef0f0;
  color: #f56c6c;
}

.level-orange {
  background-color: #fdf6ec;
  color: #e6a23c;
}

.level-yellow {
  background-color: #faecd8;
  color: #b88230;
}

.level-blue {
  background-color: #ecf5ff;
  color: #409eff;
}

:deep(.level-tag-红色) {
  background-color: #f56c6c !important;
  border-color: #f56c6c !important;
  color: white !important;
}

:deep(.level-tag-橙色) {
  background-color: #e6a23c !important;
  border-color: #e6a23c !important;
  color: white !important;
}

:deep(.level-tag-黄色) {
  background-color: #f2c037 !important;
  border-color: #f2c037 !important;
  color: #333 !important;
}

:deep(.level-tag-蓝色) {
  background-color: #409eff !important;
  border-color: #409eff !important;
  color: white !important;
}

.map-preview {
  margin-top: 20px;
  padding-top: 20px;
  border-top: 1px solid #ebeef5;
}

.map-preview h4 {
  margin: 0 0 10px 0;
  color: #303133;
}

.map-placeholder {
  height: 200px;
  background: #f5f7fa;
  border-radius: 4px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #909399;
}

.map-placeholder p {
  margin-top: 10px;
}
</style>
