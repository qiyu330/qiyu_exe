<template>
  <div class="dashboard-container">
    <!-- 顶部统计卡片行 -->
    <div class="stats-row">
      <div class="stat-card" v-for="(stat, index) in topStats" :key="index">
        <div class="stat-header">
          <span class="stat-title">{{ stat.title }}</span>
          <span class="stat-subtitle">区域维度</span>
        </div>
        <div class="stat-body">
          <div class="stat-chart" v-if="index < 4">
            <el-progress type="circle" :percentage="stat.percentage" :width="60" :color="stat.color" :stroke-width="8" :show-text="false" />
            <div class="circle-text">{{ stat.value }}</div>
          </div>
          <div class="stat-chart" v-else>
             <div :ref="el => { if (el && index === 4) gaugeChartRef = el }" class="gauge-chart"></div>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ stat.percentage }}%</div>
            <div class="stat-desc">{{ stat.desc }}</div>
          </div>
        </div>
      </div>
    </div>

    <!-- 中间行：主趋势图 + 右侧饼图 -->
    <div class="middle-row">
      <div class="main-chart-card">
        <div class="card-header">
          <h3>地灾趋势分析</h3>
          <div class="header-controls">
            <el-select v-model="timeRange" size="small" style="width: 100px">
              <el-option label="全月份" value="all" />
            </el-select>
          </div>
        </div>
        <div class="main-chart-content">
          <!-- 图表在左侧 -->
          <div ref="lineChartRef" class="main-line-chart"></div>
          
          <!-- 数据在右侧 -->
          <div class="chart-stats-right">
            <div class="total-stat">
              <div class="label">综合评估值</div>
              <div class="value">4.182</div>
              <div ref="miniChart1Ref" class="mini-chart"></div>
            </div>
             <div class="total-stat">
              <div class="label">预警指数</div>
              <div class="value">12.346</div>
              <div ref="miniChart2Ref" class="mini-chart"></div>
            </div>
             <div class="total-stat">
              <div class="label">风险系数</div>
              <div class="value">5.468</div>
              <div ref="miniChart3Ref" class="mini-chart"></div>
            </div>
          </div>
        </div>
      </div>

      <div class="side-chart-card">
        <div class="card-header">
          <h3>灾害类型占比</h3>
          <div class="header-controls">
             <el-select v-model="pieRange" size="small" style="width: 80px">
              <el-option label="全部" value="all" />
            </el-select>
          </div>
        </div>
        <div class="side-chart-content">
          <div ref="pieChartRef" class="side-pie-chart"></div>
          <div class="project-list">
            <div class="list-header">
              <span>PROJECT ITEM</span>
              <span>CITY</span>
              <span>TOTAL</span>
            </div>
            <div class="list-item" v-for="(item, i) in projectItems" :key="i">
              <span class="item-name"><span class="dot" :style="{background: item.color}"></span>{{ item.name }}</span>
              <span>{{ item.city }}</span>
              <span>{{ item.total }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 底部行：柱状图 + 时间轴 -->
    <div class="bottom-row">
      <div class="bar-chart-card">
        <div class="card-header">
          <h3>区域灾害统计</h3>
          <div class="header-controls">
             <el-select v-model="barRange" size="small" style="width: 100px">
              <el-option label="所有月份" value="all" />
            </el-select>
          </div>
        </div>
        <div ref="barChartRef" class="bar-chart"></div>
      </div>
      <div class="timeline-card">
         <div class="card-header">
          <h3>历史数据回溯</h3>
           <div class="header-controls">
             <el-select v-model="timeYear" size="small" style="width: 100px">
              <el-option label="2020-2024" value="all" />
            </el-select>
          </div>
        </div>
        <div class="timeline-content">
          <div class="timeline-wrapper">
             <div class="timeline-line"></div>
             <div class="timeline-point" v-for="(year, idx) in [2019, 2020, 2021, 2022, 2023, 2024, 2025]" :key="year" 
                  :style="{ left: ((year-2019)/6)*90 + '%' }">
               <div class="point-top-text" v-if="idx % 2 !== 0">
                 <span class="month">0{{ idx + 2 }}</span>
                 <span class="sub-text">回溯时间</span>
               </div>
               <div class="point-dot" :class="{active: year === 2021}"></div>
               <div class="point-year" :class="{active: year === 2021}">{{ year }}</div>
               <div class="point-bottom-text" v-if="idx % 2 === 0">
                  <span class="month">0{{ idx + 1 }}</span>
                  <span class="sub-text">回溯时间</span>
               </div>
             </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, nextTick } from 'vue'
import * as echarts from 'echarts'

const timeRange = ref('all')
const pieRange = ref('all')
const barRange = ref('all')
const timeYear = ref('all')

const topStats = [
  { title: '滑坡隐患', percentage: 25, value: '01', desc: '低风险区', color: '#409EFF' },
  { title: '崩塌隐患', percentage: 50, value: '02', desc: '中风险区', color: '#67C23A' },
  { title: '泥石流', percentage: 75, value: '03', desc: '高风险区', color: '#E6A23C' },
  { title: '地面沉降', percentage: 100, value: '04', desc: '极高风险', color: '#F56C6C' },
  { title: '综合评分', percentage: 58, value: '58%', desc: '仪表盘', color: '#909399' },
]

const projectItems = [
  { name: '滑坡 01', city: '21', total: '12038', color: '#FF9F43' },
  { name: '崩塌 02', city: '2', total: '8888', color: '#2b5de6' },
  { name: '泥石流 03', city: '13', total: '1288', color: '#28C76F' },
  { name: '地面沉降 04', city: '56', total: '2345', color: '#F56C6C' },
]

const lineChartRef = ref(null)
const pieChartRef = ref(null)
const barChartRef = ref(null)
const gaugeChartRef = ref(null)
const miniChart1Ref = ref(null)
const miniChart2Ref = ref(null)
const miniChart3Ref = ref(null)

let lineChart, pieChart, barChart, gaugeChart
let miniChart1, miniChart2, miniChart3

onMounted(() => {
  nextTick(() => {
    initCharts()
    window.addEventListener('resize', resizeCharts)
  })
})

onUnmounted(() => {
  window.removeEventListener('resize', resizeCharts)
  disposeCharts()
})

const disposeCharts = () => {
    lineChart?.dispose()
    pieChart?.dispose()
    barChart?.dispose()
    gaugeChart?.dispose()
    miniChart1?.dispose()
    miniChart2?.dispose()
    miniChart3?.dispose()
}

const initCharts = () => {
  // 1. Line Chart
  if (lineChartRef.value) {
    lineChart = echarts.init(lineChartRef.value)
    lineChart.setOption({
      grid: { left: '3%', right: '4%', bottom: '3%', top: '15%', containLabel: true },
      tooltip: { trigger: 'axis' },
      legend: { 
          data: ['预测趋势', '实际监测'], 
          top: 0, 
          right: 20,
          itemWidth: 25,
          itemHeight: 14,
          textStyle: { fontWeight: 'bold' } 
      },
      xAxis: {
        type: 'category',
        boundaryGap: false,
        data: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
        axisLine: { lineStyle: { color: '#e0e6ed', width: 2 } },
        axisLabel: { color: '#999', fontWeight: 'bold' },
        axisTick: { show: false }
      },
      yAxis: {
        type: 'value',
        splitLine: { lineStyle: { type: 'dashed', color: '#f0f0f0' } },
        axisLabel: { color: '#999', fontWeight: 'bold' }
      },
      series: [
        {
          name: '预测趋势',
          type: 'line',
          smooth: 0.4,
          showSymbol: false,
          symbolSize: 8,
          lineStyle: { width: 4, color: '#5b8ff9' },
          itemStyle: { color: '#5b8ff9', borderWidth: 2, borderColor: '#fff' },
          areaStyle: {
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: 'rgba(91,143,249,0.4)' },
              { offset: 1, color: 'rgba(91,143,249,0.01)' }
            ])
          },
          data: [150, 230, 224, 218, 135, 147, 260]
        },
        {
          name: '实际监测',
          type: 'line',
          smooth: 0.4,
          showSymbol: false,
          symbolSize: 8,
          lineStyle: { width: 4, color: '#5ad8a6' },
          itemStyle: { color: '#5ad8a6', borderWidth: 2, borderColor: '#fff' },
          areaStyle: {
             color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: 'rgba(90, 216, 166, 0.4)' },
              { offset: 1, color: 'rgba(90, 216, 166, 0.01)' }
            ])
          },
          data: [120, 180, 150, 250, 180, 210, 200]
        }
      ]
    })
  }

  // 2. Main Pie Chart
  if (pieChartRef.value) {
    pieChart = echarts.init(pieChartRef.value)
    pieChart.setOption({
      title: {
        text: '2,9283预测点',
        subtext: '+28.2%',
        left: 'center',
        top: '38%',
        textStyle: { fontSize: 24, fontWeight: 'bold', color: '#333' },
        subtextStyle: { fontSize: 16, color: '#67C23A', fontWeight: 'bold' }
      },
      tooltip: { trigger: 'item' },
      legend: { show: false },
      series: [
        {
          name: 'Data',
          type: 'pie',
          radius: ['60%', '75%'],
          center: ['50%', '50%'],
          avoidLabelOverlap: false,
          itemStyle: {
            borderRadius: 8,
            borderColor: '#fff',
            borderWidth: 4
          },
          label: { show: false },
          data: [
            { value: 1048, name: 'Search', itemStyle: { color: '#ff9f43' } },
            { value: 735, name: 'Direct', itemStyle: { color: '#2b5de6' } },
            { value: 300, name: 'Email', itemStyle: { color: '#28c76f' } }
          ]
        }
      ]
    })
  }

  // 3. Bar Chart
  if (barChartRef.value) {
    barChart = echarts.init(barChartRef.value)
    barChart.setOption({
      grid: { left: '3%', right: '4%', bottom: '3%', top: '10%', containLabel: true },
      tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
      xAxis: {
        type: 'category',
        data: ['01', '02', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12', '13', '14'],
        axisTick: { show: false },
        axisLine: { lineStyle: { color: '#eee' } },
        axisLabel: { color: '#999' }
      },
      yAxis: { type: 'value', splitLine: { lineStyle: { type: 'dashed', color: '#f5f5f5' } } },
      series: [
        {
          type: 'bar',
          barWidth: '45%',
          itemStyle: {
             color: '#2b5de6',
             borderRadius: [3, 3, 0, 0]
          },
          data: [120, 200, 150, 80, 70, 110, 130, 90, 160, 200, 250, 100, 150, 180]
        }
      ]
    })
  }

  // 4. Gauge Chart
  if (gaugeChartRef.value) {
      gaugeChart = echarts.init(gaugeChartRef.value);
      gaugeChart.setOption({
          series: [
              {
                  type: 'gauge',
                  startAngle: 180,
                  endAngle: 0,
                  min: 0,
                  max: 100,
                  radius: '100%',
                  center: ['50%', '75%'],
                  splitNumber: 2,
                  itemStyle: {
                      color: '#FF9F43',
                      shadowColor: 'rgba(0,138,255,0.45)',
                      shadowBlur: 10,
                      shadowOffsetX: 2,
                      shadowOffsetY: 2
                  },
                  progress: {
                      show: true,
                      roundCap: true,
                      width: 10
                  },
                  pointer: { show: false },
                  axisLine: {
                      roundCap: true,
                      lineStyle: { width: 10, color: [[1, '#E6EBF8']] }
                  },
                  axisTick: { show: false },
                  splitLine: { show: false },
                  axisLabel: { show: false },
                  detail: { show: false },
                  data: [{ value: 58, itemStyle: { color: '#ff9f43' } }]
              }
          ]
      });
  }

  // 5. Mini Charts
  const miniOptions = {
      grid: { left: 0, right: 0, top: 0, bottom: 0 },
      xAxis: { type: 'category', show: false, boundaryGap: false },
      yAxis: { type: 'value', show: false, min: 'dataMin' },
      series: [{
          type: 'line',
          smooth: true,
          showSymbol: false,
          data: [], 
          areaStyle: { opacity: 0.3 },
          lineStyle: { width: 2 }
      }]
  };

  if (miniChart1Ref.value) {
      miniChart1 = echarts.init(miniChart1Ref.value);
      const opt = JSON.parse(JSON.stringify(miniOptions));
      opt.series[0].data = [10, 15, 8, 22, 18, 25, 20, 30];
      opt.series[0].itemStyle = { color: '#5b8ff9' };
      opt.series[0].areaStyle.color = '#5b8ff9';
      miniChart1.setOption(opt);
  }
   if (miniChart2Ref.value) {
      miniChart2 = echarts.init(miniChart2Ref.value);
      const opt = JSON.parse(JSON.stringify(miniOptions));
      opt.series[0].data = [20, 10, 25, 15, 30, 20, 10, 5];
      opt.series[0].itemStyle = { color: '#5ad8a6' };
       opt.series[0].areaStyle.color = '#5ad8a6';
      miniChart2.setOption(opt);
  }
   if (miniChart3Ref.value) {
      miniChart3 = echarts.init(miniChart3Ref.value);
      const opt = JSON.parse(JSON.stringify(miniOptions));
      opt.series[0].data = [15, 20, 15, 25, 20, 30, 25, 35];
      opt.series[0].itemStyle = { color: '#f6bd16' };
       opt.series[0].areaStyle.color = '#f6bd16';
      miniChart3.setOption(opt);
  }
}

const resizeCharts = () => {
  lineChart?.resize()
  pieChart?.resize()
  barChart?.resize()
  gaugeChart?.resize()
  miniChart1?.resize()
  miniChart2?.resize()
  miniChart3?.resize()
}
</script>

<style scoped>
.dashboard-container {
  padding: 20px;
  background-color: #f5f7fa;
  height: 100%;
  overflow-y: constant; /* Fix overflow */
  overflow: auto;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  font-weight: 700;
  color: #333;
  font-size: 16px;
}

/* 顶部统计行 */
.stats-row {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 20px;
  min-height: 120px;
}

.stat-card {
  background: white;
  padding: 20px;
  border-radius: 12px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.04);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  transition: transform 0.2s;
}
.stat-card:hover { transform: translateY(-2px); }

.stat-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 5px;
}

.stat-title {
  font-size: 15px;
  font-weight: 600;
  color: #333;
}

.stat-subtitle {
  font-size: 12px;
  color: #999;
}

.stat-body {
  display: flex;
  align-items: center;
  gap: 15px;
}

.stat-chart {
  position: relative;
  width: 60px;
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.gauge-chart {
    width: 80px;
    height: 80px;
    margin-top: -10px;
}

.circle-text {
    position: absolute;
    font-size: 16px;
    font-weight: 800;
    color: #444;
}

.stat-info { display: flex; flex-direction: column; }

.stat-value {
  font-size: 20px;
  font-weight: 800;
  color: #333;
}

.stat-desc {
    font-size: 12px;
    color: #999;
    margin-top: 2px;
}

/* 中间行 */
.middle-row {
  display: grid;
  grid-template-columns: 2fr 1fr;
  gap: 20px;
}

.main-chart-card, .side-chart-card {
  background: white;
  padding: 24px;
  border-radius: 12px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.04);
  display: flex;
  flex-direction: column;
}

.main-chart-content {
  flex: 1;
  display: flex;
  gap: 20px;
  align-items: stretch;
}

.main-line-chart {
  flex: 2;
  height: 320px;
}

.chart-stats-right {
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: center;
    gap: 30px;
    padding-left: 20px;
}

.total-stat { display: flex; flex-direction: column; }

.total-stat .label {
    font-size: 14px;
    color: #5b8ff9;
    font-weight: 700;
    margin-bottom: 4px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

.total-stat .value {
    font-size: 28px;
    font-weight: 800;
    color: #333;
    margin-bottom: 8px;
    font-family: 'Roboto', sans-serif;
}

.mini-chart {
    height: 45px;
    width: 100%;
}

/* Right Side Donut */
.side-chart-content {
    display: flex;
    flex-direction: column;
    height: 100%;
}

.side-pie-chart {
    height: 220px;
    margin-bottom: 15px;
}

.project-list {
    font-size: 13px;
    color: #555;
    flex: 1;
}

.list-header {
    background: #2b5de6;
    color: white;
    padding: 10px 14px;
    border-radius: 6px;
    margin-bottom: 10px;
    font-weight: 600;
    font-size: 12px;
}

.list-header, .list-item {
    display: grid;
    grid-template-columns: 2fr 1fr 1fr;
    align-items: center;
}

.list-item {
    padding: 12px 14px;
    border-bottom: 1px solid #f0f0f0;
    font-weight: 500;
}
.list-item:last-child { border-bottom: none; }

.item-name { display: flex; align-items: center; gap: 8px; font-weight: 600; color: #333; }
.dot { width: 8px; height: 8px; border-radius: 50%; }

/* 底部行 */
.bottom-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}

.bar-chart-card, .timeline-card {
  background: white;
  padding: 24px;
  border-radius: 12px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.04);
  height: 350px; 
}

.bar-chart { height: 280px; }

/* Timeline Refinements */
.timeline-content {
    padding: 0;
    position: relative;
    height: 280px;
}

.timeline-wrapper {
    position: relative;
    height: 100%;
    margin-top: 0;
}

.timeline-line {
    position: absolute;
    top: 50%;
    left: 2%;
    width: 96%;
    height: 3px;
    background: #e8e8e8;
}

.timeline-point {
    position: absolute;
    top: 50%;
    transform: translate(-50%, -50%);
    display: flex;
    flex-direction: column;
    align-items: center;
    cursor: pointer;
}

.point-dot {
    width: 14px;
    height: 14px;
    background: #fff;
    border-radius: 50%;
    border: 3px solid #ccc;
    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    z-index: 2;
    transition: all 0.3s;
}

.point-dot.active {
    width: 20px;
    height: 20px;
    border-color: #2b5de6;
    background: #2b5de6;
    box-shadow: 0 0 0 4px rgba(43, 93, 230, 0.2);
}

.point-year {
    margin-top: 15px;
    font-weight: 700;
    color: #999;
    font-size: 14px;
    transition: all 0.3s;
}

.point-year.active {
    color: #2b5de6;
    font-size: 20px;
    transform: translateY(-2px);
}

.point-top-text, .point-bottom-text {
    position: absolute;
    display: flex;
    flex-direction: column;
    align-items: center;
    width: 80px;
    text-align: center;
}

.point-top-text { bottom: 35px; }
.point-bottom-text { top: 45px; }

.month { 
    font-size: 22px; 
    font-weight: 800; 
    color: #333; 
    line-height: 1;
}

.sub-text { 
    font-size: 11px; 
    color: #999; 
    text-transform: uppercase; 
    margin-top: 4px; 
    font-weight: 600;
}
</style>