import os
import numpy as np
import rasterio
from rasterio.warp import reproject, Resampling
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.svm import SVC
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_curve, roc_auc_score, accuracy_score
import matplotlib.pyplot as plt
from tqdm import tqdm
import warnings
from scipy.stats import pearsonr
from sklearn.feature_selection import mutual_info_classif
import pandas as pd
import traceback

# 配置中文显示
plt.rcParams["font.family"] = ["SimHei", "Arial Unicode MS"]
plt.rcParams["axes.unicode_minus"] = False
# 忽略numpy运行时警告
warnings.filterwarnings('ignore', category=RuntimeWarning)


class LandslideSusceptibilityApp:
    """
    基于论文改进的滑坡易发性评价应用：集成FR-机器学习耦合模型、特征筛选、精细参数调优
    """

    def _check_data_validity(self, data, data_name):
        """检查数据有效性（打印统计信息）"""
        valid_mask = data != self.nodata_value
        valid_count = np.sum(valid_mask)
        total_count = data.size
        valid_ratio = (valid_count / total_count) * 100 if total_count > 0 else 0

        print(f"\n【{data_name} 数据统计】")
        print(f"  总像素数: {total_count}")
        print(f"  有效像素数（非NoData）: {valid_count}")
        print(f"  有效像素占比: {valid_ratio:.2f}%")
        if valid_count > 0:
            print(f"  有效数据范围: {data[valid_mask].min():.4f} ~ {data[valid_mask].max():.4f}")
        else:
            print(f"  警告：无有效数据（全为NoData）！")
        return valid_count > 0

    def __init__(self, raw_factor_paths, landslide_paths, output_dir='output', standardized_dir='standardized_data',
                 buffer_distance=1000):  # 1km缓冲区（论文4.1节）
        self.raw_factor_paths = raw_factor_paths
        self.landslide_paths = landslide_paths
        self.output_dir = output_dir
        self.standardized_dir = standardized_dir
        self.buffer_distance = buffer_distance  # 滑坡点缓冲区（避免非滑坡点过近）

        # 因子类型定义（与论文16个因子匹配，补充论文中的因子）
        self.continuous_factors = [
            'elevation', 'slope', 'aspect', 'curvature', 'plan_curvature',
            'profile_curvature', 'twi', 'topographic_relief', 'surface_roughness',
            'dist_to_fault', 'ndvi', 'dist_to_river', 'rainfall', 'dist_to_road'
        ]
        self.categorical_factors = ['lithology', 'land_use']

        # 创建输出目录（新增模型对比表格目录）
        os.makedirs(self.standardized_dir, exist_ok=True)
        os.makedirs(os.path.join(output_dir, 'fr_rasters'), exist_ok=True)
        os.makedirs(os.path.join(output_dir, 'susceptibility_maps'), exist_ok=True)
        os.makedirs(os.path.join(output_dir, 'model_stats'), exist_ok=True)

        # 初始化参数
        self.factor_paths = None  # 标准化后因子路径（筛选后）
        self.selected_factors = None  # 特征筛选后保留的因子名
        self.profile = None
        self.landslide_mask = None
        self.nodata_value = -9999
        self.analysis_mask = None
        self.fr_rasters = {}  # FR值栅格
        self.fr_tables = {}   # FR值表格
        self.models = {}      # 存储所有模型（FR-SVM、FR-RF、SVM、RF，论文4模型）
        self.roc_data = {}    # ROC数据（AUC、FPR、TPR）
        self.model_stats = {} # 模型统计（各等级滑坡占比、面积占比）

    def _standardize_rasters(self):
        """标准化栅格（与论文一致：统一CRS、分辨率、范围，论文3.1节）"""
        print("===== 开始栅格标准化 =====")
        with rasterio.open(self.landslide_paths) as ref_src:
            self.ref_crs = ref_src.crs
            self.ref_transform = ref_src.transform
            self.ref_width = ref_src.width
            self.ref_height = ref_src.height
            self.ref_bounds = ref_src.bounds
            self.nodata_value = ref_src.nodata if ref_src.nodata is not None else -9999
            print(f"基准滑坡栅格信息：")
            print(f"  CRS: {self.ref_crs} | 尺寸: {self.ref_height}x{self.ref_width} | 分辨率: {self.ref_transform.a:.2f}m")

        # 标准化所有因子
        standardized_paths = {}
        for factor_name, raw_path in tqdm(self.raw_factor_paths.items(), desc="标准化因子"):
            if not os.path.exists(raw_path):
                print(f"警告：因子 {factor_name} 路径不存在，跳过 → {raw_path}")
                continue
            try:
                with rasterio.open(raw_path) as src:
                    # 重采样方法（论文3.1节：连续型双线性，分类型最近邻）
                    resampling = Resampling.bilinear if factor_name in self.continuous_factors else Resampling.nearest
                    if factor_name not in self.continuous_factors + self.categorical_factors:
                        resampling = Resampling.bilinear
                        print(f"警告：因子 {factor_name} 未归类，默认双线性插值")

                    # 重投影+重采样
                    out_array = np.full((self.ref_height, self.ref_width), self.nodata_value, dtype=np.float32)
                    reproject(
                        source=rasterio.band(src, 1),
                        destination=out_array,
                        src_transform=src.transform,
                        src_crs=src.crs,
                        dst_transform=self.ref_transform,
                        dst_crs=self.ref_crs,
                        resampling=resampling,
                        nodata=self.nodata_value
                    )
                    out_array = self._clean_invalid_values(out_array)
                    inf_count = np.sum(np.isinf(out_array))
                    nan_count = np.sum(np.isnan(out_array))
                    if inf_count > 0 or nan_count > 0:
                        print(f"  警告：{factor_name} 重投影后仍有 {inf_count}个inf/{nan_count}个NaN，已强制替换")

                    # 保存标准化栅格
                    output_path = os.path.join(self.standardized_dir, f"1_{factor_name}.tif")
                    out_meta = src.meta.copy()
                    out_meta.update({
                        "driver": "GTiff", "height": self.ref_height, "width": self.ref_width,
                        "transform": self.ref_transform, "crs": self.ref_crs,
                        "nodata": self.nodata_value, "dtype": np.float32
                    })
                    with rasterio.open(output_path, 'w', **out_meta) as dst:
                        dst.write(out_array, 1)
                    standardized_paths[factor_name] = output_path
                    print(f"  完成：{factor_name} → {os.path.basename(output_path)}")
            except Exception as e:
                raise RuntimeError(f"因子 {factor_name} 标准化失败：{str(e)}")

        self.factor_paths = standardized_paths
        print(f"===== 栅格标准化完成，共处理 {len(self.factor_paths)} 个因子 =====")

    def _clean_invalid_values(self, data):
        """
        清洗数据中的inf和NaN（论文3.1节：统一无效值为NoData）
        :param data: 因子栅格数据（np.array）
        :return: 清洗后的数据（inf/NaN→NoData）
        """
        # 1. 将inf和NaN替换为NoData
        data = np.where(np.isinf(data)|np.isnan(data), self.nodata_value, data)
        # 2. 处理极端值
        valid_min = -1e8  # 最小合理值（如距离因子不会小于0）
        valid_max = 1e8  # 最大合理值（如高程不会超过8000米）
        data = np.where((data < valid_min) | (data > valid_max), self.nodata_value, data)
        # 3. 确保数据类型统一（避免类型混淆）
        data = data.astype(np.float32)
        return data

    def _calculate_pcc(self, factor_data_dict):
        """计算因子间皮尔逊相关系数（论文3.2节，|PCC|>0.5视为高相关）"""
        factor_names = list(factor_data_dict.keys())
        pcc_matrix = np.zeros((len(factor_names), len(factor_names)))
        pcc_results = {}

        # 计算PCC矩阵
        for i, f1 in enumerate(factor_names):
            for j, f2 in enumerate(factor_names):
                if i >= j:
                    if i == j:
                        pcc_matrix[i, j] = 1.0
                    continue
                # 提取有效数据（排除NoData）
                # 步骤1：基础有效掩码（排除NoData和分析区域外）
                base_mask = (factor_data_dict[f1] != self.nodata_value) & (factor_data_dict[f2] != self.nodata_value) & self.analysis_mask
                # 步骤2：新增！二次排除inf/NaN（防止清洗不彻底）
                f1_valid = ~(np.isinf(factor_data_dict[f1]) | np.isnan(factor_data_dict[f1]))
                f2_valid = ~(np.isinf(factor_data_dict[f2]) | np.isnan(factor_data_dict[f2]))
                valid_mask = base_mask & f1_valid & f2_valid

                # 步骤3：验证有效样本数量（至少2个样本才计算PCC）
                if np.sum(valid_mask) < 2:
                    pcc = 0.0
                    print(f"  警告：{f1}与{f2}有效样本不足（{np.sum(valid_mask)}个）→ PCC设为0.0")
                else:
                    # 提取纯有效样本计算PCC
                    f1_data = factor_data_dict[f1][valid_mask]
                    f2_data = factor_data_dict[f2][valid_mask]
                    pcc, _ = pearsonr(f1_data, f2_data)
                    pcc = 0.0 if np.isnan(pcc) else pcc  # 最后防护：避免PCC计算结果为NaN

                pcc_matrix[i, j] = pcc
                pcc_matrix[j, i] = pcc
                pcc_results[(f1, f2)] = abs(pcc)

        # 输出PCC结果
        print("\n【皮尔逊相关系数（|PCC|>0.5 高相关）】")
        high_corr_pairs = [(f1, f2, pcc) for (f1, f2), pcc in pcc_results.items() if pcc > 0.5]
        for f1, f2, pcc in sorted(high_corr_pairs, key=lambda x: x[2], reverse=True):
            print(f"  {f1} ↔ {f2}: {pcc:.4f}")
        return pcc_matrix, factor_names, high_corr_pairs

    def _calculate_igr(self, factor_data_dict, labels):
        """计算信息增益比（IGR，论文3.2节，衡量因子重要性）"""
        factor_names = list(factor_data_dict.keys())
        igr_results = {}

        # 提取所有因子的有效样本
        valid_samples = []
        valid_labels = []
        for idx in tqdm(range(len(labels)), desc="计算IGR：提取样本"):
            row, col = self.all_sample_indices[idx]
            if not self.analysis_mask[row, col]:
                continue
            # 检查该样本所有因子是否为有效值
            sample = []
            valid = True
            for f in factor_names:
                val = factor_data_dict[f][row, col]
                if val == self.nodata_value:
                    valid = False
                    break
                sample.append(val)
            if valid:
                valid_samples.append(sample)
                valid_labels.append(labels[idx])

        if len(valid_samples) < 10:
            raise ValueError("计算IGR的有效样本不足，无法筛选特征")
        valid_samples = np.array(valid_samples)
        valid_labels = np.array(valid_labels)

        # 计算信息增益（互信息）
        mutual_info = mutual_info_classif(valid_samples, valid_labels, random_state=42)
        # 计算信息增益比（简化：IGR = 互信息 / 特征熵，此处用归一化互信息代替）
        for i, f in enumerate(factor_names):
            igr = mutual_info[i] / np.max(mutual_info) if np.max(mutual_info) > 0 else 0.0
            igr_results[f] = igr

        # 输出IGR结果（降序）
        print("\n【信息增益比（IGR，降序）】")
        for f, igr in sorted(igr_results.items(), key=lambda x: x[1], reverse=True):
            print(f"  {f}: {igr:.4f}")
        return igr_results

    def _feature_selection(self):
        """特征筛选（论文3.2节：PCC+IGR，剔除高相关低IGR因子）"""
        print("\n===== 开始特征筛选（PCC+IGR） =====")
        # 1. 读取所有标准化因子的栅格数据
        factor_data_dict = {}
        print("\n【因子数据质量报告（清洗后）】")
        print(f"{'因子名':<20} {'有效像素数':<12} {'剩余inf数':<10} {'剩余NaN数':<10}")
        print("-" * 60)
        for f_name, f_path in self.factor_paths.items():
            with rasterio.open(f_path) as src:
                raw_data = src.read(1)
                # 关键：清洗inf/NaN（符合论文3.1节数据预处理）
                cleaned_data = self._clean_invalid_values(raw_data)
                factor_data_dict[f_name] = cleaned_data
                # 打印清洗日志（便于定位问题因子）
                inf_count = np.sum(np.isinf(raw_data))
                nan_count = np.sum(np.isnan(raw_data))
                if inf_count > 0 or nan_count > 0:
                    print(f"  清洗因子 {f_name}：{inf_count}个inf，{nan_count}个NaN → 已替换为NoData")

        # 2. 计算PCC（高相关因子对）
        pcc_matrix, factor_names, high_corr_pairs = self._calculate_pcc(factor_data_dict)

        # 3. 生成样本集（用于计算IGR）
        landslide_indices = np.argwhere((self.landslide_mask == 1) & self.analysis_mask)
        non_landslide_indices = np.argwhere((self.landslide_mask == 0) & self.analysis_mask)
        self.all_sample_indices = np.vstack((landslide_indices, non_landslide_indices[:len(landslide_indices)]))
        all_labels = np.array([1]*len(landslide_indices) + [0]*len(landslide_indices))

        # 4. 计算IGR（因子重要性）
        igr_results = self._calculate_igr(factor_data_dict, all_labels)

        # 5. 筛选逻辑：剔除高相关对中IGR较低的因子
        selected = set(factor_names)
        for f1, f2, pcc in high_corr_pairs:
            if f1 not in selected or f2 not in selected:
                continue
            # 剔除IGR较低的因子
            if igr_results[f1] < igr_results[f2]:
                selected.remove(f1)
                print(f"  剔除因子 {f1}（与 {f2} 高相关，IGR更低）")
            else:
                selected.remove(f2)
                print(f"  剔除因子 {f2}（与 {f1} 高相关，IGR更低）")

        # 最终保留的因子
        self.selected_factors = sorted(list(selected))
        print(f"\n===== 特征筛选完成，保留 {len(self.selected_factors)} 个因子 =====")
        print(f"  保留因子：{', '.join(self.selected_factors)}")

        # 更新因子路径（仅保留筛选后的因子）
        self.factor_paths = {f: self.factor_paths[f] for f in self.selected_factors}

    def calculate_frequency_ratio(self):
        """计算频率比（论文1.1节，FR = (N_ij/N)/(S_ij/S)）"""
        print("\n===== 开始计算频率比（FR） =====")
        with rasterio.open(self.landslide_paths) as src:
            self.landslide_mask = src.read(1)
            self.profile = src.profile.copy()
            self.profile.update(nodata=self.nodata_value)

        # 有效分析区域（排除NoData）
        self.analysis_mask = self.landslide_mask != self.nodata_value
        self.landslide_mask[~self.analysis_mask] = self.nodata_value

        # 滑坡总像元数（N）和研究区总像元数（S）
        landslide_pixels = (self.landslide_mask == 1) & self.analysis_mask
        N = np.sum(landslide_pixels)
        S = np.sum(self.analysis_mask)
        if N == 0:
            raise ValueError("滑坡栅格中无有效滑坡像元（值为1）")
        print(f"  滑坡总像元数（N）: {N} | 研究区总像元数（S）: {S}")

        # 计算每个筛选后因子的FR值
        for factor_name, factor_path in tqdm(self.factor_paths.items(), desc="计算FR值"):
            with rasterio.open(factor_path) as src:
                factor_data = src.read(1)
            factor_data[~self.analysis_mask] = self.nodata_value

            # 因子分级（连续型重分类，分类型用原始类别，论文1.1节）
            if factor_name in self.continuous_factors:
                # 连续型因子：等间隔6级（论文表1默认分级）
                classified_data = self._reclassify_continuous(factor_data, num_classes=6)
            else:
                # 分类型因子：用原始类别
                classified_data = factor_data

            # 计算每个类别的FR值
            unique_classes = np.unique(classified_data[classified_data != self.nodata_value])
            fr_table = {}
            fr_raster = np.full(self.landslide_mask.shape, self.nodata_value, dtype=np.float32)

            for cls in unique_classes:
                class_mask = (classified_data == cls) & self.analysis_mask
                S_ij = np.sum(class_mask)  # 类别总像元数
                if S_ij == 0:
                    fr = 0.0
                else:
                    N_ij = np.sum(landslide_pixels & class_mask)  # 类别内滑坡像元数
                    fr = (N_ij / N) / (S_ij / S) if (N > 0 and S > 0) else 0.0
                fr_table[cls] = fr
                fr_raster[class_mask] = fr

            # 保存FR结果
            self.fr_tables[factor_name] = fr_table
            self.fr_rasters[factor_name] = fr_raster
            fr_path = os.path.join(self.output_dir, 'fr_rasters', f'fr_{factor_name}.tif')
            with rasterio.open(fr_path, 'w', **self.profile) as dst:
                dst.write(fr_raster.astype(np.float32), 1)
            print(f"  {factor_name} FR值范围：{min(fr_table.values()):.4f} ~ {max(fr_table.values()):.4f}")

        # 特征筛选（必须在FR计算后，用FR前的因子数据筛选）
        self._feature_selection()
        print("===== 频率比计算及特征筛选完成 =====")

    def _reclassify_continuous(self, data, num_classes=6):
        """连续因子重分类（等间隔，论文表1默认6级）"""
        reclassified_data = np.full(data.shape, self.nodata_value, dtype=np.float32)
        valid_mask = (data != self.nodata_value) & self.analysis_mask
        if not np.any(valid_mask):
            return reclassified_data

        min_val = data[valid_mask].min()
        max_val = data[valid_mask].max()
        if max_val - min_val < 1e-6:
            reclassified_data[valid_mask] = 1
            return reclassified_data

        # 等间隔分级
        interval = (max_val - min_val) / num_classes
        for i in range(num_classes):
            lower = min_val + i * interval
            upper = min_val + (i + 1) * interval if i < num_classes - 1 else max_val + 1e-6
            reclassified_data[(data >= lower) & (data < upper) & valid_mask] = i + 1
        return reclassified_data

    def prepare_training_data(self):
        """准备训练数据（论文4.1节：滑坡点1km外采非滑坡点，平衡采样）"""
        print("\n===== 准备训练数据 =====")
        # 1. 提取滑坡点坐标及缓冲区
        landslide_indices = np.argwhere((self.landslide_mask == 1) & self.analysis_mask)
        if len(landslide_indices) == 0:
            raise ValueError("无有效滑坡点，无法准备训练数据")

        # 2. 计算滑坡点缓冲区（避免非滑坡点过近，论文4.1节1km缓冲区）
        from rasterio.features import geometry_mask
        from shapely.geometry import Point, MultiPoint
        from shapely.ops import unary_union

        # 转换像素坐标为地理坐标
        geo_landslides = []
        for row, col in landslide_indices:
            x = self.ref_transform[0] + col * self.ref_transform[1] + row * self.ref_transform[2]
            y = self.ref_transform[3] + col * self.ref_transform[4] + row * self.ref_transform[5]
            geo_landslides.append(Point(x, y))
        # 创建缓冲区（单位：米，与CRS匹配）
        buffer_geoms = [p.buffer(self.buffer_distance) for p in geo_landslides]
        buffer_union = unary_union(buffer_geoms)

        # 3. 提取非滑坡点（缓冲区外+有效区域）
        non_landslide_candidates = np.argwhere((self.landslide_mask == 0) & self.analysis_mask)
        # 过滤缓冲区外的非滑坡点
        valid_non_landslide = []
        for row, col in tqdm(non_landslide_candidates, desc="筛选非滑坡点（缓冲区外）"):
            x = self.ref_transform[0] + col * self.ref_transform[1] + row * self.ref_transform[2]
            y = self.ref_transform[3] + col * self.ref_transform[4] + row * self.ref_transform[5]
            if not buffer_union.contains(Point(x, y)):
                valid_non_landslide.append((row, col))
        valid_non_landslide = np.array(valid_non_landslide)

        # 4. 平衡采样（非滑坡点数量=滑坡点数量）
        sample_size = len(landslide_indices)
        if len(valid_non_landslide) < sample_size:
            sample_size = len(valid_non_landslide)
            print(f"  警告：非滑坡点不足，使用全部 {sample_size} 个")
        np.random.shuffle(valid_non_landslide)
        non_landslide_sample = valid_non_landslide[:sample_size]

        # 5. 提取FR特征（耦合模型输入，论文1.4节）
        all_indices = np.vstack((landslide_indices, non_landslide_sample))
        self.all_indices = all_indices
        self.labels = np.array([1]*len(landslide_indices) + [0]*sample_size)
        self.features = np.zeros((len(all_indices), len(self.selected_factors)), dtype=np.float32)

        for i, f_name in enumerate(self.selected_factors):
            self.features[:, i] = self.fr_rasters[f_name][all_indices[:, 0], all_indices[:, 1]]

        # 6. 划分训练集/测试集（7:3，分层采样，论文4.1节）
        self.X_train, self.X_test, self.y_train, self.y_test = train_test_split(
            self.features, self.labels, test_size=0.3, random_state=42, stratify=self.labels
        )
        print(f"  训练集：{len(self.X_train)} 样本 | 测试集：{len(self.X_test)} 样本")
        print(f"  特征维度：{self.features.shape[1]}（筛选后因子）")

    def _train_and_evaluate(self, model, model_name, param_grid):
        """训练模型（论文4.1-4.2节：网格搜索调优，ROC验证）"""
        print(f"\n===== 训练 {model_name} 模型 =====")
        # 网格搜索（5折交叉验证，AUC评分，论文用AUC衡量精度）
        grid = GridSearchCV(
            estimator=model,
            param_grid=param_grid,
            cv=3,
            scoring='roc_auc',
            n_jobs=-1,
            verbose=1,
            refit=True
        )
        grid.fit(self.X_train, self.y_train)

        # 最佳模型评估
        best_model = grid.best_estimator_
        y_pred = best_model.predict(self.X_test)
        y_proba = best_model.predict_proba(self.X_test)[:, 1]
        auc = roc_auc_score(self.y_test, y_proba)
        fpr, tpr, _ = roc_curve(self.y_test, y_proba)
        acc = accuracy_score(self.y_test, y_pred)

        # 输出模型性能
        print(f"  最优参数：{grid.best_params_}")
        print(f"  交叉验证AUC：{grid.best_score_:.4f}")
        print(f"  测试集AUC：{auc:.4f} | 测试集准确率：{acc:.4f}")

        # 保存模型和ROC数据
        self.models[model_name] = best_model
        self.roc_data[model_name] = (fpr, tpr, auc)
        return best_model

    def run_all_models(self):
        """训练论文中的4个模型：SVM、RF、FR-SVM、FR-RF（论文4节）"""
        print("\n===== 开始训练所有模型 =====")

        # 1. 论文参数网格（4.1-4.2节细化参数）
        param_grids = {
            # FR-SVM（论文4.2节：C到32，gamma更细致）
            'FR-SVM': {
                'C': [0.1],
                'gamma': [0.1],
                'kernel': ['rbf'],
                'probability': [True],
                'random_state': [42],
                'class_weight': ['balanced']
            },
        }

        # 2. 训练耦合模型（FR-SVM、FR-RF，用FR值作为特征）
        self._train_and_evaluate(SVC(), 'FR-SVM', param_grids['FR-SVM'])

        # 绘制ROC对比图（论文图11）
        self._plot_roc_comparison()


    def _plot_roc_comparison(self):
        """绘制ROC曲线对比图（论文图11）"""

        plt.figure(figsize=(10, 8))
        colors = {'FR-SVM': 'red'}
        linestyles = {'FR-SVM': '-'}

        for model_name, (fpr, tpr, auc) in self.roc_data.items():
            plt.plot(
                fpr, tpr, color=colors[model_name], linestyle=linestyles[model_name],
                linewidth=2, label=f"{model_name} (AUC={auc:.4f})"
            )
        # 随机猜测线
        plt.plot([0, 1], [0, 1], 'k--', linewidth=1, label='随机猜测 (AUC=0.5)')
        plt.xlabel('假正例率（1-特异性）', fontsize=12)
        plt.ylabel('真正例率（敏感性）', fontsize=12)
        plt.title('滑坡易发性模型ROC曲线对比', fontsize=14, fontweight='bold')
        plt.legend(fontsize=10)
        plt.grid(alpha=0.3)
        # 保存ROC图
        roc_path = os.path.join(self.output_dir, 'model_stats', 'roc_comparison.png')
        plt.savefig(roc_path, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"  ROC对比图已保存：{roc_path}")

    def classify_susceptibility(self, valid_scores, valid_indices, model_name, num_classes=5):
        """易发性分级（仅基于内存中的预测分数，不依赖指数图文件）"""
        print(f"\n===== 分级 {model_name} 易发性图（FR倒序比例分级） =====")
        profile = self.profile.copy()  # 复用栅格配置

        # 初始化分级图（NoData=255，uint8类型；1=极低，5=极高）
        classified = np.full(self.landslide_mask.shape, 255, dtype=np.uint8)
        total_valid = len(valid_scores)
        if total_valid == 0:
            print("  警告：无有效数据，跳过分级")
            return None

        # -------------------------- 分级核心逻辑（FR倒序比例） --------------------------
        # 1. FR值倒序排列（从高到低）
        sorted_scores = np.sort(valid_scores)[::-1]  # 倒序

        # 2. 计算比例断点索引（15%、30%、45%、60%）
        break_percentiles = [0.05, 0.15, 0.35, 0.60]
        break_indices = [int(np.ceil(total_valid * p)) for p in break_percentiles]
        break_indices = [min(idx, total_valid) for idx in break_indices]
        print(f"  倒序后比例断点索引：{break_indices}")

        # 3. 确定阈值
        thresholds = [sorted_scores[idx - 1] if idx > 0 else sorted_scores[0] for idx in break_indices]
        print(f"  分级阈值（从高到低）：{[round(t, 4) for t in thresholds]}")

        # 4. 分配类别
        scores = valid_scores  # 有效像素的预测分数
        class_high_extreme = scores >= thresholds[0]  # 极高（前15%）
        class_high = (scores < thresholds[0]) & (scores >= thresholds[1])  # 高（15%-30%）
        class_mid = (scores < thresholds[1]) & (scores >= thresholds[2])  # 中（30%-45%）
        class_low = (scores < thresholds[2]) & (scores >= thresholds[3])  # 低（45%-60%）
        class_low_extreme = scores < thresholds[3]  # 极低（60%后）

        # 赋值到分级图
        classified[valid_indices] = np.where(
            class_high_extreme, 5,
            np.where(class_high, 4,
                     np.where(class_mid, 3,
                              np.where(class_low, 2, 1)
                              )
                     )
        )
        # -------------------------- 分级逻辑结束 --------------------------

        # 分级统计（保留原逻辑）
        landslide_pixels = (self.landslide_mask == 1) & self.analysis_mask
        total_landslide = np.sum(landslide_pixels)
        total_valid_area = total_valid
        level_names = ['极低', '低', '中', '高', '极高']
        stats = []

        print(f"\n【{model_name} 分级统计】")
        print(f"{'等级':<10} {'滑坡数':<8} {'滑坡占比(%)':<12} {'面积占比(%)':<12} {'滑坡比率':<10}")
        print("-" * 60)
        for level in range(1, num_classes + 1):
            level_mask = (classified == level) & (self.analysis_mask)
            level_landslide = np.sum(landslide_pixels & level_mask)
            level_landslide_ratio = (level_landslide / total_landslide) * 100 if total_landslide > 0 else 0.0
            level_area = np.sum(level_mask)
            level_area_ratio = (level_area / total_valid_area) * 100 if total_valid_area > 0 else 0.0
            landslide_ratio = level_landslide_ratio / level_area_ratio if level_area_ratio > 0 else 0.0

            stats.append({
                'level': level, 'level_name': level_names[level - 1],
                'landslide_count': level_landslide, 'landslide_ratio': level_landslide_ratio,
                'area_ratio': level_area_ratio, 'landslide_ratio_index': landslide_ratio
            })
            print(f"{level_names[level - 1]:<10} {level_landslide:<8} {level_landslide_ratio:<12.2f} "
                  f"{level_area_ratio:<12.2f} {landslide_ratio:<10.4f}")

        # 保存分级图（仅保留分级图）
        profile.update(dtype=np.uint8, nodata=255)
        out_path = os.path.join(self.output_dir, 'susceptibility_maps', f'{model_name}_classified.tif')
        with rasterio.open(out_path, 'w', **profile) as dst:
            dst.write(classified, 1)
        print(f"  分级图已保存：{out_path}")

        # 保存统计表格
        stats_df = pd.DataFrame(stats)
        stats_path = os.path.join(self.output_dir, 'model_stats', f'{model_name}_stats.csv')
        stats_df.to_csv(stats_path, index=False, encoding='utf-8-sig')
        self.model_stats[model_name] = stats
        return out_path





    def run(self):
        """执行完整流程（论文5节：标准化→FR→特征筛选→模型训练→分级制图）"""
        try:
            # 1. 栅格标准化
            self._standardize_rasters()
            # 2. 计算FR+特征筛选
            self.calculate_frequency_ratio()
            # 3. 准备训练数据
            self.prepare_training_data()
            # 4. 训练所有模型（4个模型）
            self.run_all_models()
            # 5. 生成分级图
            # 处理模型结果（仅生成分级图，无指数图）
            for model_name in self.models.keys():
                print(f"\n=== 处理 {model_name} 模型结果 ===")
                model = self.models[model_name]
                valid_indices = np.where(self.analysis_mask)  # 有效像素的行列索引（(row_indices, col_indices)）
                num_valid = len(valid_indices[0])
                if num_valid == 0:
                    print("  错误：无有效像素，跳过处理")
                    continue

                # 1. 提取特征（耦合模型用FR值，纯模型用原始值）
                if model_name.startswith('FR-'):
                    features = np.zeros((num_valid, len(self.selected_factors)), dtype=np.float32)
                    for i, f_name in enumerate(self.selected_factors):
                        features[:, i] = self.fr_rasters[f_name][valid_indices]
                else:
                    features = np.zeros((num_valid, len(self.selected_factors)), dtype=np.float32)
                    for i, f_name in enumerate(self.selected_factors):
                        with rasterio.open(self.factor_paths[f_name]) as src:
                            raw_data = src.read(1)
                        features[:, i] = raw_data[valid_indices]

                # 2. 模型预测易发性概率（0-1范围，无需构建指数图）
                valid_scores = model.predict_proba(features)[:, 1]  # 仅保留预测分数（不生成完整栅格）

                # 3. 直接调用分级函数（传入分数、有效索引）
                self.classify_susceptibility(valid_scores, valid_indices, model_name)
            # 6. 输出最终总结
            self._print_final_summary()
        except Exception as e:
            print(f"\n流程执行失败：{str(e)}")
            traceback.print_exc()

    def _print_final_summary(self):
        """最终结果总结（论文5节结论）"""
        print("\n" + "="*80)
        print("                      滑坡易发性评价流程完成（基于论文改进）")
        print("="*80)
        # 1. 模型AUC对比
        print("\n【各模型AUC对比（论文表2参考）】")
        print(f"{'模型':<10} {'AUC值':<10} {'精度等级（论文标准）':<20}")
        print("-" * 40)
        auc_ranks = sorted(self.roc_data.items(), key=lambda x: x[1][2], reverse=True)
        for model_name, (_, _, auc) in auc_ranks:
            if auc >= 0.9:
                level = "很好（论文最优）"
            elif auc >= 0.7:
                level = "较高"
            else:
                level = "较差"
            print(f"{model_name:<10} {auc:.4f}       {level:<20}")
        # 2. 最优模型推荐
        best_model = auc_ranks[0][0]
        best_auc = auc_ranks[0][1][2]
        print(f"【结果路径】：")
        print(f"  - 易发性图：{os.path.join(self.output_dir, 'susceptibility_maps')}")
        print(f"  - 模型统计：{os.path.join(self.output_dir, 'model_stats')}")
        print("="*80)

if __name__ == '__main__':
    # ---------------------- 用户配置（与论文数据匹配） ----------------------
    RAW_DATA_DIR = r"D:\pytt\pyon\landslide_assessment\raw_factor_paths"  # 替换为你的原始数据路径
    OUTPUT_DIR = r"D:\pytt\pyon\landslide_assessment\output_dir"        # 替换为你的输出路径

    # 原始影响因子文件（16个，与论文3.1节一致）
    raw_factor_files = {
        'elevation': 'elevation.tif',          # 高程
        'slope': 'slope.tif',                  # 坡度
        'aspect': 'aspect.tif',                # 坡向
        'curvature': 'curvature.tif',          # 曲率
        'plan_curvature': 'plan_curvature.tif',# 平面曲率
        'profile_curvature': 'profile_curvature.tif',# 剖面曲率
        'twi': 'twi.tif',                      # 地形湿度指数
        'topographic_relief': 'topographic_relief.tif',# 地形起伏度
        'surface_roughness': 'surface_roughness.tif',# 地表粗糙度
        'dist_to_fault': 'dist_to_fault.tif',  # 距断层距离
        'lithology': 'lithology.tif',          # 地层岩性（分类）
        'land_use': 'land_use.tif',            # 土地利用（分类）
        'ndvi': 'ndvi.tif',                    # NDVI
        'dist_to_river': 'dist_to_river.tif',  # 距水系距离
        'rainfall': 'rainfall.tif'            # 年平均降雨量
        # 'dist_to_road': 'dist_to_road.tif'     # 距道路距离（论文新增）
    }

    # 构建路径
    raw_factor_paths = {name: os.path.join(RAW_DATA_DIR, fname) for name, fname in raw_factor_files.items()}
    landslide_paths = os.path.join(RAW_DATA_DIR, 'landslide_locations.tif')  # 滑坡栅格（值1=滑坡，0=非滑坡）

    # ---------------------- 检查文件+运行 ----------------------
    all_files = list(raw_factor_paths.values()) + [landslide_paths]
    missing = [f for f in all_files if not os.path.exists(f)]
    if missing:
        print("错误：以下文件未找到：")
        for f in missing:
            print(f"  - {f}")
    else:
        # 初始化并运行（1km缓冲区，论文4.1节）
        app = LandslideSusceptibilityApp(
            raw_factor_paths=raw_factor_paths,
            landslide_paths=landslide_paths,
            output_dir=OUTPUT_DIR,
            buffer_distance=1000  # 1km缓冲区
        )
        app.run()