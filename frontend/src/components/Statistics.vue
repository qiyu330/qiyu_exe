<template>
  <el-card class="statistics-card">
    <template #header>
      <div class="card-header">
        <span>📈 统计分析</span>
        <el-button size="small" @click="toggleCharts">
          {{ showCharts ? '隐藏图表' : '显示图表' }}
        </el-button>
      </div>
    </template>

    <!-- 统计信息 -->
    <div class="stats-summary">
      <el-statistic title="总数据点" :value="statistics.total" />
      <el-statistic title="平均易发性" :value="statistics.average_value" :precision="2" />
    </div>

    <el-divider />

    <!-- 风险等级统计 -->
    <div class="level-stats">
      <div class="level-item" v-for="(count, level) in statistics.by_level" :key="level">
        <span class="level-label">{{ getLevelName(level) }}</span>
        <el-tag :type="getLevelType(level)" size="large">{{ count }}</el-tag>
      </div>
    </div>

    <!-- 图表展示 -->
    <div v-show="showCharts" class="charts-container">
      <el-divider />
      <div ref="pieChartRef" class="chart"></div>
      <div ref="barChartRef" class="chart"></div>
      <div ref="radarChartRef" class="chart"></div>
    </div>
  </el-card>
</template>

<script setup>
import { ref, watch, onMounted, nextTick } from 'vue'
import { useDataStore } from '@/stores/data'
import { storeToRefs } from 'pinia'
import * as echarts from 'echarts'

const dataStore = useDataStore()
const { statistics } = storeToRefs(dataStore)

const showCharts = ref(true)
const pieChartRef = ref(null)
const barChartRef = ref(null)
const radarChartRef = ref(null)

let pieChart = null
let barChart = null
let radarChart = null

const levelNames = {
  very_low: '极低风险',
  low: '低风险',
  medium: '中风险',
  high: '高风险',
  very_high: '极高风险',
}

const levelColors = {
  very_low: '#00b894',
  low: '#2ed573',
  medium: '#ffa502',
  high: '#ff4757',
  very_high: '#d63031',
}

const getLevelName = (level) => levelNames[level] || level
const getLevelType = (level) => {
  const typeMap = {
    very_low: 'success',
    low: 'success',
    medium: 'warning',
    high: 'danger',
    very_high: 'danger',
  }
  return typeMap[level] || 'info'
}

const toggleCharts = () => {
  showCharts.value = !showCharts.value
  if (showCharts.value) {
    nextTick(() => {
      initCharts()
    })
  }
}

const initCharts = () => {
  if (!pieChartRef.value || !barChartRef.value || !radarChartRef.value) return

  // 饼图
  if (!pieChart) {
    pieChart = echarts.init(pieChartRef.value)
  }
  pieChart.setOption({
    title: { text: '风险等级分布', left: 'center', top: '10' },
    tooltip: { trigger: 'item' },
    legend: { orient: 'vertical', left: 'left', top: 'middle' },
    series: [
      {
        name: '数量',
        type: 'pie',
        radius: ['40%', '70%'],
        center: ['60%', '55%'],
        avoidLabelOverlap: false,
        itemStyle: {
          borderRadius: 8,
          borderColor: '#fff',
          borderWidth: 2
        },
        label: { show: false, position: 'center' },
        emphasis: {
          label: { show: true, fontSize: '18', fontWeight: 'bold' },
          scale: true,
          scaleSize: 10
        },
        data: Object.entries(statistics.value.by_level).map(([level, count]) => ({
          name: levelNames[level],
          value: count,
          itemStyle: { color: levelColors[level] },
        })),
        animationType: 'scale',
        animationEasing: 'elasticOut',
        animationDelay: function (idx) {
          return Math.random() * 200;
        }
      },
    ],
  })

  // 柱状图
  if (!barChart) {
    barChart = echarts.init(barChartRef.value)
  }
  barChart.setOption({
    title: { text: '各风险等级数量', left: 'center', top: '10' },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    xAxis: {
      type: 'category',
      data: Object.keys(statistics.value.by_level).map((level) => levelNames[level]),
      axisTick: { alignWithLabel: true }
    },
    yAxis: { type: 'value' },
    series: [
      {
        name: '数量',
        type: 'bar',
        barWidth: '50%',
        itemStyle: {
          borderRadius: [4, 4, 0, 0]
        },
        data: Object.entries(statistics.value.by_level).map(([level, count]) => ({
          value: count,
          itemStyle: {
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: levelColors[level] },
              { offset: 1, color: adjustColorOpacity(levelColors[level], 0.4) }
            ])
          },
        })),
        animationDelay: function (idx) {
          return idx * 100;
        }
      },
    ],
  })

  // 雷达图
  if (!radarChart) {
    radarChart = echarts.init(radarChartRef.value)
  }
  const maxValue = Math.max(...Object.values(statistics.value.by_level))
  radarChart.setOption({
    title: { text: '风险评估雷达图', left: 'center', top: '10' },
    tooltip: {},
    radar: {
      indicator: Object.keys(statistics.value.by_level).map((level) => ({
        name: levelNames[level],
        max: maxValue * 1.2 || 100,
      })),
      splitNumber: 5,
      splitArea: {
        areaStyle: {
          color: ['rgba(255,255,255,1)', 'rgba(245,245,245,1)'],
        }
      },
      axisLine: { lineStyle: { color: '#ccc' } },
      splitLine: { lineStyle: { color: '#e0e0e0' } }
    },
    series: [
      {
        name: '风险分布',
        type: 'radar',
        data: [
          {
            value: Object.values(statistics.value.by_level),
            name: '数据点数量',
            symbol: 'circle',
            symbolSize: 6,
            areaStyle: {
              color: new echarts.graphic.RadialGradient(0.5, 0.5, 1, [
                { offset: 0, color: 'rgba(64, 158, 255, 0.2)' },
                { offset: 1, color: 'rgba(64, 158, 255, 0.6)' }
              ])
            },
            lineStyle: { width: 2, color: '#409EFF' },
            itemStyle: { color: '#409EFF', borderColor: '#fff', borderWidth: 2 }
          },
        ],
        animationDuration: 1500
      },
    ],
  })
}

// 辅助函数：调整颜色透明度
const adjustColorOpacity = (hex, opacity) => {
  let r = 0, g = 0, b = 0;
  // Handle 3 char hex
  if (hex.length == 4) {
    r = "0x" + hex[1] + hex[1];
    g = "0x" + hex[2] + hex[2];
    b = "0x" + hex[3] + hex[3];
  }
  // Handle 6 char hex
  else if (hex.length == 7) {
    r = "0x" + hex[1] + hex[2];
    g = "0x" + hex[3] + hex[4];
    b = "0x" + hex[5] + hex[6];
  }
  return "rgba(" + +r + "," + +g + "," + +b + "," + opacity + ")";
}

// 监听统计数据变化
watch(
  statistics,
  () => {
    if (showCharts.value) {
      nextTick(() => {
        initCharts()
      })
    }
  },
  { deep: true }
)

onMounted(() => {
  if (showCharts.value) {
    nextTick(() => {
      initCharts()
    })
  }
})
</script>

<style scoped>
.statistics-card {
  margin-top: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: bold;
  font-size: 16px;
}

.stats-summary {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 15px;
  margin-bottom: 15px;
}

.level-stats {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.level-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px;
  background: #f5f7fa;
  border-radius: 4px;
}

.level-label {
  font-weight: 500;
}

.charts-container {
  margin-top: 20px;
}

.chart {
  width: 100%;
  height: 300px;
  margin-bottom: 20px;
}
</style>
