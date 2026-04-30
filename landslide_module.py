"""
滑坡易发性评价模块 - API集成版本
重构自 susceptibility_evaluation.py，提供可调用的评价函数
"""
import os
import numpy as np
import rasterio
from rasterio.warp import reproject, Resampling
from sklearn.model_selection import train_test_split
from sklearn.svm import SVC
from sklearn.metrics import roc_curve, roc_auc_score, accuracy_score
import json
import base64
from io import BytesIO
import matplotlib
matplotlib.use('Agg')  # 使用非GUI后端
import matplotlib.pyplot as plt

plt.rcParams["font.family"] = ["SimHei", "Arial Unicode MS"]
plt.rcParams["axes.unicode_minus"] = False

def run_landslide_evaluation(
    landslide_path,
    factor_paths,
    output_dir,
    buffer_distance=1000,
    num_classes=5,
    model_type='FR-SVM',
    progress_callback=None
):
    """
    执行滑坡易发性评价
    
    Args:
        landslide_path: 滑坡点栅格路径
        factor_paths: 因子栅格路径字典 {factor_name: path}
        output_dir: 输出目录
        buffer_distance: 缓冲区距离（米）
        num_classes: 分级数量
        model_type: 模型类型
        progress_callback: 进度回调函数
    
    Returns:
        dict: 评价结果
    """
    
    os.makedirs(output_dir, exist_ok=True)
    
    if progress_callback:
        progress_callback(10, "正在加载数据...")
    
    # 读取滑坡数据
    with rasterio.open(landslide_path) as src:
        landslide_mask = src.read(1)
        profile = src.profile.copy()
        transform = src.transform
        nodata_value = src.nodata if src.nodata is not None else -9999
    
    # 有效分析区域
    analysis_mask = landslide_mask != nodata_value
    landslide_pixels = (landslide_mask == 1) & analysis_mask
    N = np.sum(landslide_pixels)
    S = np.sum(analysis_mask)
    
    if progress_callback:
        progress_callback(20, "正在计算频率比...")
    
    # 计算FR值（简化版本）
    fr_rasters = {}
    for factor_name, factor_path in factor_paths.items():
        with rasterio.open(factor_path) as src:
            factor_data = src.read(1)
        
        # 简单分级
        valid_mask = (factor_data != nodata_value) & analysis_mask
        if not np.any(valid_mask):
            continue
        
        min_val = factor_data[valid_mask].min()
        max_val = factor_data[valid_mask].max()
        
        if max_val - min_val < 1e-6:
            fr_raster = np.ones_like(factor_data, dtype=np.float32)
        else:
            # 等间隔分级并计算FR
            fr_raster = np.full(factor_data.shape, nodata_value, dtype=np.float32)
            interval = (max_val - min_val) / 6
            
            for i in range(6):
                lower = min_val + i * interval
                upper = min_val + (i + 1) * interval if i < 5 else max_val + 1e-6
                class_mask = (factor_data >= lower) & (factor_data < upper) & analysis_mask
                
                S_ij = np.sum(class_mask)
                if S_ij > 0:
                    N_ij = np.sum(landslide_pixels & class_mask)
                    fr = (N_ij / N) / (S_ij / S) if N > 0 and S > 0 else 0.0
                    fr_raster[class_mask] = fr
        
        fr_rasters[factor_name] = fr_raster
    
    if progress_callback:
        progress_callback(40, "正在准备训练数据...")
    
    # 准备训练数据
    landslide_indices = np.argwhere(landslide_pixels)
    non_landslide_indices = np.argwhere((landslide_mask == 0) & analysis_mask)
    
    sample_size = min(len(landslide_indices), len(non_landslide_indices))
    np.random.shuffle(non_landslide_indices)
    non_landslide_sample = non_landslide_indices[:sample_size]
    
    all_indices = np.vstack((landslide_indices, non_landslide_sample))
    labels = np.array([1] * len(landslide_indices) + [0] * sample_size)
    
    # 提取特征
    features = np.zeros((len(all_indices), len(fr_rasters)), dtype=np.float32)
    factor_names = list(fr_rasters.keys())
    
    for i, factor_name in enumerate(factor_names):
        features[:, i] = fr_rasters[factor_name][all_indices[:, 0], all_indices[:, 1]]
    
    # 划分训练集和测试集
    X_train, X_test, y_train, y_test = train_test_split(
        features, labels, test_size=0.3, random_state=42, stratify=labels
    )
    
    if progress_callback:
        progress_callback(60, "正在训练模型...")
    
    # 训练模型
    model = SVC(C=0.1, gamma=0.1, kernel='rbf', probability=True, random_state=42, class_weight='balanced')
    model.fit(X_train, y_train)
    
    # 评估模型
    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]
    auc = roc_auc_score(y_test, y_proba)
    acc = accuracy_score(y_test, y_pred)
    fpr, tpr, _ = roc_curve(y_test, y_proba)
    
    if progress_callback:
        progress_callback(80, "正在生成结果...")
    
    # 生成ROC曲线图
    plt.figure(figsize=(8, 6))
    plt.plot(fpr, tpr, color='red', linewidth=2, label=f'{model_type} (AUC={auc:.4f})')
    plt.plot([0, 1], [0, 1], 'k--', linewidth=1, label='随机猜测 (AUC=0.5)')
    plt.xlabel('假正例率（1-特异性）', fontsize=12)
    plt.ylabel('真正例率（敏感性）', fontsize=12)
    plt.title('滑坡易发性模型ROC曲线', fontsize=14, fontweight='bold')
    plt.legend(fontsize=10)
    plt.grid(alpha=0.3)
    
    # 转换为base64
    buffer = BytesIO()
    plt.savefig(buffer, format='png', dpi=150, bbox_inches='tight')
    buffer.seek(0)
    roc_image_base64 = base64.b64encode(buffer.read()).decode('utf-8')
    plt.close()
    
    # 预测全图
    valid_indices = np.where(analysis_mask)
    num_valid = len(valid_indices[0])
    
    valid_features = np.zeros((num_valid, len(factor_names)), dtype=np.float32)
    for i, factor_name in enumerate(factor_names):
        valid_features[:, i] = fr_rasters[factor_name][valid_indices]
    
    valid_scores = model.predict_proba(valid_features)[:, 1]
    
    # 分级
    classified = np.full(landslide_mask.shape, 255, dtype=np.uint8)
    sorted_scores = np.sort(valid_scores)[::-1]
    
    break_percentiles = [0.05, 0.15, 0.35, 0.60]
    break_indices = [int(np.ceil(num_valid * p)) for p in break_percentiles]
    thresholds = [sorted_scores[min(idx - 1, num_valid - 1)] for idx in break_indices]
    
    # 分配类别
    for i, (row_idx, col_idx) in enumerate(zip(valid_indices[0], valid_indices[1])):
        score = valid_scores[i]
        if score >= thresholds[0]:
            classified[row_idx, col_idx] = 5  # 极高
        elif score >= thresholds[1]:
            classified[row_idx, col_idx] = 4  # 高
        elif score >= thresholds[2]:
            classified[row_idx, col_idx] = 3  # 中
        elif score >= thresholds[3]:
            classified[row_idx, col_idx] = 2  # 低
        else:
            classified[row_idx, col_idx] = 1  # 极低
    
    # 保存分级图
    classified_path = os.path.join(output_dir, 'landslide_classified.tif')
    profile.update(dtype=np.uint8, nodata=255)
    with rasterio.open(classified_path, 'w', **profile) as dst:
        dst.write(classified, 1)
    
    # 读取 TIF 文件并转换为 base64，用于前端 GeoTIFF 加载
    with open(classified_path, 'rb') as f:
        tif_base64 = base64.b64encode(f.read()).decode('utf-8')
    
    if progress_callback:
        progress_callback(90, "正在生成地图数据...")
    
    # 生成GeoJSON数据用于前端地图显示
    level_names = {1: 'very_low', 2: 'low', 3: 'medium', 4: 'high', 5: 'very_high'}
    features_list = []
    
    # 计算像素大小（地理坐标）
    pixel_width = transform.a
    pixel_height = abs(transform.e)
    
    # 计算边界
    rows, cols = classified.shape
    west = transform.c
    north = transform.f
    east = west + cols * pixel_width
    south = north - rows * pixel_height
    
    # 为每个有效像素创建GeoJSON特征（采样以减少数据量）
    sample_step = max(1, min(rows, cols) // 100)  # 采样步长，确保不超过10000个特征
    
    for row_idx in range(0, rows, sample_step):
        for col_idx in range(0, cols, sample_step):
            level_value = classified[row_idx, col_idx]
            if level_value == 255:  # 跳过无效值
                continue
            
            level_name = level_names.get(level_value, 'unknown')
            
            # 计算像素中心的地理坐标
            x = west + (col_idx + 0.5) * pixel_width
            y = north - (row_idx + 0.5) * pixel_height
            
            # 创建像素多边形
            half_w = pixel_width * sample_step / 2
            half_h = pixel_height * sample_step / 2
            polygon_coords = [
                [x - half_w, y - half_h],
                [x + half_w, y - half_h],
                [x + half_w, y + half_h],
                [x - half_w, y + half_h],
                [x - half_w, y - half_h]
            ]
            
            feature = {
                "type": "Feature",
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [polygon_coords]
                },
                "properties": {
                    "susceptibility_level": level_name,
                    "level": level_name,  # 兼容性字段
                    "level_value": int(level_value)
                }
            }
            features_list.append(feature)
    
    geojson_data = {
        "type": "FeatureCollection",
        "features": features_list
    }
    
    # 统计易发性等级分布
    susceptibility_distribution = {}
    for level_value, level_name in level_names.items():
        count = np.sum(classified == level_value)
        susceptibility_distribution[level_name] = int(count)
    
    if progress_callback:
        progress_callback(100, "评价完成")
    
    # 返回结果
    return {
        'auc': float(auc),
        'accuracy': float(acc),
        'selected_factors': factor_names,
        'roc_image': roc_image_base64,
        'classified_path': classified_path,
        'model_type': model_type,
        'tif_data': tif_base64,  # TIF 文件的 base64 数据，用于前端 GeoTIFF 加载
        'map_data': geojson_data,  # GeoJSON 数据作为备用
        'bounds': {
            'west': float(west),
            'south': float(south),
            'east': float(east),
            'north': float(north)
        },
        'susceptibility_distribution': susceptibility_distribution
    }
