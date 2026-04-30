import psycopg2
from config import DB_CONFIG

# 测试数据库连接和查询
try:
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    
    # 检查 yxraster 表结构
    print("=== 检查 yxraster 表结构 ===")
    cur.execute("""
        SELECT column_name, data_type, character_maximum_length
        FROM information_schema.columns 
        WHERE table_name = 'yxraster'
        ORDER BY ordinal_position;
    """)
    print("字段列表:")
    for row in cur.fetchall():
        col_name, data_type, max_len = row
        if max_len:
            print(f"  - {col_name}: {data_type}({max_len})")
        else:
            print(f"  - {col_name}: {data_type}")
    
    # 检查表中是否有数据
    print("\n=== 检查记录数 ===")
    cur.execute("SELECT COUNT(*) FROM yxraster")
    count = cur.fetchone()[0]
    print(f"总记录数: {count}")
    
    # 尝试执行易发性数据查询
    if count > 0:
        print("\n=== 测试易发性数据查询 ===")
        try:
            query = """SELECT row_to_json(fc) FROM (
                SELECT 'FeatureCollection' As type, array_to_json(array_agg(f)) As features FROM (
                    SELECT 'Feature' As type
                        , ST_AsGeoJSON(ST_Transform(ST_SetSRID(s.geom, 4326), 4326))::json As geometry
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
                    LIMIT 5
                ) As f
            ) As fc;"""
            cur.execute(query)
            result = cur.fetchone()
            if result:
                print("查询成功!")
                import json
                data = result[0]
                if data and 'features' in data:
                    print(f"返回了 {len(data['features'])} 个特征")
                else:
                    print("返回空数据")
            else:
                print("查询返回 None")
        except Exception as e:
            print(f"查询失败: {e}")
            import traceback
            traceback.print_exc()
    
    cur.close()
    conn.close()
    print("\n测试完成！")
    
except Exception as e:
    print(f"错误: {e}")
    import traceback
    traceback.print_exc()
