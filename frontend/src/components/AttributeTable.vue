<template>
  <el-dialog
    v-model="dialogVisible"
    :title="`属性表 - ${layerName}`"
    width="80%"
    :close-on-click-modal="false"
    @close="handleClose"
    class="attribute-table-dialog"
  >
    <!-- 工具栏 -->
    <div class="toolbar">
      <div class="toolbar-left">
        <el-input
          v-model="searchKeyword"
          placeholder="搜索关键词..."
          clearable
          size="default"
          class="search-input"
          @input="handleSearch"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
      </div>
      <div class="toolbar-right">
        <el-button type="primary" size="default" @click="handleAdd">
          <el-icon><Plus /></el-icon>
          添加记录
        </el-button>
        <el-button 
          type="danger" 
          size="default" 
          :disabled="selectedRows.length === 0"
          @click="handleBatchDelete"
        >
          <el-icon><Delete /></el-icon>
          删除选中
        </el-button>
      </div>
    </div>

    <!-- 数据量提示 -->
    <el-alert
      v-if="shouldLimitDisplay && currentPage === 1 && pageSize === 20 && !searchKeyword"
      type="info"
      :closable="false"
      style="margin-bottom: 12px"
    >
      数据量较大（{{ totalCount }} 条），默认显示前 5 条记录。请使用分页或搜索功能查看更多数据。
    </el-alert>

    <!-- 数据表格 -->
    <el-table
      ref="tableRef"
      :data="displayData"
      border
      stripe
      height="400"
      @selection-change="handleSelectionChange"
      @cell-dblclick="handleCellDblClick"
      class="attribute-table"
    >
      <el-table-column type="selection" width="50" />
      <el-table-column type="index" label="序号" width="60" />
      <el-table-column
        v-for="col in columns"
        :key="col.prop"
        :prop="col.prop"
        :label="col.label"
        :min-width="col.width || 120"
        show-overflow-tooltip
      >
        <template #default="{ row, column }">
          <template v-if="editingCell.rowId === row._id && editingCell.prop === column.property">
            <el-input
              v-model="editingCell.value"
              size="small"
              @blur="saveEdit(row)"
              @keyup.enter="saveEdit(row)"
              ref="editInputRef"
              autofocus
            />
          </template>
          <template v-else>
            {{ row[column.property] }}
          </template>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="100" fixed="right">
        <template #default="{ row }">
          <el-button type="danger" size="small" link @click="handleDelete(row)">
            <el-icon><Delete /></el-icon>
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 分页 -->
    <div class="pagination-wrapper">
      <el-pagination
        v-model:current-page="currentPage"
        v-model:page-size="pageSize"
        :page-sizes="[10, 20, 50, 100]"
        :total="totalCount"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="handleSizeChange"
        @current-change="handlePageChange"
      />
    </div>

    <!-- 添加记录对话框 -->
    <el-dialog
      v-model="addDialogVisible"
      title="添加记录"
      width="500px"
      append-to-body
    >
      <el-form :model="newRecord" label-width="100px">
        <el-form-item
          v-for="col in editableColumns"
          :key="col.prop"
          :label="col.label"
        >
          <el-input v-model="newRecord[col.prop]" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="addDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmAdd">确认添加</el-button>
      </template>
    </el-dialog>
  </el-dialog>
</template>

<script setup>
import { ref, computed, watch, nextTick } from 'vue'
import { Search, Plus, Delete } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'

const props = defineProps({
  visible: {
    type: Boolean,
    default: false
  },
  layerId: {
    type: String,
    default: ''
  },
  layerName: {
    type: String,
    default: '未命名图层'
  },
  features: {
    type: Array,
    default: () => []
  }
})

const emit = defineEmits(['update:visible', 'update', 'delete', 'add', 'close'])

// 对话框可见性
const dialogVisible = computed({
  get: () => props.visible,
  set: (val) => emit('update:visible', val)
})

// 搜索关键词
const searchKeyword = ref('')

// 分页
const currentPage = ref(1)
const pageSize = ref(20)

// 选中行
const selectedRows = ref([])

// 编辑状态
const editingCell = ref({
  rowId: null,
  prop: null,
  value: null,
  originalValue: null
})

// 添加记录对话框
const addDialogVisible = ref(false)
const newRecord = ref({})

// 表格引用
const tableRef = ref(null)
const editInputRef = ref(null)

// 将 features 转换为表格数据
const tableData = computed(() => {
  if (!props.features || props.features.length === 0) return []
  
  return props.features.map((feature, index) => {
    const properties = feature.properties || {}
    return {
      _id: feature.id || index,
      _featureIndex: index,
      ...properties
    }
  })
})

// 动态生成列
const columns = computed(() => {
  if (tableData.value.length === 0) return []
  
  const firstRow = tableData.value[0]
  const cols = []
  
  for (const key in firstRow) {
    if (key.startsWith('_')) continue // 跳过内部字段
    cols.push({
      prop: key,
      label: key,
      width: key === 'level' ? 100 : 120
    })
  }
  
  return cols
})

// 可编辑列（排除内部字段）
const editableColumns = computed(() => {
  return columns.value.filter(col => !col.prop.startsWith('_'))
})

// 搜索过滤后的数据
const filteredData = computed(() => {
  let data = tableData.value
  
  // 关键词过滤
  if (searchKeyword.value.trim()) {
    const keyword = searchKeyword.value.toLowerCase().trim()
    data = data.filter(row => {
      return Object.keys(row).some(key => {
        if (key.startsWith('_')) return false
        const value = row[key]
        if (value === null || value === undefined) return false
        return String(value).toLowerCase().includes(keyword)
      })
    })
  }
  
  return data
})

// 总记录数
const totalCount = computed(() => filteredData.value.length)

// 分页后的数据
const paginatedData = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  const end = start + pageSize.value
  return filteredData.value.slice(start, end)
})

// 判断是否需要限制显示（数据量大或加载慢时）
const shouldLimitDisplay = computed(() => {
  return tableData.value.length > 100
})

// 实际显示的数据（如果数据量大，默认只显示前5条）
const displayData = computed(() => {
  if (shouldLimitDisplay.value && !searchKeyword.value && currentPage.value === 1 && pageSize.value === 20) {
    // 首次加载且数据量大时，只显示前5条
    return filteredData.value.slice(0, 5)
  }
  return paginatedData.value
})

// 处理搜索
const handleSearch = () => {
  currentPage.value = 1
}

// 处理选择变化
const handleSelectionChange = (selection) => {
  selectedRows.value = selection
}

// 处理单元格双击编辑
const handleCellDblClick = (row, column) => {
  if (column.property && !column.property.startsWith('_')) {
    editingCell.value = {
      rowId: row._id,
      prop: column.property,
      value: row[column.property],
      originalValue: row[column.property]
    }
    nextTick(() => {
      if (editInputRef.value) {
        editInputRef.value.focus()
      }
    })
  }
}

// 保存编辑
const saveEdit = (row) => {
  if (editingCell.value.value !== editingCell.value.originalValue) {
    const updatedFeature = {
      ...props.features[row._featureIndex],
      properties: {
        ...props.features[row._featureIndex].properties,
        [editingCell.value.prop]: editingCell.value.value
      }
    }
    emit('update', updatedFeature)
    ElMessage.success('属性已更新')
  }
  
  editingCell.value = {
    rowId: null,
    prop: null,
    value: null,
    originalValue: null
  }
}

// 处理添加
const handleAdd = () => {
  newRecord.value = {}
  editableColumns.value.forEach(col => {
    newRecord.value[col.prop] = ''
  })
  addDialogVisible.value = true
}

// 确认添加
const confirmAdd = () => {
  const newFeature = {
    type: 'Feature',
    properties: { ...newRecord.value },
    geometry: null
  }
  emit('add', newFeature)
  addDialogVisible.value = false
  ElMessage.success('记录已添加')
}

// 处理删除
const handleDelete = (row) => {
  ElMessageBox.confirm(
    '确定要删除这条记录吗？',
    '删除确认',
    {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    }
  ).then(() => {
    emit('delete', row._id)
    ElMessage.success('记录已删除')
  }).catch(() => {})
}

// 批量删除
const handleBatchDelete = () => {
  ElMessageBox.confirm(
    `确定要删除选中的 ${selectedRows.value.length} 条记录吗？`,
    '批量删除确认',
    {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    }
  ).then(() => {
    selectedRows.value.forEach(row => {
      emit('delete', row._id)
    })
    selectedRows.value = []
    ElMessage.success('记录已删除')
  }).catch(() => {})
}

// 处理分页大小变化
const handleSizeChange = (size) => {
  pageSize.value = size
  currentPage.value = 1
}

// 处理页码变化
const handlePageChange = (page) => {
  currentPage.value = page
}

// 处理关闭
const handleClose = () => {
  emit('close')
}

// 监听 visible 变化，重置状态
watch(() => props.visible, (newVal) => {
  if (newVal) {
    searchKeyword.value = ''
    currentPage.value = 1
    selectedRows.value = []
    editingCell.value = {
      rowId: null,
      prop: null,
      value: null,
      originalValue: null
    }
  }
})
</script>

<style scoped>
.attribute-table-dialog :deep(.el-dialog__body) {
  padding: 16px 20px;
}

.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.toolbar-left {
  display: flex;
  gap: 12px;
}

.toolbar-right {
  display: flex;
  gap: 8px;
}

.search-input {
  width: 280px;
}

.attribute-table {
  width: 100%;
}

.pagination-wrapper {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}
</style>
