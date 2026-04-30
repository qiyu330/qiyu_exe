
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import MinMaxScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score
import warnings
import geopandas as gpd
import rasterio
from rasterio.transform import from_bounds
from rasterio.plot import show
from rasterio.mask import mask

warnings.filterwarnings('ignore')

# 设置绘图风格
plt.style.use('seaborn-v0_8-whitegrid')
plt.rcParams['font.sans-serif'] = ['SimHei']  # 用来正常显示中文标签
plt.rcParams['axes.unicode_minus'] = False  # 用来正常显示负号


class DebrisFlowRiskAssessmentGrid:
    def __init__(self, grid_size=1000):
        """
        初始化评价系统
        :param grid_size: 模拟区域的网格数量（行数）
        """
        self.grid_size = grid_size
        self.data = None
        self.nsl_train_data = None
        self.nsl_test_data = None
        self.hazard_model = RandomForestClassifier(n_estimators=100, random_state=42)
        self.hazard_result = None
        self.vulnerability_result = None
        self.risk_result = None
        self.sensitivity_results = {}  # 新增：初始化敏感度结果字典

        # 加载研究区域边界
        self.gdf = gpd.read_file('shuibuya.shp')
        self.bounds = self.gdf.total_bounds

        print(">>> 栅格泥石流风险评价系统初始化完成")
        print(
            f">>> 引用文献架构：\n    1. 风险=危险性*易损性 (刘希林, 2000)\n    2. 机器学习评价危险性 (单鹏, 2024)\n    3. 多因子综合指标体系 (张春山, 2006)")
        print(f">>> 研究区域边界 (WGS84): {self.bounds}")

    def generate_mock_data(self):
        """
        模拟生成评价单元数据（替代GIS栅格数据提取过程）
        包含：坡度、降雨、断层距离、岩性（危险性因子）；人口、GDP（易损性因子）
        """
        np.random.seed(42)

        n_points = self.grid_size * self.grid_size

        # --- 危险性因子 (Hazard Factors) ---
        # 坡度 (0-75度)
        slope = np.random.normal(30, 15, n_points)
        slope = np.clip(slope, 0, 75)

        # 年降雨量 (300-1200mm)
        rainfall = np.random.normal(700, 200, n_points)

        # 距断层距离 (米, 归一化模拟)
        fault_dist = np.random.exponential(scale=1000, size=n_points)

        # 岩性硬度 (1-5, 5为最硬)
        lithology = np.random.randint(1, 6, n_points)

        # --- 易损性因子 (Vulnerability Factors) ---
        # 人口密度 (人/平方公里)
        pop_density = np.random.exponential(scale=200, size=n_points)

        # GDP (万元)
        gdp = pop_density * np.random.uniform(0.8, 1.5, n_points) + np.random.normal(0, 10, n_points)

        # --- 标签生成 (Label) ---
        # 模拟真实情况：坡度大、降雨多、岩性软、离断层近的地方更容易发生泥石流
        prob = (slope / 75) * 0.4 + (rainfall / 1200) * 0.3 + (1 / lithology) * 0.2 + (1 / (fault_dist + 1)) * 100 * 0.1
        label = (prob > np.percentile(prob, 85)).astype(int)  # 只有前15%的高概率区设为发生过泥石流(1)

        self.data = pd.DataFrame({
            'Slope': slope,
            'Rainfall': rainfall,
            'Fault_Dist': fault_dist,
            'Lithology': lithology,
            'Pop_Density': pop_density,
            'GDP': gdp,
            'Is_Debris_Flow': label  # 历史灾害点 (1=发生, 0=未发生)
        })

        print(f"\n>>> 步骤1：数据预处理完成。共加载 {n_points} 个评价单元。")
        print(self.data.head())

    def load_nsl_data(self):
        """
        加载 nsl.py 中的数据，用于训练 RF 模型
        正确因子映射：
        - Y: 泥石流分布密度 -> Is_Debris_Flow
        - X1: 岩性 -> Lithology
        - X3: 断裂带密度 -> Fault_Dist (密度高，距离近)
        - X6与X16: 坡度 -> Slope
        - X8: 洪灾发生频率 -> 融入 Lithology
        - X9和X11: 降雨量 -> Rainfall
        - V1: GDP -> GDP
        - V2: 人口指标 -> Pop_Density
        """
        print("\n>>> 加载 nsl.py 数据用于模型训练...")

        # 训练数据 (四川县市)
        train_data = {
            '县市名': ['昭通市', '鲁甸', '巧家', '盐津', '大关', '永善', '绥江', '镇雄',
                        '彝良', '威信', '水富', '西昌市', '木里', '盐源', '德昌', '会理',
                        '会东', '宁南', '普格', '布拖', '金阳', '昭觉', '喜德', '冕宁',
                        '越西', '甘洛', '美姑', '雷波'],
            'Y': [0.71, 0.31, 0.83, 0.20, 0.19, 0.85, 0.37, 0.47,
                  0.24, 0.24, 0.37, 0.65, 0.11, 0.38, 1.00, 0.61,
                  0.71, 1.00, 1.00, 0.57, 0.81, 1.00, 1.00, 0.90,
                  0.83, 1.00, 0.89, 0.81],
            'X1': [0.60, 0.68, 0.70, 0.60, 0.70, 0.67, 0.49, 0.62,
                    0.64, 0.58, 0.49, 0.64, 0.64, 0.49, 0.57, 0.57,
                    0.64, 0.57, 0.57, 0.64, 0.64, 0.57, 0.70, 0.64,
                    0.49, 0.64, 0.57, 0.64],
            'X3': [0.34, 0.52, 0.84, 0.51, 0.60, 0.33, 0.33, 0.42,
                    0.39, 0.61, 0.33, 0.75, 0.63, 0.54, 0.55, 0.73,
                    0.95, 0.81, 0.61, 0.36, 0.56, 0.62, 0.35, 0.69,
                    0.41, 0.78, 0.44, 0.27],
            'X6': [0.22, 0.31, 0.65, 0.60, 0.64, 0.56, 0.46, 0.36,
                    0.40, 0.41, 0.46, 0.84, 0.45, 0.37, 0.90, 0.38,
                    0.45, 0.60, 0.66, 0.46, 0.55, 0.20, 0.71, 0.93,
                    0.37, 0.83, 0.31, 0.50],
            'X8': [0.43, 0.48, 1.00, 0.92, 0.50, 1.00, 0.52, 0.55,
                    0.50, 0.77, 0.52, 1.00, 1.00, 1.00, 1.00, 0.56,
                    0.70, 0.90, 0.74, 1.00, 0.88, 1.00, 1.00, 1.00,
                    1.00, 1.00, 1.00, 1.00],
            'X9': [0.90, 0.75, 0.95, 0.70, 1.00, 0.90, 1.00, 0.48,
                    1.00, 0.41, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00,
                    1.00, 1.00, 0.70, 0.90, 0.90, 0.70, 1.00, 1.00,
                    0.75, 0.55, 0.65, 0.55],
            'X11': [0.63, 1.00, 1.00, 1.00, 1.00, 0.65, 0.98, 0.99,
                     0.93, 1.00, 0.98, 1.00, 0.63, 0.84, 1.00, 1.00,
                     1.00, 1.00, 1.00, 1.00, 0.92, 1.00, 1.00, 1.00,
                     1.00, 0.84, 0.74, 0.88],
            'X16': [0.29, 0.26, 1.00, 0.83, 0.27, 0.50, 0.95, 0.98,
                     0.69, 1.00, 0.95, 0.62, 0.16, 0.42, 0.56, 0.29,
                     0.21, 0.22, 0.16, 0.31, 0.74, 0.16, 0.21, 0.18,
                     0.80, 1.00, 0.50, 1.00],
            'V1区': [0.53, 0.44, 0.52, 0.47, 0.45, 0.50, 0.38, 0.54,
                      0.50, 0.44, 0.34, 0.56, 0.66, 0.62, 0.51, 0.57,
                      0.62, 0.46, 0.45, 0.43, 0.42, 0.48, 0.44, 0.57,
                      0.47, 0.49, 0.56, 0.51],
            'V2区': [0.37, 0.22, 0.17, 0.22, 0.19, 0.18, 0.24, 0.40,
                      0.22, 0.30, 0.24, 0.06, 0.01, 0.05, 0.10, 0.11,
                      0.16, 0.13, 0.10, 0.12, 0.13, 0.11, 0.08, 0.09,
                      0.15, 0.11, 0.10, 0.11],
            '风险度': [0.40, 0.29, 0.51, 0.33, 0.30, 0.45, 0.31, 0.39,
                        0.31, 0.32, 0.30, 0.49, 0.31, 0.37, 0.48, 0.38,
                        0.47, 0.46, 0.40, 0.36, 0.41, 0.44, 0.43, 0.48,
                        0.47, 0.47, 0.43, 0.41]
        }

        # 测试数据 (云南地州市)
        test_data = {
            '地州市名': ['昆明市', '昭通地区', '曲靖市', '楚雄州', '玉溪地区', '红河州',
                          '文山州', '思茅地区', '西双版纳州', '大理州', '保山地区', '德宏州',
                          '丽江地区', '怒江州', '迪庆州', '临沧地区'],
            'Y': [0.47, 0.61, 0.63, 0.43, 0.50, 0.86, 0.29, 0.28,
                  0.19, 0.55, 0.78, 1.00, 0.51, 0.68, 0.72, 0.62],
            'X1': [0.61, 0.63, 0.70, 0.61, 0.60, 0.64, 0.61, 0.49,
                    0.57, 0.56, 0.66, 0.70, 0.59, 0.60, 0.64, 0.65],
            'X3': [1.00, 0.49, 0.50, 0.45, 1.00, 1.00, 0.59, 0.70,
                    0.41, 0.99, 0.84, 0.98, 0.85, 0.16, 0.89, 0.83],
            'X6': [0.22, 0.41, 0.16, 0.35, 0.35, 0.42, 0.43, 0.40,
                    0.35, 0.34, 0.42, 0.24, 0.44, 0.80, 0.65, 0.38],
            'X8': [0.26, 0.64, 0.38, 0.30, 0.35, 0.74, 0.32, 0.56,
                    0.35, 0.62, 0.64, 0.93, 0.34, 1.00, 0.75, 0.35],
            'X9': [1.00, 0.80, 0.75, 1.00, 0.45, 1.00, 0.44, 0.42,
                    0.42, 1.00, 0.80, 1.00, 1.00, 0.32, 0.45, 0.85],
            'X11': [1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00,
                     1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 0.62, 1.00],
            'X16': [0.42, 0.69, 0.63, 0.21, 0.51, 1.00, 0.27, 0.48,
                     1.00, 0.72, 1.00, 1.00, 0.57, 1.00, 1.00, 1.00],
            'V1区': [0.87, 0.75, 0.83, 0.79, 0.80, 0.80, 0.77, 0.82,
                      0.71, 0.78, 0.74, 0.69, 0.75, 0.68, 0.73, 0.74],
            'V2区': [0.22, 0.27, 0.21, 0.10, 0.15, 0.13, 0.12, 0.06,
                      0.06, 0.13, 0.14, 0.11, 0.07, 0.04, 0.02, 0.11],
            '实际风险度': [0.44, 0.47, 0.45, 0.36, 0.39, 0.58, 0.29, 0.32,
                            0.26, 0.47, 0.51, 0.58, 0.40, 0.43, 0.43, 0.44]
        }

        self.nsl_train_data = pd.DataFrame(train_data)
        self.nsl_test_data = pd.DataFrame(test_data)

        # 正确映射因子
        self.nsl_train_data['Slope'] = ((self.nsl_train_data['X6'] + self.nsl_train_data['X16']) / 2) * 75
        self.nsl_train_data['Rainfall'] = ((self.nsl_train_data['X9'] + self.nsl_train_data['X11']) / 2) * 1200
        self.nsl_train_data['Fault_Dist'] = (1 - self.nsl_train_data['X3']) * 1000  # 密度高，距离近
        self.nsl_train_data['Lithology'] = ((self.nsl_train_data['X1'] + self.nsl_train_data['X8']) / 2) * 5  # 融入X8
        self.nsl_train_data['Pop_Density'] = self.nsl_train_data['V2区'] * 2000
        self.nsl_train_data['GDP'] = self.nsl_train_data['V1区'] * 100
        self.nsl_train_data['Is_Debris_Flow'] = (self.nsl_train_data['Y'] > 0.5).astype(int)  # 密度高为灾害

        self.nsl_test_data['Slope'] = ((self.nsl_test_data['X6'] + self.nsl_test_data['X16']) / 2) * 75
        self.nsl_test_data['Rainfall'] = ((self.nsl_test_data['X9'] + self.nsl_test_data['X11']) / 2) * 1200
        self.nsl_test_data['Fault_Dist'] = (1 - self.nsl_test_data['X3']) * 1000
        self.nsl_test_data['Lithology'] = ((self.nsl_test_data['X1'] + self.nsl_test_data['X8']) / 2) * 5
        self.nsl_test_data['Pop_Density'] = self.nsl_test_data['V2区'] * 2000
        self.nsl_test_data['GDP'] = self.nsl_test_data['V1区'] * 100

        print(f"训练数据加载完成：{len(self.nsl_train_data)} 个样本")
        print(f"测试数据加载完成：{len(self.nsl_test_data)} 个样本")
        print(self.nsl_train_data[['Slope', 'Rainfall', 'Fault_Dist', 'Lithology', 'Pop_Density', 'GDP', 'Is_Debris_Flow']].head())

    def assess_hazard_ml(self):
        """
        基于机器学习(随机森林)的危险性评价
        使用 nsl.py 的数据训练模型，然后在网格上预测
        参考文献 [4][5]：使用RF处理非线性关系，并输出概率作为危险性指数
        """
        print("\n>>> 步骤2：开始危险性评价 (Machine Learning - Random Forest)...")

        # 使用 nsl 数据训练模型
        features = ['Slope', 'Rainfall', 'Fault_Dist', 'Lithology']
        X_train = self.nsl_train_data[features]
        y_train = self.nsl_train_data['Is_Debris_Flow']

        # 模型训练
        self.hazard_model.fit(X_train, y_train)

        # 在训练数据上验证
        y_pred_train = self.hazard_model.predict(X_train)
        acc_train = accuracy_score(y_train, y_pred_train)
        print(f"    训练集准确率 (Accuracy): {acc_train:.4f}")

        # 在测试数据上验证
        X_test = self.nsl_test_data[features]
        y_test_actual = (self.nsl_test_data['实际风险度'] > 0.4).astype(int)
        y_pred_test = self.hazard_model.predict(X_test)
        acc_test = accuracy_score(y_test_actual, y_pred_test)
        print(f"    测试集准确率 (Accuracy): {acc_test:.4f}")

        # 预测网格数据的发生概率作为“危险性指数” (0-1)
        X_grid = self.data[features]
        self.hazard_result = self.hazard_model.predict_proba(X_grid)[:, 1]

        # 归一化到 0-1
        scaler = MinMaxScaler()
        self.hazard_result = scaler.fit_transform(self.hazard_result.reshape(-1, 1)).flatten()

        self.data['Hazard_Index'] = self.hazard_result
        print("    危险性指数计算完毕。")

        # 输出特征重要性
        importances = self.hazard_model.feature_importances_
        indices = np.argsort(importances)[::-1]
        print("    [特征重要性排序]：")
        for f in range(X_train.shape[1]):
            print(f"    {f + 1}. {features[indices[f]]}: {importances[indices[f]]:.4f}")

    def assess_vulnerability_weighting(self):
        """
        基于加权法的易损性评价
        参考文献 [1][5]：采用客观赋权（这里简化为变异系数法逻辑模拟）
        """
        print("\n>>> 步骤3：开始易损性评价 (Weighted Overlay)...")

        # 归一化数据
        scaler = MinMaxScaler()
        vul_factors = ['Pop_Density', 'GDP']
        norm_data = scaler.fit_transform(self.data[vul_factors])

        # 设定权重
        weights = np.array([0.6, 0.4])

        # 线性加权求和
        self.vulnerability_result = np.dot(norm_data, weights)
        self.data['Vulnerability_Index'] = self.vulnerability_result
        print("    易损性指数计算完毕。")

    def calculate_risk(self):
        """
        风险计算
        参考文献 [3]：R = H * V
        """
        print("\n>>> 步骤4：计算综合风险指数 (R = H * V)...")

        # 矩阵相乘
        self.risk_result = self.data['Hazard_Index'] * self.data['Vulnerability_Index']

        # 归一化风险指数便于分级
        scaler = MinMaxScaler()
        self.risk_result = scaler.fit_transform(self.risk_result.values.reshape(-1, 1)).flatten()  # 修复：用.values转数组
        self.data['Risk_Index'] = self.risk_result

        # 风险分级 (修改为5级)
        self.data['Risk_Level'] = pd.cut(
            self.data['Risk_Index'],
            bins=[0, 0.022, 0.075, 0.155, 0.306, 0.9],
            labels=['极低风险', '低风险', '中风险', '高风险', '极高风险'],
            include_lowest=True)

        print("    风险计算与分级完成。")
        print(self.data[['Hazard_Index', 'Vulnerability_Index', 'Risk_Index', 'Risk_Level']].head())

    def analyze_rainfall_sensitivity(self, sensitivity_levels=[1.0, 1.3, 1.6]):
        """
        [新增模块] 降雨敏感度分析
        参考文献: Huang Yanting & Guo Yonggang (2023)
        功能: 模拟不同降雨强度情景下的风险变化，预测潜在高危区
        level 1.0: 正常降雨量
        level 1.3: 雨量增加30% (模拟中度极端)
        level 1.6: 雨量增加60% (模拟高度极端)
        """
        print("\n>>> [创新模块] 启动降雨敏感度情景模拟 (Scenario Simulation)...")

        # 提取原始特征用于预测
        base_features = self.data[['Slope', 'Rainfall', 'Fault_Dist', 'Lithology']].copy()

        for level in sensitivity_levels:
            print(f"    正在模拟敏感度等级: {level} (降雨量 x {level})...")

            # 1. 扰动降雨因子
            scenario_features = base_features.copy()
            scenario_features['Rainfall'] = scenario_features['Rainfall'] * level

            # 2. 利用已训练的随机森林模型进行推演
            hazard_prob = self.hazard_model.predict_proba(scenario_features)[:, 1]

            # 归一化
            scaler = MinMaxScaler()
            hazard_index = scaler.fit_transform(hazard_prob.reshape(-1, 1)).flatten()

            # 3. 计算该情景下的综合风险（关键修复：将易损性转为NumPy数组）
            risk_index = hazard_index * self.data['Vulnerability_Index'].values

            # 归一化风险值（修复后可正常调用reshape）
            risk_index = scaler.fit_transform(risk_index.reshape(-1, 1)).flatten()

            self.sensitivity_results[f'Level_{level}'] = risk_index

        print("    敏感度分析完成。")

    def visualize_sensitivity(self):
        """
        [新增可视化] 降雨敏感度对比图
        理想情况：蓝色（1.0）波峰偏左，橙色（1.3）和红色（1.6）波峰偏右，尾部变厚
        """
        print("\n>>> 生成敏感度分析对比图...")
        plt.figure(figsize=(12, 6))

        # 指定颜色：蓝色 for 1.0, 橙色 for 1.3, 红色 for 1.6
        colors = ['blue', 'orange', 'red']
        i = 0
        for label, risk_values in self.sensitivity_results.items():
            sns.kdeplot(risk_values, label=f'敏感度情景 {label}', fill=True, alpha=0.3, color=colors[i], bw_adjust=0.5)
            i += 1

        plt.title(
            '考虑降雨敏感度的泥石流风险概率密度分布演化',
            fontsize=14)
        plt.xlabel('综合风险指数 (Risk Index)')
        plt.ylabel('分布密度 (Density)')
        plt.legend()
        plt.grid(True, linestyle='--', alpha=0.6)
        plt.savefig("泥石流风险概率密度演化.png", dpi=300, bbox_inches='tight')
        plt.show()
        print("    敏感度对比图已生成。")

    def visualize_results(self):
        """
        结果可视化
        """
        print("\n>>> 步骤5：生成可视化图表...")
        plt.figure(figsize=(15, 5))

        # 1. 危险性分布直方图
        plt.subplot(1, 3, 1)
        sns.histplot(self.data['Hazard_Index'], bins=20, kde=True, color='orange')
        plt.title('危险性指数分布 (Hazard)')
        plt.xlabel('指数值')

        # 2. 因子散点图
        plt.subplot(1, 3, 2)
        sns.scatterplot(x='Slope', y='Rainfall', hue='Risk_Level', data=self.data, palette='RdYlGn_r', alpha=0.6)
        plt.title('风险分区散点图 (坡度 vs 降雨)')

        # 3. 风险等级占比
        plt.subplot(1, 3, 3)
        level_counts = self.data['Risk_Level'].value_counts()
        plt.pie(level_counts, labels=level_counts.index, autopct='%1.1f%%', colors=sns.color_palette('RdYlGn_r')[::-1])
        plt.title('区域风险等级占比')

        plt.tight_layout()
        plt.savefig("泥石流风险评价结果图表.png", dpi=300, bbox_inches='tight')  # 移除无效的encoding参数
        plt.show()
        print("    图表已生成。")

    def generate_risk_tif(self):
        """
        生成风险评价 .tif 文件，并裁剪到 shp 区域
        """
        print("\n>>> 生成风险评价 .tif 文件...")
        rows = self.grid_size
        cols = self.grid_size
        transform = from_bounds(self.bounds[0], self.bounds[1], self.bounds[2], self.bounds[3], cols, rows)
        risk_array = self.risk_result.reshape(rows, cols)
        with rasterio.open('debris_flow_risk.tif', 'w', driver='GTiff', height=rows, width=cols, count=1, dtype='float32', crs=self.gdf.crs, transform=transform) as dst:
            dst.write(risk_array, 1)

        # 裁剪到 shp 区域
        with rasterio.open('debris_flow_risk.tif') as src:
            out_image, out_transform = mask(src, self.gdf.geometry, crop=True)
            out_meta = src.meta.copy()
            out_meta.update({"driver": "GTiff",
                              "height": out_image.shape[1],
                              "width": out_image.shape[2],
                              "transform": out_transform,
                              "nodata": -9999})  # 设置 nodata 值

        with rasterio.open('debris_flow_risk_clipped.tif', "w", **out_meta) as dest:
            dest.write(out_image)

        print("    风险评价 .tif 文件已生成：debris_flow_risk_clipped.tif")

    def visualize_map(self):
        """
        可视化风险地图 (只显示 shuibuya.shp 区域内)
        """
        print("\n>>> 生成风险地图可视化...")
        fig, ax = plt.subplots(1, 1, figsize=(10, 10))
        ax.set_facecolor('white')  # 设置背景为白色
        with rasterio.open('debris_flow_risk_clipped.tif') as src:
            # 只显示内部区域，外部 nodata 不显示
            data = src.read(1)
            data = np.ma.masked_where(data == src.nodata, data)  # 掩盖 nodata
            # 分类为5级
            bins = [0, 0.022, 0.075, 0.155, 0.306, 0.9]
            data_class = np.digitize(data, bins) - 1
            data_class = np.ma.masked_where(data.mask, data_class)  # 保持mask
            extent = [src.bounds.left, src.bounds.right, src.bounds.bottom, src.bounds.top]
            from matplotlib.colors import ListedColormap
            colors = ['lightgreen', 'darkgreen', 'gold', 'orangered', 'darkred']
            cmap = ListedColormap(colors)
            im = ax.imshow(data_class, extent=extent, cmap=cmap, alpha=0.8, vmin=0, vmax=4)
        self.gdf.plot(ax=ax, facecolor='none', edgecolor='black', linewidth=2)
        ax.set_title('泥石流风险评价结果 (在 shuibuya.shp 区域内)', fontsize=14, fontweight='bold')
        # 设置轴范围为 shp 边界，隐藏外部区域
        ax.set_xlim(self.gdf.total_bounds[0], self.gdf.total_bounds[2])
        ax.set_ylim(self.gdf.total_bounds[1], self.gdf.total_bounds[3])
        # 添加经纬度网格虚线
        ax.grid(True, which='both', linestyle='--', alpha=0.5)
        ax.set_xlabel('经度 (Longitude)')
        ax.set_ylabel('纬度 (Latitude)')
        # 添加离散图例
        import matplotlib.patches as mpatches
        levels = ['极低风险', '低风险', '中风险', '高风险', '极高风险']
        colors = ['lightgreen', 'darkgreen', 'gold', 'orangered', 'darkred']
        patches = [mpatches.Patch(color=color, label=level) for color, level in zip(colors, levels)]
        ax.legend(handles=patches, loc='lower right', title='风险等级')
        # 移除连续颜色条，改用离散图例
        # cbar = plt.colorbar(im, ax=ax, shrink=0.8)
        # cbar.set_label('风险指数')
        plt.savefig('risk_map.png', dpi=300, bbox_inches='tight')
        plt.show()
        print("    风险地图已生成：risk_map.png")


# --- 主程序执行入口 ---
if __name__ == "__main__":
    print("=" * 60)
    print("整合泥石流风险评价系统")
    print("流程：nsl1.py 模型训练 -> nsl.py 数据验证 -> 生成 tif")
    print("=" * 60)

    # 1. 栅格评价系统初始化
    print("\n[步骤1] 初始化栅格评价系统...")
    grid_system = DebrisFlowRiskAssessmentGrid(grid_size=100)

    # 2. 加载 nsl.py 数据用于训练
    grid_system.load_nsl_data()

    # 3. 生成网格数据
    grid_system.generate_mock_data()

    # 4. 危险性评价 (使用 nsl 数据训练的 RF 模型)
    grid_system.assess_hazard_ml()

    # 5. 易损性评价 (加权模型)
    grid_system.assess_vulnerability_weighting()

    # 6. 综合风险计算
    grid_system.calculate_risk()

    # 7. 情景分析
    grid_system.analyze_rainfall_sensitivity(sensitivity_levels=[1.0, 1.3, 1.6])

    # 8. 敏感度可视化
    grid_system.visualize_sensitivity()

    # 9. 结果展示
    grid_system.visualize_results()

    # 10. 生成 .tif 和地图
    grid_system.generate_risk_tif()
    grid_system.visualize_map()

    print("\n" + "=" * 60)
    print("整合评价完成！")
    print("RF 模型训练 (使用 nsl.py 数据) -> 网格风险评估 -> tif 输出")
    print("栅格评价结果: debris_flow_risk_clipped.tif, risk_map.png")
    print("=" * 60)