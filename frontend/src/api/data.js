import axios from 'axios'

const api = axios.create({
    baseURL: '/api',
    timeout: 30000,
})

// 请求拦截器
api.interceptors.request.use(
    (config) => {
        return config
    },
    (error) => {
        return Promise.reject(error)
    }
)

// 响应拦截器
api.interceptors.response.use(
    (response) => {
        // 如果响应数据是字符串，尝试解析为 JSON
        let data = response.data
        if (typeof data === 'string') {
            try {
                // 先替换 JSON 中的特殊值（-Infinity, Infinity, NaN）为 null
                const sanitizedData = data
                    .replace(/:\s*-Infinity/g, ': null')
                    .replace(/:\s*Infinity/g, ': null')
                    .replace(/:\s*NaN/g, ': null')
                data = JSON.parse(sanitizedData)
            } catch (e) {
                console.warn('响应数据不是有效的 JSON:', e)
            }
        }
        return data
    },
    (error) => {
        console.error('API Error:', error)
        return Promise.reject(error)
    }
)

// 加载易发性数据（GeoJSON 格式）
export const loadSusceptibilityData = () => {
    return api.get('/db/susceptibility')
}

// 加载易发性数据（栅格 TIF 格式，用于 3D 显示）
export const loadSusceptibilityRaster = () => {
    return api.get('/db/susceptibility/raster')
}

// 加载矢量数据
export const loadVectorData = (schema, table, geomColumn) => {
    return api.get('/postgis/vector', {
        params: { schema, table, geom_column: geomColumn },
    })
}

// 获取PostGIS表列表
export const getPostGISTables = () => {
    return api.get('/postgis/tables')
}

// 上传GeoJSON
export const uploadGeoJSON = (file) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post('/geojson/upload', formData, {
        headers: {
            'Content-Type': 'multipart/form-data',
        },
    })
}

// 预览GeoJSON
export const previewGeoJSON = (file) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post('/geojson/preview', formData, {
        headers: {
            'Content-Type': 'multipart/form-data',
        },
    })
}

// 获取统计数据
export const getStatistics = () => {
    return api.get('/statistics')
}

// ==================== yxraster 表 CRUD API ====================

// 创建 yxraster 记录
export const createYxraster = (data) => {
    return api.post('/data/yxraster', data)
}

// 获取单条 yxraster 记录
export const getYxraster = (id) => {
    return api.get(`/data/yxraster/${id}`)
}

// 更新 yxraster 记录
export const updateYxraster = (id, data) => {
    return api.put(`/data/yxraster/${id}`, data)
}

// 删除 yxraster 记录
export const deleteYxraster = (id) => {
    return api.delete(`/data/yxraster/${id}`)
}

// ==================== 属性表 API ====================

// 获取图层属性数据
export const getLayerAttributes = (layerId) => {
    return api.get(`/attributes/${layerId}`)
}

// 更新图层要素属性
export const updateLayerAttribute = (layerId, featureId, data) => {
    return api.put(`/attributes/${layerId}/${featureId}`, data)
}

// 删除图层要素
export const deleteLayerAttribute = (layerId, featureId) => {
    return api.delete(`/attributes/${layerId}/${featureId}`)
}

// 添加图层要素
export const addLayerAttribute = (layerId, data) => {
    return api.post(`/attributes/${layerId}`, data)
}

// ==================== 本地文件上传 API ====================

// 上传本地 TIF 栅格文件
export const uploadLocalTIF = (file, options = {}) => {
    const formData = new FormData()
    formData.append('file', file)
    if (options.layerName) {
        formData.append('layer_name', options.layerName)
    }
    if (options.colorRamp) {
        formData.append('color_ramp', options.colorRamp)
    }
    return api.post('/local/upload/tif', formData, {
        headers: {
            'Content-Type': 'multipart/form-data',
        },
        timeout: 180000, // 3 min timeout for large files
    })
}

// 上传本地 SHP 矢量文件（需要上传 .shp, .shx, .dbf, .prj 等文件）
export const uploadLocalSHP = (files, options = {}) => {
    const formData = new FormData()
    // files 应该是包含 .shp, .shx, .dbf 等文件的数组
    files.forEach(file => {
        formData.append('files', file)
    })
    if (options.layerName) {
        formData.append('layer_name', options.layerName)
    }
    return api.post('/local/upload/shp', formData, {
        headers: {
            'Content-Type': 'multipart/form-data',
        },
        timeout: 180000, // 3 min timeout for large files
    })
}

// 预览本地 TIF 文件（获取元信息）
export const previewLocalTIF = (file) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post('/local/preview/tif', formData, {
        headers: {
            'Content-Type': 'multipart/form-data',
        },
    })
}

// 预览本地 SHP 文件（获取元信息）
export const previewLocalSHP = (files) => {
    const formData = new FormData()
    files.forEach(file => {
        formData.append('files', file)
    })
    return api.post('/local/preview/shp', formData, {
        headers: {
            'Content-Type': 'multipart/form-data',
        },
    })
}

// 获取已加载的本地数据列表
export const getLocalLayers = () => {
    return api.get('/local/layers')
}

// 删除本地加载的图层
export const deleteLocalLayer = (layerId) => {
    return api.delete(`/local/layers/${layerId}`)
}

export default api

