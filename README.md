# 地质灾害评价系统

基于 Vue3 + Cesium + Flask 的地质灾害综合评价系统，集成滑坡易发性评价和泥石流风险评价功能，支持从PostgreSQL/PostGIS数据库加载数据，并提供丰富的统计图表展示和3D可视化功能。

## 功能特点

### 用户登录认证
- 🔐 用户登录：访问平台需要先进行身份验证
- 👤 账号验证：支持用户名密码登录（默认账号：adminqyy/123456）
- 🔒 会话管理：登录后保持会话状态，支持退出登录
- 🚫 访问控制：未登录用户自动重定向到登录页面

### 地图功能
- 🗺️ 3D地图展示：基于Cesium的交互式3D地图，支持缩放、拖拽和视角切换
- 🌍 支持多种地图源：OpenStreetMap、CartoDB、高德地图
- 🎨 根据易发性等级自动着色（极高风险/高风险/中风险/低风险/极低风险）
- 📍 数据点列表，点击可定位到地图位置
- 🔄 支持数据刷新和图层管理
- ✨ 玻璃质感UI：透明浅蓝色玻璃质感效果，现代美观的界面设计

### 数据管理集成
- 📊 数据库连接：支持PostgreSQL/PostGIS数据库连接和查询
- 📥 统一数据加载：合并矢量数据、栅格数据、易发性评价数据加载功能
- 📋 紧凑型数据管理面板：在地图页面直接管理数据加载，不遮挡主要视图
- 🎯 图层点击缩放：点击已加载图层自动缩放到数据范围
- ⬆️ GeoJSON数据导入：支持上传GeoJSON文件到系统
- 🔍 研究区范围显示：快速定位和显示研究区范围

### 地图绘制工具
- ✏️ 多边形绘制：在地图上绘制自定义区域
- 📐 面积计算：自动计算绘制区域的面积（平方米/平方公里）
- 🔄 绘制管理：支持清除绘制和重新绘制
- 📍 实时轮廓：绘制过程中实时显示多边形轮廓

### 属性表查询与管理
- 📋 属性表对话框：以表格形式展示图层要素的属性数据
- 🔍 搜索过滤：根据关键词快速过滤匹配的记录
- ➕ 添加记录：支持新增属性记录
- ✏️ 编辑属性：双击单元格即可编辑属性值
- 🗑️ 删除记录：选择记录后确认删除
- 💾 数据同步：修改自动同步到后端存储

### 灾害影响范围建模
- 🏔️ 3D影响范围：可视化灾害影响区域的三维建模效果
- 🌲 要素渲染：渲染受影响的树木、房屋、泥土、斜坡等要素模型
- 🌧️ 降雨效果：基于Cesium粒子系统的降雨动画效果
- 📊 强度控制：根据降雨强度数据调整粒子密度和速度
- ⚡ 实时更新：调整参数后实时更新效果显示

### 工作报告管理系统
- 📝 报告列表：显示序号、发布时间、结束时间、类别、预警级别、影响范围、发布作者、持续时间
- 👁️ 查看报告：跳转到报告详情页面，显示关联的地图界面
- ✏️ 编辑报告：打开编辑表单修改报告内容
- 🔍 筛选功能：支持按时间范围、类别、预警级别等条件筛选
- 💾 数据持久化：报告修改自动保存并更新列表

### 统计分析
- 📈 实时统计信息：显示总数据点、各风险等级数量、平均易发性
- 📊 高级图表：使用ECharts提供多种动态图表
  - 饼图：风险等级分布
  - 柱状图：各风险等级数据点数量
  - 雷达图：风险评估
- 🎯 动态图表效果：支持动画、缩放和响应式设计
- 🔄 图表显示控制：可切换显示/隐藏统计图表

### 滑坡易发性评价
- 📤 多因子数据上传：支持高程、坡度、坡向、曲率、TWI、NDVI、岩性、土地利用等因子
- 🔬 FR-机器学习耦合模型：集成频率比(FR)和支持向量机(SVM)
- 📊 特征筛选：基于PCC和IGR的智能因子筛选
- 🎯 模型评估：ROC曲线、AUC值、准确率等指标
- 🗺️ 结果可视化：易发性分级图自动叠加到地图
- 📈 进度跟踪：实时显示评价进度

### 泥石流风险评价
- 🌊 综合风险评价：危险性 × 易损性
- 🤖 随机森林模型：基于机器学习的危险性评价
- 🌧️ 降雨敏感度分析：模拟不同降雨强度情景
- 📊 风险分级：5级风险分类（极低/低/中/高/极高）
- 📈 可视化结果：风险地图、敏感度分析图
- 🎯 准确率评估：训练集和测试集准确率

## 技术栈

### 前端
- **框架**: Vue 3 (Composition API)
- **构建工具**: Vite
- **状态管理**: Pinia
- **UI组件**: Element Plus
- **3D地图框架**: Cesium
- **图表库**: ECharts
- **HTTP客户端**: Axios

### 后端
- **Web框架**: Flask
- **数据库**: PostgreSQL/PostGIS
- **任务管理**: ThreadPoolExecutor
- **科学计算**: NumPy, Pandas, Scikit-learn
- **地理数据**: Rasterio, GeoPandas, Shapely
- **可视化**: Matplotlib, Seaborn

### 数据格式
- **坐标系统**: WGS84/EPSG:4326
- **栅格格式**: GeoTIFF
- **矢量格式**: GeoJSON, Shapefile

## 安装和运行

### 1. 克隆项目

```bash
git clone <repository-url>
cd softyf
```

### 2. 后端安装

```bash
# 创建虚拟环境（推荐）
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/Mac

# 安装依赖
pip install -r requirements.txt
```

### 3. 前端安装

```bash
cd frontend
npm install
```

### 4. 配置环境变量

创建 `.env` 文件，配置数据库连接信息：

```env
# 数据库连接配置
DB_HOST=your_host
DB_PORT=5432
DB_NAME=your_database
DB_USER=your_username
DB_PASSWORD=your_password

# 应用配置
FLASK_DEBUG=True
```

### 5. 运行开发服务器

**后端服务**（终端1）：
```bash
python app.py
```
服务将在 `http://localhost:5000` 启动

**前端服务**（终端2）：
```bash
cd frontend
npm run dev
```
服务将在 `http://localhost:3000` 启动

### 6. 生产部署

**构建前端**：
```bash
cd frontend
npm run build
```

构建产物将输出到 `frontend/dist`，可由Flask静态文件服务提供。

修改 `app.py` 配置静态文件路径：
```python
app = Flask(__name__, static_folder='frontend/dist', static_url_path='')

@app.route('/')
def index():
    return send_from_directory('frontend/dist', 'index.html')
```

## API 接口

### 数据管理API

#### 获取易发性评价数据
```
GET /api/db/susceptibility
```

#### 加载PostGIS矢量数据
```
GET /api/postgis/vector?schema=public&table=your_table&geom_column=geom
```

#### 上传GeoJSON文件
```
POST /api/geojson/upload
Content-Type: multipart/form-data
```

#### 获取统计数据
```
GET /api/statistics
```

### 评价系统API

#### 提交滑坡易发性评价任务
```
POST /api/landslide/evaluate
Content-Type: multipart/form-data

参数:
- landslide_file: 滑坡点栅格文件
- factor_*: 各影响因子栅格文件
- buffer_distance: 缓冲区距离（米）
- num_classes: 分级数量
- model_type: 模型类型（FR-SVM/FR-RF/SVM/RF）
```

#### 提交泥石流风险评价任务
```
POST /api/debris-flow/evaluate
Content-Type: multipart/form-data

参数:
- boundary_file: 研究区边界文件（可选）
- grid_size: 网格大小
- sensitivity_levels: 降雨敏感度等级（JSON数组）
- thresholds: 风险分级阈值（JSON数组）
```

#### 查询任务状态
```
GET /api/task/status/:task_id
```

#### 获取任务结果
```
GET /api/task/result/:task_id
```

### 认证API

#### 用户登录
```
POST /api/auth/login
Content-Type: application/json

参数:
- username: 用户名
- password: 密码

返回:
- success: 是否成功
- user: 用户信息（成功时）
- message: 错误信息（失败时）
```

#### 用户登出
```
POST /api/auth/logout
```

#### 检查认证状态
```
GET /api/auth/check
```

### 报告管理API

#### 获取报告列表
```
GET /api/reports
Query参数:
- category: 类别筛选（可选）
- level: 预警级别筛选（可选）
- start_time: 开始时间（可选）
- end_time: 结束时间（可选）
```

#### 获取单个报告
```
GET /api/reports/:id
```

#### 创建报告
```
POST /api/reports
Content-Type: application/json

参数:
- 发布时间: ISO datetime
- 结束时间: ISO datetime
- 类别: 滑坡/泥石流/崩塌/地面塌陷
- 预警级别: 红色/橙色/黄色/蓝色
- 影响范围: 描述文本
- 发布作者: 作者名称
```

#### 更新报告
```
PUT /api/reports/:id
Content-Type: application/json
```

#### 删除报告
```
DELETE /api/reports/:id
```

### 属性数据API

#### 获取图层属性
```
GET /api/layer/:layerId/attributes
```

#### 更新要素属性
```
PUT /api/layer/:layerId/feature/:featureId
Content-Type: application/json
```

#### 添加要素
```
POST /api/layer/:layerId/feature
Content-Type: application/json
```

#### 删除要素
```
DELETE /api/layer/:layerId/feature/:featureId
```

## 数据格式说明

### 易发性评价数据

易发性评价数据应包含以下字段：

- `geometry`: GeoJSON几何对象（Point/Polygon/LineString等）
- `properties.level`: 易发性等级，可选值：
  - `very_high`（极高风险）
  - `high`（高风险）
  - `medium`（中风险）
  - `low`（低风险）
  - `very_low`（极低风险）
- `properties.value`: 易发性数值，范围 0-4
- `properties.name`: 区域名称（可选）

### 滑坡评价因子数据

支持的影响因子（GeoTIFF格式）：
- 高程（elevation）
- 坡度（slope）
- 坡向（aspect）
- 曲率（curvature）
- 地形湿度指数（twi）
- NDVI（ndvi）
- 岩性（lithology）
- 土地利用（land_use）
- 距断层距离（dist_to_fault）
- 距水系距离（dist_to_river）
- 降雨量（rainfall）

## 颜色方案

| 风险等级 | 英文标识 | 颜色代码 |
|---------|---------|---------|
| 极高风险 | very_high | #d63031 |
| 高风险 | high | #ff4757 |
| 中风险 | medium | #ffa502 |
| 低风险 | low | #2ed573 |
| 极低风险 | very_low | #1f8873f7 |

## 项目结构

```
softyf/
├── frontend/                 # Vue3前端
│   ├── src/
│   │   ├── components/      # Vue组件
│   │   │   ├── LoginView.vue        # 用户登录页面
│   │   │   ├── MapView.vue          # 3D地图主视图
│   │   │   ├── Sidebar.vue          # 侧边栏导航
│   │   │   ├── Dashboard.vue        # 仪表盘
│   │   │   ├── DataManager.vue      # 数据管理器
│   │   │   ├── MiniDataManager.vue  # 紧凑型数据管理面板
│   │   │   ├── DrawingTools.vue     # 地图绘制工具
│   │   │   ├── AttributeTable.vue   # 属性表管理
│   │   │   ├── ImpactZone.vue       # 灾害影响范围建模
│   │   │   ├── RainfallEffect.vue   # 降雨效果组件
│   │   │   ├── ReportManager.vue    # 工作报告管理
│   │   │   ├── Statistics.vue       # 统计图表
│   │   │   ├── LandslideEvaluation.vue   # 滑坡评价
│   │   │   └── DebrisFlowEvaluation.vue  # 泥石流评价
│   │   ├── stores/          # Pinia状态管理
│   │   │   ├── auth.js      # 认证状态管理
│   │   │   ├── data.js      # 数据状态管理
│   │   │   ├── map.js       # 地图状态管理
│   │   │   ├── evaluation.js # 评价状态管理
│   │   │   └── report.js    # 报告状态管理
│   │   ├── api/             # API接口
│   │   │   ├── data.js      # 数据API
│   │   │   └── evaluation.js # 评价API
│   │   ├── utils/           # 工具函数
│   │   │   └── performance.js # 性能优化工具
│   │   ├── App.vue          # 根组件
│   │   ├── main.js          # 入口文件
│   │   └── style.css        # 全局样式（含玻璃质感效果）
│   ├── index.html
│   ├── vite.config.js
│   └── package.json
├── app.py                    # Flask主应用（含报告API）
├── task_manager.py           # 任务管理器
├── landslide_module.py       # 滑坡评价模块
├── debris_flow_module.py     # 泥石流评价模块
├── susceptibility_evaluation.py  # 原始滑坡评价脚本
├── nsl.py                    # 原始泥石流评价脚本
├── config.py                 # 配置文件
├── requirements.txt          # Python依赖
└── README.md                 # 项目文档
```

## 浏览器兼容性

- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+

## 开发说明

### 添加新的评价因子

1. 在 `LandslideEvaluation.vue` 的 `factorList` 中添加因子定义
2. 在 `landslide_module.py` 中更新因子处理逻辑
3. 确保因子数据格式为GeoTIFF

### 自定义风险分级阈值

在 `DebrisFlowEvaluation.vue` 中修改 `configForm.thresholds` 默认值

### 扩展评价模型

在 `landslide_module.py` 或 `debris_flow_module.py` 中添加新的模型实现

## 许可证

MIT License

## 贡献

欢迎提交Issue和Pull Request！

## 联系方式

如有问题，请联系项目维护者。