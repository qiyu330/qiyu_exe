from flask import Flask, jsonify, send_from_directory, request
from flask_cors import CORS
import json
import os
from dotenv import load_dotenv
import psycopg2
from config import DB_CONFIG

# 加载环境变量
load_dotenv()

# 配置 Flask 以服务 Vue.js 前端构建文件
app = Flask(__name__, 
            static_folder='frontend/dist',
            static_url_path='')
CORS(app)  # 允许跨域请求


def get_db_connection():
    """建立并返回一个数据库连接"""
    conn = None
    try:
        print(f"尝试连接到数据库: {DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['database']} (用户: {DB_CONFIG['user']})")
        conn = psycopg2.connect(**DB_CONFIG)
        print("数据库连接成功")
        return conn
    except psycopg2.OperationalError as e:
        print(f"数据库连接失败 - 操作错误: {e}")
        print(f"请检查: 1. PostgreSQL服务器是否运行 2. 连接配置是否正确 3. 网络连接是否正常")
        return None
    except psycopg2.ProgrammingError as e:
        print(f"数据库连接失败 - 编程错误: {e}")
        print(f"请检查: 1. 数据库名称是否正确 2. 用户权限是否足够")
        return None
    except Exception as e:
        print(f"数据库连接失败 - 未知错误: {e}")
        print(f"完整错误类型: {type(e).__name__}")
        print(f"当前配置: {DB_CONFIG}")
        return None

def insert_geojson_to_db(geojson_data):
    """将GeoJSON数据插入到yxraster表中"""
    conn = get_db_connection()
    if not conn:
        return False, "无法连接到数据库"

    try:
        cur = conn.cursor()
        inserted_count = 0
        for feature in geojson_data.get('features', []):
            geometry = feature.get('geometry')
            properties = feature.get('properties', {})

            if not geometry:
                print("跳过缺少几何信息的要素")
                continue

            yfx_value = properties.get('yfx')
            if yfx_value is None or not isinstance(yfx_value, (int, float)):
                print(f"跳过缺少有效 'yfx' 属性的要素: {properties}")
                continue

            # 确保 yfx 是整数，并限制在 0-4 范围内
            yfx_value = int(yfx_value)
            if not (0 <= yfx_value <= 4):
                print(f"跳过 'yfx' 值超出范围 (0-4) 的要素: {yfx_value}")
                continue
            
            # 尝试获取name字段，如果不存在则使用默认值
            name_value = properties.get('name', f"导入区域_{inserted_count + 1}")

            # ST_SetSRID(ST_GeomFromGeoJSON(...), 4326) 确保几何对象的SRID
            # 对于GeoJSON，通常假定坐标是WGS84 (SRID 4326)
            query = """
                INSERT INTO yxraster (geom, yfx, name)
                VALUES (ST_SetSRID(ST_GeomFromGeoJSON(%s), 4326), %s, %s);
            """
            cur.execute(query, (json.dumps(geometry), yfx_value, name_value))
            inserted_count += 1
        
        conn.commit()
        return True, f"成功插入 {inserted_count} 条数据"
    except psycopg2.Error as e:
        conn.rollback()
        print(f"插入GeoJSON数据失败: {e}")
        return False, f"数据库操作失败: {e}"
    except Exception as e:
        conn.rollback()
        print(f"处理GeoJSON数据失败: {e}")
        return False, f"服务器内部错误: {e}"
    finally:
        if conn:
            cur.close()
            conn.close()

@app.route('/')
def serve_vue_app():
    """返回 Vue.js 前端应用"""
    return send_from_directory('frontend/dist', 'index.html')

@app.route('/api/db/susceptibility', methods=['GET'])
def get_db_susceptibility_data():
    """从数据库中获取易发性评价数据并转换为GeoJSON"""
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "error": "无法连接到数据库"}), 500

    try:
        cur = conn.cursor()
        query = """SELECT row_to_json(fc) FROM (
            SELECT 'FeatureCollection' As type, array_to_json(array_agg(f)) As features FROM (
                SELECT 'Feature' As type
                    , ST_AsGeoJSON(ST_Transform(ST_SetSRID(s.geom, 4326), 4326))::json As geometry  -- 先设置SRID为4326，然后转换为WGS 84
                    , row_to_json((SELECT p FROM (SELECT 
                        CASE
                            WHEN s.yfx = 0 THEN 'very_low'
                            WHEN s.yfx = 1 THEN 'low'
                            WHEN s.yfx = 2 THEN 'medium'
                            WHEN s.yfx = 3 THEN 'high'
                            WHEN s.yfx = 4 THEN 'very_high'
                            ELSE 'unknown'
                        END AS level,
                        s.yfx AS value
                    ) p)) As properties
                FROM yxraster As s WHERE ST_IsValid(s.geom) AND ST_GeometryType(s.geom) != 'ST_GeometryCollection'
            ) As f
        ) As fc;"""
        cur.execute(query)
        geojson_data = cur.fetchone()[0]

        if geojson_data and 'features' in geojson_data:
            total_features = len(geojson_data['features'])
        else:
            total_features = 0
            geojson_data = {"type": "FeatureCollection", "features": []} # 返回空的FeatureCollection

        return jsonify({
            "success": True,
            "data": geojson_data,
            "total": total_features
        })
    except psycopg2.Error as e:
        print(f"查询数据库易发性数据失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500
    finally:
        if conn:
            cur.close()
            conn.close()

@app.route('/api/db/susceptibility/raster', methods=['GET'])
def get_db_susceptibility_raster():
    """从数据库中获取易发性评价数据并转换为栅格 TIF 格式（base64）"""
    import numpy as np
    import rasterio
    from rasterio.transform import from_bounds
    from rasterio.features import rasterize
    from shapely.geometry import shape
    import base64
    import tempfile
    
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "error": "无法连接到数据库"}), 500

    try:
        cur = conn.cursor()
        # 获取所有易发性数据的几何和等级
        query = """
            SELECT 
                ST_AsGeoJSON(ST_Transform(ST_SetSRID(s.geom, 4326), 4326))::json As geometry,
                s.yfx AS level_value
            FROM yxraster As s 
            WHERE ST_IsValid(s.geom) AND ST_GeometryType(s.geom) != 'ST_GeometryCollection'
        """
        cur.execute(query)
        rows = cur.fetchall()
        
        if not rows:
            return jsonify({"success": False, "error": "没有找到易发性数据"}), 404
        
        # 收集所有几何和对应的等级值
        geometries = []
        for row in rows:
            geom_json = row[0]
            level_value = row[1]
            if geom_json and level_value is not None:
                try:
                    geom = shape(geom_json)
                    # 将等级值映射到 1-5（与滑坡易发性一致）
                    # 数据库中 yfx: 0=very_low, 1=low, 2=medium, 3=high, 4=very_high
                    # 映射到: 1=very_low, 2=low, 3=medium, 4=high, 5=very_high
                    mapped_value = level_value + 1
                    geometries.append((geom, mapped_value))
                except Exception as e:
                    print(f"解析几何失败: {e}")
                    continue
        
        if not geometries:
            return jsonify({"success": False, "error": "无法解析几何数据"}), 500
        
        # 计算边界
        all_bounds = [g[0].bounds for g in geometries]
        west = min(b[0] for b in all_bounds)
        south = min(b[1] for b in all_bounds)
        east = max(b[2] for b in all_bounds)
        north = max(b[3] for b in all_bounds)
        
        # 计算栅格尺寸（根据范围自动调整，保持合理的分辨率）
        width_deg = east - west
        height_deg = north - south
        # 目标分辨率约 100m（约 0.001 度）
        resolution = 0.001
        width = max(100, min(1000, int(width_deg / resolution)))
        height = max(100, min(1000, int(height_deg / resolution)))
        
        # 创建变换
        transform = from_bounds(west, south, east, north, width, height)
        
        # 栅格化
        raster = rasterize(
            geometries,
            out_shape=(height, width),
            transform=transform,
            fill=255,  # nodata
            dtype=np.uint8
        )
        
        # 保存为临时 TIF 文件
        with tempfile.NamedTemporaryFile(suffix='.tif', delete=False) as tmp:
            tmp_path = tmp.name
        
        with rasterio.open(
            tmp_path, 'w', driver='GTiff',
            height=height, width=width, count=1,
            dtype=np.uint8, crs='EPSG:4326', transform=transform, nodata=255
        ) as dst:
            dst.write(raster, 1)
        
        # 读取并转换为 base64
        with open(tmp_path, 'rb') as f:
            tif_base64 = base64.b64encode(f.read()).decode('utf-8')
        
        # 删除临时文件
        os.remove(tmp_path)
        
        # 统计各等级分布
        level_names = {1: 'very_low', 2: 'low', 3: 'medium', 4: 'high', 5: 'very_high'}
        distribution = {}
        for level_value, level_name in level_names.items():
            count = int(np.sum(raster == level_value))
            distribution[level_name] = count
        
        # 同时返回 GeoJSON 格式的数据用于统计信息更新
        geojson_features = []
        for geom, level_value in geometries:
            level_name = level_names.get(level_value, 'unknown')
            geojson_features.append({
                "type": "Feature",
                "geometry": geom.__geo_interface__,
                "properties": {
                    "level": level_name,
                    "susceptibility_level": level_name,
                    "value": level_value
                }
            })
        
        geojson_data = {
            "type": "FeatureCollection",
            "features": geojson_features
        }
        
        return jsonify({
            "success": True,
            "tif_data": tif_base64,
            "geojson_data": geojson_data,  # 添加 GeoJSON 数据用于统计
            "bounds": {
                "west": float(west),
                "south": float(south),
                "east": float(east),
                "north": float(north)
            },
            "width": width,
            "height": height,
            "distribution": distribution,
            "total": len(geometries)
        })
        
    except Exception as e:
        print(f"生成易发性栅格数据失败: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500
    finally:
        if conn:
            cur.close()
            conn.close()


@app.route('/api/postgis/vector', methods=['GET'])
def get_postgis_vector_data():
    """从PostGIS数据库中获取矢量数据并转换为GeoJSON"""
    table_name = request.args.get('table')
    schema_name = request.args.get('schema', 'public')
    geom_column = request.args.get('geom_column', 'geom')

    if not table_name:
        return jsonify({"success": False, "error": "缺少表名参数 (table)"}), 400

    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "error": "无法连接到数据库"}), 500

    try:
        cur = conn.cursor()
        # 使用ST_AsGeoJSON函数将几何数据转换为GeoJSON格式
        # ST_Transform(lg.{geom_column}, 4326) 确保转换到WGS 84
        query = f"""SELECT row_to_json(fc) FROM (
            SELECT 'FeatureCollection' As type, array_to_json(array_agg(f)) As features FROM (
                SELECT 'Feature' As type
                    , ST_AsGeoJSON(ST_Transform(lg.{geom_column}, 4326))::json As geometry
                    , row_to_json((SELECT p FROM (SELECT lg.*) p)) As properties
                FROM {schema_name}.{table_name} As lg WHERE ST_IsValid(lg.{geom_column}) AND ST_GeometryType(lg.{geom_column}) != 'ST_GeometryCollection'
            ) As f
        ) As fc;"""
        cur.execute(query)
        geojson_data = cur.fetchone()[0]

        if geojson_data and 'features' in geojson_data:
            total_features = len(geojson_data['features'])
        else:
            total_features = 0
            geojson_data = {"type": "FeatureCollection", "features": []} # 返回空的FeatureCollection

        return jsonify({
            "success": True,
            "data": geojson_data,
            "total": total_features
        })
    except psycopg2.Error as e:
        print(f"查询PostGIS数据失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500
    finally:
        if conn:
            cur.close()
            conn.close()

@app.route('/api/postgis/tables', methods=['GET'])
def get_postgis_tables():
    """列出数据库中包含几何字段的PostGIS表"""
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "error": "无法连接到数据库"}), 500

    try:
        cur = conn.cursor()
        query = """
            SELECT
                f_table_schema AS schema,
                f_table_name AS table,
                f_geometry_column AS geometry_column,
                type AS geometry_type
            FROM
                geometry_columns
            ORDER BY
                f_table_schema, f_table_name;
        """
        cur.execute(query)
        tables = cur.fetchall()
        
        table_list = []
        for row in tables:
            table_list.append({
                "schema": row[0],
                "table": row[1],
                "geometry_column": row[2],
                "geometry_type": row[3]
            })

        return jsonify({"success": True, "tables": table_list})
    except psycopg2.Error as e:
        print(f"查询PostGIS表失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500
    finally:
        if conn:
            cur.close()
            conn.close()

@app.route('/api/postgis/raster/tables', methods=['GET'])
def get_postgis_raster_tables():
    """列出数据库中包含栅格字段的PostGIS表"""
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "error": "无法连接到数据库"}), 500

    try:
        cur = conn.cursor()
        query = """
            SELECT
                r_table_schema AS schema,
                r_table_name AS table,
                r_raster_column AS raster_column
            FROM
                raster_columns
            ORDER BY
                r_table_schema, r_table_name;
        """
        cur.execute(query)
        tables = cur.fetchall()
        
        table_list = []
        for row in tables:
            table_list.append({
                "schema": row[0],
                "table": row[1],
                "raster_column": row[2]
            })

        return jsonify({"success": True, "tables": table_list})
    except psycopg2.Error as e:
        print(f"查询PostGIS栅格表失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500
    finally:
        if conn:
            cur.close()
            conn.close()

@app.route('/api/geojson/preview', methods=['POST'])
def preview_geojson():
    """接收GeoJSON文件并返回其内容以供预览"""
    if 'file' not in request.files:
        return jsonify({"success": False, "error": "没有文件部分"}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({"success": False, "error": "没有选择文件"}), 400
    
    if file and file.filename.endswith('.geojson'):
        try:
            geojson_data = json.load(file)
            # 这里可以添加对GeoJSON结构的进一步验证
            if 'type' in geojson_data and 'features' in geojson_data:
                 return jsonify({"success": True, "data": geojson_data})
            else:
                return jsonify({"success": False, "error": "无效的GeoJSON文件格式"}), 400
        except json.JSONDecodeError:
            return jsonify({"success": False, "error": "文件不是有效的JSON"}), 400
        except Exception as e:
            return jsonify({"success": False, "error": f"处理文件时出错: {e}"}), 500
    
    return jsonify({"success": False, "error": "无效的文件类型，请上传.geojson文件"}), 400

@app.route('/api/statistics', methods=['GET'])
def get_statistics():
    """获取统计数据"""
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "error": "无法连接到数据库"}), 500

    try:
        cur = conn.cursor()
        query = """
            SELECT
                COUNT(*) AS total,
                COUNT(CASE WHEN yfx = 0 THEN 1 END) AS very_low_count,
                COUNT(CASE WHEN yfx = 1 THEN 1 END) AS low_count,
                COUNT(CASE WHEN yfx = 2 THEN 1 END) AS medium_count,
                COUNT(CASE WHEN yfx = 3 THEN 1 END) AS high_count,
                COUNT(CASE WHEN yfx = 4 THEN 1 END) AS very_high_count,
                AVG(yfx) AS average_value
            FROM yxraster;
        """
        cur.execute(query)
        stats = cur.fetchone()

        if stats:
            total = stats[0]
            very_low_count = stats[1]
            low_count = stats[2]
            medium_count = stats[3]
            high_count = stats[4]
            very_high_count = stats[5]
            average_value = round(stats[6], 2) if stats[6] is not None else 0.0

            return jsonify({
                "success": True,
                "statistics": {
                    "total": total,
                    "by_level": {
                        "very_low": very_low_count,
                        "low": low_count,
                        "medium": medium_count,
                        "high": high_count,
                        "very_high": very_high_count
                    },
                    "average_value": average_value
                }
            })
        else:
            return jsonify({
                "success": False,
                "error": "未找到统计数据"
            }), 404
    except psycopg2.Error as e:
        print(f"查询统计数据失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500
    finally:
        if conn:
            cur.close()
            conn.close()

@app.route('/api/postgis/raster', methods=['GET'])
def get_postgis_raster_data():
    """从PostGIS数据库中获取栅格数据并转换为GeoJSON (通过WMS服务提供)"""
    # 栅格数据通常不直接以GeoJSON形式传输整个栅格
    # 而是通过WMS (Web Map Service) 或WMTS (Web Map Tile Service) 服务提供瓦片
    # 前端会直接请求WMS服务，后端只需提供WMS服务的配置信息或代理
    # 为简化起见，这里假设您有一个GeoServer或其他WMS服务在运行
    # 前端需要知道如何构建WMS请求的URL
    
    # 实际上，此后端端点可能不需要返回任何实际的栅格数据
    # 它可能只用于返回WMS服务的URL或其他配置信息
    
    # 或者，如果后端需要代理WMS请求，那么逻辑会更复杂
    
    # 暂时，我们返回一个指示前端应该如何构造WMS请求的信息
    
    # 以下是示例WMS配置信息，您需要根据实际GeoServer配置进行修改
    wms_config = {
        "success": True,
        "message": "请使用WMS服务加载栅格数据",
        "wms_base_url": "http://localhost:8080/geoserver/wms", # 示例GeoServer WMS地址
        "layers_prefix": "public:", # 假设图层前缀是 public:
        "format": "image/png",
        "transparent": True,
        "version": "1.3.0",
        "srs": "EPSG:4326" # WMS请求的坐标系
    }
    return jsonify(wms_config)

@app.route('/api/geojson/upload', methods=['POST'])
def upload_geojson():
    """接收并处理上传的GeoJSON文件,将其导入到数据库"""
    if 'file' not in request.files:
        return jsonify({"success": False, "error": "没有文件部分"}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({"success": False, "error": "没有选择文件"}), 400

    if file and file.filename.endswith('.geojson'):
        try:
            geojson_data = json.load(file)
            success, message = insert_geojson_to_db(geojson_data)
            if success:
                return jsonify({"success": True, "message": message}), 200
            else:
                return jsonify({"success": False, "error": message}), 500
        except json.JSONDecodeError:
            return jsonify({"success": False, "error": "无效的GeoJSON文件格式"}), 400
        except Exception as e:
            return jsonify({"success": False, "error": f"处理GeoJSON文件失败: {e}"}), 500
    else:
        return jsonify({"success": False, "error": "不支持的文件类型，请上传.geojson文件"}), 400

# ==================== 本地文件上传 API ====================
import uuid
import zipfile
from werkzeug.utils import secure_filename

# 存储已加载的本地图层（在生产环境中应使用数据库或Redis）
local_layers_storage = {}

# 本地文件上传目录
LOCAL_UPLOAD_FOLDER = 'local_uploads'
os.makedirs(LOCAL_UPLOAD_FOLDER, exist_ok=True)

# 允许的文件扩展名
ALLOWED_RASTER_EXTENSIONS = {'.tif', '.tiff', '.geotiff'}
ALLOWED_VECTOR_EXTENSIONS = {'.shp', '.shx', '.dbf', '.prj', '.cpg', '.sbn', '.sbx'}

def allowed_raster_file(filename):
    """检查是否是允许的栅格文件类型"""
    return os.path.splitext(filename.lower())[1] in ALLOWED_RASTER_EXTENSIONS

def allowed_vector_file(filename):
    """检查是否是允许的矢量文件类型"""
    return os.path.splitext(filename.lower())[1] in ALLOWED_VECTOR_EXTENSIONS

@app.route('/api/local/upload/tif', methods=['POST'])
def upload_local_tif():
    """上传本地 TIF 栅格文件并转换为可视化图层"""
    if 'file' not in request.files:
        return jsonify({"success": False, "error": "没有文件部分"}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({"success": False, "error": "没有选择文件"}), 400
    
    if not allowed_raster_file(file.filename):
        return jsonify({"success": False, "error": "不支持的文件类型，请上传 .tif 或 .tiff 文件"}), 400
    
    try:
        # 生成唯一的图层 ID
        layer_id = f"raster_{uuid.uuid4().hex[:8]}"
        layer_name = request.form.get('layer_name', os.path.splitext(file.filename)[0])
        color_ramp = request.form.get('color_ramp', 'viridis')
        
        # 保存文件
        layer_dir = os.path.join(LOCAL_UPLOAD_FOLDER, layer_id)
        os.makedirs(layer_dir, exist_ok=True)
        
        # 使用安全的文件名处理，保留原始扩展名
        original_filename = file.filename
        ext = os.path.splitext(original_filename)[1].lower()
        # 使用统一的基础名称（避免中文编码问题）
        filename = f"{layer_id}{ext}"
        file_path = os.path.join(layer_dir, filename)
        file.save(file_path)
        
        # 尝试使用 rasterio 读取栅格信息
        try:
            import rasterio
            from rasterio.warp import transform_bounds
            
            with rasterio.open(file_path) as src:
                # 获取栅格元信息
                bounds = src.bounds
                crs = src.crs
                width = src.width
                height = src.height
                count = src.count
                dtype = str(src.dtypes[0])
                
                # 转换边界到 WGS84
                if crs and crs.to_epsg() != 4326:
                    bounds = transform_bounds(crs, 'EPSG:4326', *bounds)
                
                # 读取统计信息
                stats = []
                import math
                import numpy as np
                for i in range(1, count + 1):
                    data = src.read(i)
                    nodata = src.nodata
                    
                    # 过滤掉 nodata 值和极端值进行统计
                    valid_mask = np.ones(data.shape, dtype=bool)
                    
                    # 过滤 nodata
                    if nodata is not None:
                        valid_mask &= (data != nodata)
                    
                    # 过滤 NaN 和 Inf
                    valid_mask &= np.isfinite(data)
                    
                    # 过滤极端值（float32 的最小/最大值通常用作 nodata）
                    if data.dtype == np.float32:
                        valid_mask &= (data > -3.4e+38)
                        valid_mask &= (data < 3.4e+38)
                    
                    valid_data = data[valid_mask]
                    
                    # 计算统计值
                    if len(valid_data) > 0:
                        min_val = float(valid_data.min())
                        max_val = float(valid_data.max())
                        mean_val = float(valid_data.mean())
                        
                        # 再次检查结果是否有效
                        if math.isinf(min_val) or math.isnan(min_val):
                            min_val = None
                        if math.isinf(max_val) or math.isnan(max_val):
                            max_val = None
                        if math.isinf(mean_val) or math.isnan(mean_val):
                            mean_val = None
                    else:
                        min_val = None
                        max_val = None
                        mean_val = None
                    
                    # 确保 nodata 值也是有效的 JSON 数值
                    nodata_val = nodata
                    if nodata_val is not None:
                        if math.isinf(nodata_val) or math.isnan(nodata_val):
                            nodata_val = None
                    
                    stats.append({
                        'band': i,
                        'min': min_val,
                        'max': max_val,
                        'mean': mean_val,
                        'nodata': nodata_val
                    })
                
                # 读取 TIF 文件并转换为 base64
                import base64
                with open(file_path, 'rb') as f:
                    tif_base64 = base64.b64encode(f.read()).decode('utf-8')
                
                # 创建简化的 GeoJSON 边界多边形
                bounds_geojson = {
                    "type": "FeatureCollection",
                    "features": [{
                        "type": "Feature",
                        "geometry": {
                            "type": "Polygon",
                            "coordinates": [[
                                [bounds[0], bounds[1]],  # 左下
                                [bounds[2], bounds[1]],  # 右下
                                [bounds[2], bounds[3]],  # 右上
                                [bounds[0], bounds[3]],  # 左上
                                [bounds[0], bounds[1]]   # 闭合
                            ]]
                        },
                        "properties": {
                            "layer_id": layer_id,
                            "layer_name": layer_name,
                            "type": "raster",
                            "width": width,
                            "height": height,
                            "bands": count,
                            "dtype": dtype,
                            "stats": stats
                        }
                    }]
                }
                
                # 存储图层信息
                local_layers_storage[layer_id] = {
                    "id": layer_id,
                    "name": layer_name,
                    "type": "raster",
                    "file_path": file_path,
                    "bounds": {
                        "west": bounds[0],
                        "south": bounds[1],
                        "east": bounds[2],
                        "north": bounds[3]
                    },
                    "metadata": {
                        "width": width,
                        "height": height,
                        "bands": count,
                        "dtype": dtype,
                        "crs": str(crs) if crs else None,
                        "stats": stats
                    },
                    "data": bounds_geojson,
                    "color_ramp": color_ramp,
                    "tif_data": tif_base64  # 存储 base64 数据
                }
                
                return jsonify({
                    "success": True,
                    "layer_id": layer_id,
                    "layer_name": layer_name,
                    "type": "raster",
                    "bounds": {
                        "west": bounds[0],
                        "south": bounds[1],
                        "east": bounds[2],
                        "north": bounds[3]
                    },
                    "metadata": {
                        "width": width,
                        "height": height,
                        "bands": count,
                        "dtype": dtype,
                        "stats": stats
                    },
                    "data": bounds_geojson,
                    "tif_data": tif_base64  # 返回 base64 编码的 TIF 数据
                })
        
        except ImportError:
            # rasterio 未安装，返回基本信息
            local_layers_storage[layer_id] = {
                "id": layer_id,
                "name": layer_name,
                "type": "raster",
                "file_path": file_path,
                "data": None
            }
            return jsonify({
                "success": True,
                "layer_id": layer_id,
                "layer_name": layer_name,
                "type": "raster",
                "message": "文件已上传，但无法读取栅格元信息（需要安装 rasterio）"
            })
    
    except Exception as e:
        print(f"上传TIF文件失败: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/local/upload/shp', methods=['POST'])
def upload_local_shp():
    """上传本地 SHP 矢量文件并转换为 GeoJSON"""
    if 'files' not in request.files:
        return jsonify({"success": False, "error": "没有文件部分"}), 400
    
    files = request.files.getlist('files')
    if not files or len(files) == 0:
        return jsonify({"success": False, "error": "没有选择文件"}), 400
    
    # 检查是否包含 .shp 文件
    shp_file = None
    for f in files:
        if f.filename.lower().endswith('.shp'):
            shp_file = f
            break
    
    if not shp_file:
        return jsonify({"success": False, "error": "缺少 .shp 文件"}), 400
    
    try:
        # 生成唯一的图层 ID
        layer_id = f"vector_{uuid.uuid4().hex[:8]}"
        layer_name = request.form.get('layer_name', os.path.splitext(shp_file.filename)[0])
        
        # 保存所有文件
        layer_dir = os.path.join(LOCAL_UPLOAD_FOLDER, layer_id)
        os.makedirs(layer_dir, exist_ok=True)
        
        saved_files = []
        shp_path = None
        for f in files:
            if allowed_vector_file(f.filename):
                # 使用安全的文件名处理，保留中文字符
                original_filename = f.filename
                # 获取文件扩展名
                ext = os.path.splitext(original_filename)[1].lower()
                # 使用统一的基础名称（避免中文编码问题）
                base_name = layer_id
                filename = f"{base_name}{ext}"
                file_path = os.path.join(layer_dir, filename)
                f.save(file_path)
                saved_files.append(file_path)
                if ext == '.shp':
                    shp_path = file_path
        
        if not shp_path:
            return jsonify({"success": False, "error": "保存 SHP 文件失败"}), 500
        
        # 尝试使用 geopandas 或 fiona 读取 shapefile
        try:
            import geopandas as gpd
            
            # 读取 shapefile
            gdf = gpd.read_file(shp_path)
            
            # 转换为 WGS84
            if gdf.crs and gdf.crs.to_epsg() != 4326:
                gdf = gdf.to_crs(epsg=4326)
            
            # 转换为 GeoJSON
            geojson_data = json.loads(gdf.to_json())
            
            # 获取边界
            bounds = gdf.total_bounds  # [minx, miny, maxx, maxy]
            
            # 获取属性字段列表
            fields = list(gdf.columns)
            if 'geometry' in fields:
                fields.remove('geometry')
            
            # 存储图层信息
            local_layers_storage[layer_id] = {
                "id": layer_id,
                "name": layer_name,
                "type": "vector",
                "file_path": shp_path,
                "bounds": {
                    "west": float(bounds[0]),
                    "south": float(bounds[1]),
                    "east": float(bounds[2]),
                    "north": float(bounds[3])
                },
                "metadata": {
                    "feature_count": len(gdf),
                    "geometry_type": gdf.geom_type.unique().tolist(),
                    "fields": fields,
                    "crs": str(gdf.crs) if gdf.crs else None
                },
                "data": geojson_data
            }
            
            return jsonify({
                "success": True,
                "layer_id": layer_id,
                "layer_name": layer_name,
                "type": "vector",
                "bounds": {
                    "west": float(bounds[0]),
                    "south": float(bounds[1]),
                    "east": float(bounds[2]),
                    "north": float(bounds[3])
                },
                "metadata": {
                    "feature_count": len(gdf),
                    "geometry_type": gdf.geom_type.unique().tolist(),
                    "fields": fields
                },
                "data": geojson_data
            })
        
        except ImportError:
            # geopandas 未安装，尝试使用 fiona
            try:
                import fiona
                from fiona.transform import transform_geom
                
                features = []
                with fiona.open(shp_path) as src:
                    src_crs = src.crs
                    bounds = src.bounds
                    
                    for feature in src:
                        # 转换坐标系
                        if src_crs and src_crs.get('init') != 'epsg:4326':
                            feature['geometry'] = transform_geom(
                                src_crs, 'EPSG:4326', feature['geometry']
                            )
                        features.append({
                            "type": "Feature",
                            "geometry": dict(feature['geometry']),
                            "properties": dict(feature['properties'])
                        })
                
                geojson_data = {
                    "type": "FeatureCollection",
                    "features": features
                }
                
                local_layers_storage[layer_id] = {
                    "id": layer_id,
                    "name": layer_name,
                    "type": "vector",
                    "file_path": shp_path,
                    "data": geojson_data
                }
                
                return jsonify({
                    "success": True,
                    "layer_id": layer_id,
                    "layer_name": layer_name,
                    "type": "vector",
                    "data": geojson_data
                })
            
            except ImportError:
                return jsonify({
                    "success": False,
                    "error": "需要安装 geopandas 或 fiona 来读取 shapefile"
                }), 500
    
    except Exception as e:
        print(f"上传SHP文件失败: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/local/preview/tif', methods=['POST'])
def preview_local_tif():
    """预览本地 TIF 文件（获取元信息）"""
    if 'file' not in request.files:
        return jsonify({"success": False, "error": "没有文件部分"}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({"success": False, "error": "没有选择文件"}), 400
    
    try:
        import rasterio
        from rasterio.warp import transform_bounds
        import tempfile
        
        # 保存到临时文件
        with tempfile.NamedTemporaryFile(delete=False, suffix='.tif') as tmp:
            file.save(tmp.name)
            tmp_path = tmp.name
        
        try:
            with rasterio.open(tmp_path) as src:
                bounds = src.bounds
                crs = src.crs
                
                if crs and crs.to_epsg() != 4326:
                    bounds = transform_bounds(crs, 'EPSG:4326', *bounds)
                
                info = {
                    "filename": file.filename,
                    "width": src.width,
                    "height": src.height,
                    "bands": src.count,
                    "dtype": str(src.dtypes[0]),
                    "crs": str(crs) if crs else None,
                    "bounds": {
                        "west": bounds[0],
                        "south": bounds[1],
                        "east": bounds[2],
                        "north": bounds[3]
                    },
                    "nodata": src.nodata
                }
                
                return jsonify({"success": True, "info": info})
        finally:
            os.unlink(tmp_path)
    
    except ImportError:
        return jsonify({"success": False, "error": "需要安装 rasterio 来预览 TIF 文件"}), 500
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/local/preview/shp', methods=['POST'])
def preview_local_shp():
    """预览本地 SHP 文件（获取元信息）"""
    if 'files' not in request.files:
        return jsonify({"success": False, "error": "没有文件部分"}), 400
    
    files = request.files.getlist('files')
    
    try:
        import geopandas as gpd
        import tempfile
        
        # 保存所有文件到临时目录
        with tempfile.TemporaryDirectory() as tmp_dir:
            shp_path = None
            for f in files:
                if allowed_vector_file(f.filename):
                    file_path = os.path.join(tmp_dir, secure_filename(f.filename))
                    f.save(file_path)
                    if f.filename.lower().endswith('.shp'):
                        shp_path = file_path
            
            if not shp_path:
                return jsonify({"success": False, "error": "缺少 .shp 文件"}), 400
            
            gdf = gpd.read_file(shp_path)
            bounds = gdf.total_bounds
            
            fields = list(gdf.columns)
            if 'geometry' in fields:
                fields.remove('geometry')
            
            info = {
                "filename": os.path.basename(shp_path),
                "feature_count": len(gdf),
                "geometry_type": gdf.geom_type.unique().tolist(),
                "fields": fields,
                "crs": str(gdf.crs) if gdf.crs else None,
                "bounds": {
                    "west": float(bounds[0]),
                    "south": float(bounds[1]),
                    "east": float(bounds[2]),
                    "north": float(bounds[3])
                }
            }
            
            return jsonify({"success": True, "info": info})
    
    except ImportError:
        return jsonify({"success": False, "error": "需要安装 geopandas 来预览 SHP 文件"}), 500
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/local/layers', methods=['GET'])
def get_local_layers():
    """获取已加载的本地数据列表"""
    layers = []
    for layer_id, layer_info in local_layers_storage.items():
        layers.append({
            "id": layer_info["id"],
            "name": layer_info["name"],
            "type": layer_info["type"],
            "bounds": layer_info.get("bounds"),
            "metadata": layer_info.get("metadata")
        })
    
    return jsonify({"success": True, "layers": layers})

@app.route('/api/local/layers/<layer_id>', methods=['GET'])
def get_local_layer(layer_id):
    """获取指定本地图层的完整数据"""
    if layer_id not in local_layers_storage:
        return jsonify({"success": False, "error": "图层不存在"}), 404
    
    layer_info = local_layers_storage[layer_id]
    return jsonify({
        "success": True,
        "layer": layer_info
    })

@app.route('/api/local/layers/<layer_id>', methods=['DELETE'])
def delete_local_layer(layer_id):
    """删除本地加载的图层"""
    if layer_id not in local_layers_storage:
        return jsonify({"success": False, "error": "图层不存在"}), 404
    
    try:
        layer_info = local_layers_storage[layer_id]
        layer_dir = os.path.dirname(layer_info.get("file_path", ""))
        
        # 删除文件
        if layer_dir and os.path.exists(layer_dir):
            import shutil
            shutil.rmtree(layer_dir)
        
        # 从存储中移除
        del local_layers_storage[layer_id]
        
        return jsonify({"success": True, "message": "图层已删除"})
    
    except Exception as e:
        print(f"删除图层失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500

# ==================== 评价系统API ====================
from task_manager import task_manager
from landslide_module import run_landslide_evaluation
from debris_flow_module import run_debris_flow_evaluation
import tempfile
import shutil

UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

@app.route('/api/landslide/evaluate', methods=['POST'])
def landslide_evaluate():
    """滑坡易发性评价"""
    try:
        # 创建任务
        task_id = task_manager.create_task('landslide')
        
        # 保存上传的文件
        task_dir = os.path.join(UPLOAD_FOLDER, task_id)
        os.makedirs(task_dir, exist_ok=True)
        
        landslide_file = request.files.get('landslide_file')
        if not landslide_file:
            return jsonify({"success": False, "error": "缺少滑坡点栅格文件"}), 400
        
        landslide_path = os.path.join(task_dir, 'landslide.tif')
        landslide_file.save(landslide_path)
        
        # 保存因子文件
        factor_paths = {}
        for key in request.files:
            if key.startswith('factor_'):
                factor_name = key.replace('factor_', '')
                factor_file = request.files[key]
                factor_path = os.path.join(task_dir, f'{factor_name}.tif')
                factor_file.save(factor_path)
                factor_paths[factor_name] = factor_path
        
        # 获取参数
        buffer_distance = int(request.form.get('buffer_distance', 1000))
        num_classes = int(request.form.get('num_classes', 5))
        model_type = request.form.get('model_type', 'FR-SVM')
        
        # 定义进度回调
        def progress_callback(progress, message):
            task_manager.update_task(task_id, progress=progress, message=message)
        
        # 提交任务
        output_dir = os.path.join(task_dir, 'output')
        task_manager.submit_task(
            task_id,
            run_landslide_evaluation,
            landslide_path,
            factor_paths,
            output_dir,
            buffer_distance,
            num_classes,
            model_type,
            progress_callback
        )
        
        return jsonify({"success": True, "task_id": task_id}), 200
    
    except Exception as e:
        print(f"滑坡评价任务提交失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/debris-flow/evaluate', methods=['POST'])
def debris_flow_evaluate():
    """泥石流风险评价"""
    try:
        # 创建任务
        task_id = task_manager.create_task('debris_flow')
        
        # 保存上传的边界文件（如果有）
        boundary_file_path = None
        if 'boundary_file' in request.files:
            boundary_file = request.files['boundary_file']
            if boundary_file.filename:
                task_dir = os.path.join(UPLOAD_FOLDER, task_id)
                os.makedirs(task_dir, exist_ok=True)

                # 如果是zip文件，解压
                if boundary_file.filename.endswith('.zip'):
                    zip_path = os.path.join(task_dir, 'boundary.zip')
                    boundary_file.save(zip_path)

                    # 解压zip文件
                    import zipfile
                    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                        zip_ref.extractall(task_dir)

                    # 查找.shp文件
                    for file in os.listdir(task_dir):
                        if file.endswith('.shp'):
                            boundary_file_path = os.path.join(task_dir, file)
                            break
                elif boundary_file.filename.endswith('.shp'):
                    boundary_file_path = os.path.join(task_dir, 'boundary.shp')
                    boundary_file.save(boundary_file_path)

        # 获取参数
        grid_size = int(request.form.get('grid_size', 100))
        sensitivity_levels = json.loads(request.form.get('sensitivity_levels', '[1.0, 1.3, 1.6]'))
        thresholds = json.loads(request.form.get('thresholds', '[0.022, 0.075, 0.155, 0.306]'))

        # 定义进度回调
        def progress_callback(progress, message):
            task_manager.update_task(task_id, progress=progress, message=message)

        # 提交任务
        task_manager.submit_task(
            task_id,
            run_debris_flow_evaluation,
            boundary_file_path,
            grid_size,
            sensitivity_levels,
            thresholds,
            progress_callback
        )

        return jsonify({"success": True, "task_id": task_id}), 200

    except Exception as e:
        print(f"泥石流评价任务提交失败: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/task/status/<task_id>', methods=['GET'])
def get_task_status(task_id):
    """查询任务状态"""
    task = task_manager.get_task(task_id)
    if not task:
        return jsonify({"success": False, "error": "任务不存在"}), 404
    
    return jsonify({
        "success": True,
        "status": task['status'],
        "progress": task['progress'],
        "message": task['message']
    })

@app.route('/api/task/result/<task_id>', methods=['GET'])
def get_task_result(task_id):
    """获取任务结果"""
    task = task_manager.get_task(task_id)
    if not task:
        return jsonify({"success": False, "error": "任务不存在"}), 404
    
    if task['status'] != 'completed':
        return jsonify({"success": False, "error": "任务未完成"}), 400
    
    result = task_manager.get_result(task_id)
    if not result:
        return jsonify({"success": False, "error": "结果不存在"}), 404
    
    return jsonify({"success": True, "result": result})

# ==================== 数据库 CRUD API ====================

@app.route('/api/data/yxraster', methods=['POST'])
def create_yxraster():
    """创建新的 yxraster 记录"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "error": "缺少请求数据"}), 400
        
        # 验证必需字段
        if 'geom' not in data or 'yfx' not in data:
            return jsonify({"success": False, "error": "缺少必需字段: geom 和 yfx"}), 400
        
        yfx_value = int(data['yfx'])
        if not (0 <= yfx_value <= 4):
            return jsonify({"success": False, "error": "yfx 值必须在 0-4 范围内"}), 400
        
        conn = get_db_connection()
        if not conn:
            return jsonify({"success": False, "error": "无法连接到数据库"}), 500
        
        try:
            cur = conn.cursor()
            # 插入新记录并返回 ID
            query = """
                INSERT INTO yxraster (geom, yfx)
                VALUES (ST_SetSRID(ST_GeomFromGeoJSON(%s), 4326), %s)
                RETURNING id;
            """
            cur.execute(query, (json.dumps(data['geom']), yfx_value))
            new_id = cur.fetchone()[0]
            conn.commit()
            
            return jsonify({
                "success": True,
                "message": "记录创建成功",
                "id": new_id
            }), 201
        
        except psycopg2.Error as e:
            conn.rollback()
            print(f"创建记录失败: {e}")
            return jsonify({"success": False, "error": f"数据库错误: {e}"}), 500
        finally:
            cur.close()
            conn.close()
    
    except Exception as e:
        print(f"创建记录失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/data/yxraster/<int:record_id>', methods=['GET'])
def get_yxraster(record_id):
    """获取单条 yxraster 记录"""
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "error": "无法连接到数据库"}), 500
    
    try:
        cur = conn.cursor()
        query = """
            SELECT 
                id,
                ST_AsGeoJSON(ST_Transform(ST_SetSRID(geom, 4326), 4326))::json AS geometry,
                yfx,
                CASE
                    WHEN yfx = 0 THEN 'very_low'
                    WHEN yfx = 1 THEN 'low'
                    WHEN yfx = 2 THEN 'medium'
                    WHEN yfx = 3 THEN 'high'
                    WHEN yfx = 4 THEN 'very_high'
                    ELSE 'unknown'
                END AS level
            FROM yxraster
            WHERE id = %s;
        """
        cur.execute(query, (record_id,))
        row = cur.fetchone()
        
        if not row:
            return jsonify({"success": False, "error": "记录不存在"}), 404
        
        record = {
            "id": row[0],
            "geometry": row[1],
            "yfx": row[2],
            "level": row[3]
        }
        
        return jsonify({"success": True, "data": record})
    
    except psycopg2.Error as e:
        print(f"查询记录失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500
    finally:
        cur.close()
        conn.close()

@app.route('/api/data/yxraster/<int:record_id>', methods=['PUT'])
def update_yxraster(record_id):
    """更新 yxraster 记录"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "error": "缺少请求数据"}), 400
        
        conn = get_db_connection()
        if not conn:
            return jsonify({"success": False, "error": "无法连接到数据库"}), 500
        
        try:
            cur = conn.cursor()
            
            # 检查记录是否存在
            cur.execute("SELECT id FROM yxraster WHERE id = %s", (record_id,))
            if not cur.fetchone():
                return jsonify({"success": False, "error": "记录不存在"}), 404
            
            # 构建更新查询
            update_fields = []
            params = []
            
            if 'geom' in data:
                update_fields.append("geom = ST_SetSRID(ST_GeomFromGeoJSON(%s), 4326)")
                params.append(json.dumps(data['geom']))
            
            if 'yfx' in data:
                yfx_value = int(data['yfx'])
                if not (0 <= yfx_value <= 4):
                    return jsonify({"success": False, "error": "yfx 值必须在 0-4 范围内"}), 400
                update_fields.append("yfx = %s")
                params.append(yfx_value)
            
            if not update_fields:
                return jsonify({"success": False, "error": "没有要更新的字段"}), 400
            
            params.append(record_id)
            query = f"UPDATE yxraster SET {', '.join(update_fields)} WHERE id = %s"
            cur.execute(query, params)
            conn.commit()
            
            return jsonify({
                "success": True,
                "message": "记录更新成功"
            })
        
        except psycopg2.Error as e:
            conn.rollback()
            print(f"更新记录失败: {e}")
            return jsonify({"success": False, "error": f"数据库错误: {e}"}), 500
        finally:
            cur.close()
            conn.close()
    
    except Exception as e:
        print(f"更新记录失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/data/yxraster/<int:record_id>', methods=['DELETE'])
def delete_yxraster(record_id):
    """删除 yxraster 记录"""
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "error": "无法连接到数据库"}), 500
    
    try:
        cur = conn.cursor()
        
        # 检查记录是否存在
        cur.execute("SELECT id FROM yxraster WHERE id = %s", (record_id,))
        if not cur.fetchone():
            return jsonify({"success": False, "error": "记录不存在"}), 404
        
        # 删除记录
        cur.execute("DELETE FROM yxraster WHERE id = %s", (record_id,))
        conn.commit()
        
        return jsonify({
            "success": True,
            "message": "记录删除成功"
        })
    
    except psycopg2.Error as e:
        conn.rollback()
        print(f"删除记录失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500
    finally:
        cur.close()
        conn.close()

# ==================== 属性表 API ====================

@app.route('/api/attributes/<layer_id>', methods=['GET'])
def get_layer_attributes(layer_id):
    """获取图层的属性数据"""
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "error": "无法连接到数据库"}), 500
    
    try:
        cur = conn.cursor()
        
        # 根据 layer_id 确定表名
        if layer_id == 'susceptibility':
            query = """
                SELECT 
                    id,
                    yfx,
                    name,
                    CASE
                        WHEN yfx = 0 THEN 'very_low'
                        WHEN yfx = 1 THEN 'low'
                        WHEN yfx = 2 THEN 'medium'
                        WHEN yfx = 3 THEN 'high'
                        WHEN yfx = 4 THEN 'very_high'
                        ELSE 'unknown'
                    END AS level
                FROM yxraster
                ORDER BY id;
            """
            cur.execute(query)
            rows = cur.fetchall()
            
            attributes = []
            for row in rows:
                attributes.append({
                    "id": row[0],
                    "yfx": row[1],
                    "name": row[2],
                    "level": row[3]
                })
            
            return jsonify({
                "success": True,
                "data": attributes,
                "total": len(attributes)
            })
        else:
            return jsonify({"success": False, "error": "不支持的图层类型"}), 400
    
    except psycopg2.Error as e:
        print(f"查询属性数据失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500
    finally:
        cur.close()
        conn.close()

@app.route('/api/attributes/<layer_id>/<int:feature_id>', methods=['PUT'])
def update_layer_attribute(layer_id, feature_id):
    """更新图层要素的属性"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "error": "缺少请求数据"}), 400
        
        conn = get_db_connection()
        if not conn:
            return jsonify({"success": False, "error": "无法连接到数据库"}), 500
        
        try:
            cur = conn.cursor()
            
            if layer_id == 'susceptibility':
                # 检查记录是否存在
                cur.execute("SELECT id FROM yxraster WHERE id = %s", (feature_id,))
                if not cur.fetchone():
                    return jsonify({"success": False, "error": "记录不存在"}), 404
                
                # 构建更新查询
                update_fields = []
                params = []
                
                if 'yfx' in data:
                    yfx_value = int(data['yfx'])
                    if not (0 <= yfx_value <= 4):
                        return jsonify({"success": False, "error": "yfx 值必须在 0-4 范围内"}), 400
                    update_fields.append("yfx = %s")
                    params.append(yfx_value)
                
                if 'name' in data:
                    update_fields.append("name = %s")
                    params.append(data['name'])
                
                if not update_fields:
                    return jsonify({"success": False, "error": "没有要更新的字段"}), 400
                
                params.append(feature_id)
                query = f"UPDATE yxraster SET {', '.join(update_fields)} WHERE id = %s"
                cur.execute(query, params)
                conn.commit()
                
                return jsonify({
                    "success": True,
                    "message": "属性更新成功"
                })
            else:
                return jsonify({"success": False, "error": "不支持的图层类型"}), 400
        
        except psycopg2.Error as e:
            conn.rollback()
            print(f"更新属性失败: {e}")
            return jsonify({"success": False, "error": f"数据库错误: {e}"}), 500
        finally:
            cur.close()
            conn.close()
    
    except Exception as e:
        print(f"更新属性失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/attributes/<layer_id>/<int:feature_id>', methods=['DELETE'])
def delete_layer_attribute(layer_id, feature_id):
    """删除图层要素"""
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "error": "无法连接到数据库"}), 500
    
    try:
        cur = conn.cursor()
        
        if layer_id == 'susceptibility':
            # 检查记录是否存在
            cur.execute("SELECT id FROM yxraster WHERE id = %s", (feature_id,))
            if not cur.fetchone():
                return jsonify({"success": False, "error": "记录不存在"}), 404
            
            # 删除记录
            cur.execute("DELETE FROM yxraster WHERE id = %s", (feature_id,))
            conn.commit()
            
            return jsonify({
                "success": True,
                "message": "记录删除成功"
            })
        else:
            return jsonify({"success": False, "error": "不支持的图层类型"}), 400
    
    except psycopg2.Error as e:
        conn.rollback()
        print(f"删除记录失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500
    finally:
        cur.close()
        conn.close()

@app.route('/api/attributes/<layer_id>', methods=['POST'])
def add_layer_attribute(layer_id):
    """添加图层要素"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "error": "缺少请求数据"}), 400
        
        conn = get_db_connection()
        if not conn:
            return jsonify({"success": False, "error": "无法连接到数据库"}), 500
        
        try:
            cur = conn.cursor()
            
            if layer_id == 'susceptibility':
                # 验证必需字段
                yfx_value = int(data.get('yfx', 0))
                if not (0 <= yfx_value <= 4):
                    return jsonify({"success": False, "error": "yfx 值必须在 0-4 范围内"}), 400
                
                name_value = data.get('name', '新记录')
                
                # 如果有几何数据则使用，否则创建一个默认点
                if 'geom' in data and data['geom']:
                    query = """
                        INSERT INTO yxraster (geom, yfx, name)
                        VALUES (ST_SetSRID(ST_GeomFromGeoJSON(%s), 4326), %s, %s)
                        RETURNING id;
                    """
                    cur.execute(query, (json.dumps(data['geom']), yfx_value, name_value))
                else:
                    # 创建一个默认的空几何（点）
                    query = """
                        INSERT INTO yxraster (geom, yfx, name)
                        VALUES (ST_SetSRID(ST_MakePoint(0, 0), 4326), %s, %s)
                        RETURNING id;
                    """
                    cur.execute(query, (yfx_value, name_value))
                
                new_id = cur.fetchone()[0]
                conn.commit()
                
                return jsonify({
                    "success": True,
                    "message": "记录添加成功",
                    "id": new_id
                }), 201
            else:
                return jsonify({"success": False, "error": "不支持的图层类型"}), 400
        
        except psycopg2.Error as e:
            conn.rollback()
            print(f"添加记录失败: {e}")
            return jsonify({"success": False, "error": f"数据库错误: {e}"}), 500
        finally:
            cur.close()
            conn.close()
    
    except Exception as e:
        print(f"添加记录失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500

# ==================== 工作报告管理 API ====================
from datetime import datetime

# 内存存储报告数据（生产环境应使用数据库）
reports_storage = [
    {
        "id": 1,
        "序号": 1,
        "发布时间": "2025-12-01 08:00:00",
        "结束时间": "2025-12-01 18:00:00",
        "类别": "滑坡",
        "预警级别": "橙色",
        "影响范围": "XX县XX镇",
        "发布作者": "adminqyy",
        "地图数据": None
    },
    {
        "id": 2,
        "序号": 2,
        "发布时间": "2025-12-05 10:30:00",
        "结束时间": "2025-12-05 20:00:00",
        "类别": "泥石流",
        "预警级别": "红色",
        "影响范围": "YY县YY镇",
        "发布作者": "adminqyy",
        "地图数据": None
    },
    {
        "id": 3,
        "序号": 3,
        "发布时间": "2025-12-10 14:00:00",
        "结束时间": None,
        "类别": "崩塌",
        "预警级别": "黄色",
        "影响范围": "ZZ县ZZ镇",
        "发布作者": "adminqyy",
        "地图数据": None
    }
]
next_report_id = 4

def calculate_duration(start_time, end_time):
    """计算持续时间"""
    if not start_time or not end_time:
        return "-"
    try:
        start = datetime.strptime(start_time, "%Y-%m-%d %H:%M:%S")
        end = datetime.strptime(end_time, "%Y-%m-%d %H:%M:%S")
        diff = end - start
        hours = int(diff.total_seconds() // 3600)
        minutes = int((diff.total_seconds() % 3600) // 60)
        if hours > 24:
            days = hours // 24
            remaining_hours = hours % 24
            return f"{days}天{remaining_hours}小时"
        return f"{hours}小时{minutes}分钟"
    except:
        return "-"

@app.route('/api/reports', methods=['GET'])
def get_reports():
    """获取报告列表，支持筛选"""
    try:
        # 获取筛选参数
        start_time = request.args.get('start_time')
        end_time = request.args.get('end_time')
        category = request.args.get('category')
        level = request.args.get('level')
        
        filtered_reports = reports_storage.copy()
        
        # 按时间范围筛选
        if start_time:
            filtered_reports = [r for r in filtered_reports 
                              if r.get('发布时间') and r['发布时间'] >= start_time]
        if end_time:
            filtered_reports = [r for r in filtered_reports 
                              if r.get('发布时间') and r['发布时间'] <= end_time]
        
        # 按类别筛选
        if category:
            filtered_reports = [r for r in filtered_reports if r.get('类别') == category]
        
        # 按预警级别筛选
        if level:
            filtered_reports = [r for r in filtered_reports if r.get('预警级别') == level]
        
        # 添加持续时间字段
        result = []
        for report in filtered_reports:
            report_copy = report.copy()
            report_copy['持续时间'] = calculate_duration(
                report.get('发布时间'), 
                report.get('结束时间')
            )
            result.append(report_copy)
        
        return jsonify({
            "success": True,
            "data": result,
            "total": len(result)
        })
    except Exception as e:
        print(f"获取报告列表失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/reports/<int:report_id>', methods=['GET'])
def get_report(report_id):
    """获取单个报告详情"""
    try:
        report = next((r for r in reports_storage if r['id'] == report_id), None)
        if not report:
            return jsonify({"success": False, "error": "报告不存在"}), 404
        
        report_copy = report.copy()
        report_copy['持续时间'] = calculate_duration(
            report.get('发布时间'), 
            report.get('结束时间')
        )
        
        return jsonify({
            "success": True,
            "data": report_copy
        })
    except Exception as e:
        print(f"获取报告详情失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/reports', methods=['POST'])
def create_report():
    """创建新报告"""
    global next_report_id
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "error": "缺少请求数据"}), 400
        
        # 验证必需字段
        required_fields = ['类别', '预警级别', '影响范围', '发布作者']
        for field in required_fields:
            if field not in data:
                return jsonify({"success": False, "error": f"缺少必需字段: {field}"}), 400
        
        new_report = {
            "id": next_report_id,
            "序号": next_report_id,
            "发布时间": data.get('发布时间', datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
            "结束时间": data.get('结束时间'),
            "类别": data['类别'],
            "预警级别": data['预警级别'],
            "影响范围": data['影响范围'],
            "发布作者": data['发布作者'],
            "地图数据": data.get('地图数据')
        }
        
        reports_storage.append(new_report)
        next_report_id += 1
        
        return jsonify({
            "success": True,
            "message": "报告创建成功",
            "data": new_report
        }), 201
    except Exception as e:
        print(f"创建报告失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/reports/<int:report_id>', methods=['PUT'])
def update_report(report_id):
    """更新报告"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "error": "缺少请求数据"}), 400
        
        report = next((r for r in reports_storage if r['id'] == report_id), None)
        if not report:
            return jsonify({"success": False, "error": "报告不存在"}), 404
        
        # 更新允许修改的字段
        updatable_fields = ['发布时间', '结束时间', '类别', '预警级别', '影响范围', '发布作者', '地图数据']
        for field in updatable_fields:
            if field in data:
                report[field] = data[field]
        
        return jsonify({
            "success": True,
            "message": "报告更新成功"
        })
    except Exception as e:
        print(f"更新报告失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/reports/<int:report_id>', methods=['DELETE'])
def delete_report(report_id):
    """删除报告"""
    global reports_storage
    try:
        report = next((r for r in reports_storage if r['id'] == report_id), None)
        if not report:
            return jsonify({"success": False, "error": "报告不存在"}), 404
        
        reports_storage = [r for r in reports_storage if r['id'] != report_id]
        
        return jsonify({
            "success": True,
            "message": "报告删除成功"
        })
    except Exception as e:
        print(f"删除报告失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500

# SPA 回退路由 - 必须放在最后
@app.route('/<path:path>')
def catch_all(path):
    """捕获所有非 API 路由，返回 Vue.js 应用以支持前端路由"""
    # 如果路径以 api/ 开头，返回 404
    if path.startswith('api/'):
        return jsonify({"error": "API endpoint not found"}), 404
    # 否则返回 Vue.js 应用
    return send_from_directory('frontend/dist', 'index.html')

if __name__ == '__main__':
    print("地质灾害评价系统已启动")
    app.run(debug=False, host='0.0.0.0', port=5000)


