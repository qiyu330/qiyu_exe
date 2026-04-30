import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { loadSusceptibilityData, loadSusceptibilityRaster, loadVectorData, uploadGeoJSON, uploadLocalTIF, uploadLocalSHP, deleteLocalLayer } from '@/api/data'
import { useMapStore } from './map'

export const useDataStore = defineStore('data', () => {
    const mapStore = useMapStore()
    const layers = ref([])
    const statistics = ref({
        total: 0,
        by_level: {
            very_low: 0,
            low: 0,
            medium: 0,
            high: 0,
            very_high: 0,
        },
        average_value: 0,
    })
    const loading = ref(false)

    // 添加图层
    const addLayer = (layerData) => {
        console.log('addLayer 被调用，layerData:', layerData)
        const existingIndex = layers.value.findIndex((l) => l.id === layerData.id)
        if (existingIndex >= 0) {
            layers.value[existingIndex] = { ...layerData, visible: true, fitBounds: true }
            console.log('更新已存在的图层:', layerData.id)
        } else {
            layers.value.push({ ...layerData, visible: true, fitBounds: true })
            console.log('添加新图层:', layerData.id, '当前图层总数:', layers.value.length)
        }
    }

    // 移除图层
    const removeLayer = (layerId) => {
        const index = layers.value.findIndex((l) => l.id === layerId)
        if (index >= 0) {
            layers.value.splice(index, 1)
        }
    }

    // 切换图层可见性
    const toggleLayerVisibility = (layerId) => {
        const layerIndex = layers.value.findIndex((l) => l.id === layerId)
        if (layerIndex >= 0) {
            const layer = layers.value[layerIndex]
            const newVisibility = !layer.visible
            
            console.log(`图层 ${layer.name} (类型: ${layer.type}) 可见性切换:`, layer.visible, '->', newVisibility)
            
            // 对于TIF图层，隐藏时直接移除imageryLayer
            if (layer.type === 'tiff' && layer.imageryLayer && !newVisibility) {
                // 隐藏时移除imageryLayer
                if (window.cesiumViewer && !layer.imageryLayer.isDestroyed()) {
                    console.log(`移除TIF图层 ${layer.name} 的 imageryLayer`)
                    window.cesiumViewer.imageryLayers.remove(layer.imageryLayer, true)
                }
                // 清除引用
                const updatedLayer = {
                    ...layer,
                    visible: newVisibility,
                    imageryLayer: null // 清除引用
                }
                layers.value[layerIndex] = updatedLayer
            } else {
                // 其他情况，保留imageryLayer引用
                const updatedLayer = {
                    ...layer,
                    visible: newVisibility,
                    imageryLayer: layer.imageryLayer
                }
                layers.value[layerIndex] = updatedLayer
            }
            
            // 使用 nextTick 延迟更新统计信息，避免递归更新
            import('vue').then(({ nextTick }) => {
                nextTick(() => {
                    updateStatistics()
                })
            })
        }
    }

    // 加载易发性数据（优先使用栅格方式，保留3D效果）
    const loadSusceptibility = async () => {
        loading.value = true
        try {
            // 优先尝试加载栅格数据
            try {
                const rasterResponse = await loadSusceptibilityRaster()
                console.log('栅格数据响应:', {
                    success: rasterResponse.success,
                    hasTifData: !!rasterResponse.tif_data,
                    hasGeojsonData: !!rasterResponse.geojson_data,
                    geojsonFeatures: rasterResponse.geojson_data?.features?.length || 0
                })
                
                if (rasterResponse.success && rasterResponse.tif_data) {
                    // 使用 GeoTIFF 方式加载
                    if (window.cesiumViewer && window.Cesium) {
                        const { loadLandslideTiff } = await import('@/utils/geoTiffLoader')
                        const layerInfo = await loadLandslideTiff(
                            window.cesiumViewer,
                            window.Cesium,
                            rasterResponse.tif_data,
                            { flyTo: true, duration: 2.5 }
                        )
                        
                        // 添加图层并保存 GeoJSON 数据
                        addLayer({
                            id: 'susceptibility',
                            name: '易发性评价数据',
                            type: 'tiff',
                            imageryLayer: layerInfo.imageryLayer,
                            bounds: rasterResponse.bounds,
                            style: 'landslide',
                            visible: true,
                            // 保存TIF数据用于重新加载
                            tifData: rasterResponse.tif_data,
                            // 保存GeoJSON数据用于属性表和统计
                            data: rasterResponse.geojson_data || { type: 'FeatureCollection', features: [] }
                        })
                        
                        // 使用 nextTick 确保图层数据已保存后再更新统计
                        const { nextTick } = await import('vue')
                        await nextTick()
                        
                        // 使用 GeoJSON 数据更新统计信息
                        if (rasterResponse.geojson_data && rasterResponse.geojson_data.features) {
                            updateStatistics(rasterResponse.geojson_data)
                            console.log('易发性数据已加载为 GeoTIFF 影像图层（保留3D效果），统计信息已更新')
                        } else {
                            console.warn('未获取到 GeoJSON 数据，无法更新统计信息')
                        }
                        
                        return true
                    }
                }
            } catch (rasterError) {
                console.warn('栅格加载失败，降级到 GeoJSON:', rasterError)
            }
            
            // 降级到 GeoJSON 方式
            const response = await loadSusceptibilityData()
            if (response.success) {
                addLayer({
                    id: 'susceptibility',
                    name: '易发性评价数据',
                    type: 'geojson',
                    data: response.data,
                    style: 'landslide'
                })
                
                // 使用 nextTick 确保图层数据已保存后再更新统计
                const { nextTick } = await import('vue')
                await nextTick()
                updateStatistics(response.data)
                return true
            }
            return false
        } catch (error) {
            console.error('加载易发性数据失败:', error)
            return false
        } finally {
            loading.value = false
        }
    }

    // 加载矢量数据
    const loadVector = async (schema, table, geomColumn) => {
        loading.value = true
        try {
            const response = await loadVectorData(schema, table, geomColumn)
            if (response.success) {
                addLayer({
                    id: `vector_${table}`,
                    name: `矢量数据: ${table}`,
                    type: 'geojson',
                    data: response.data,
                })
                
                // 如果是相关图层，更新统计信息
                const { nextTick } = await import('vue')
                await nextTick()
                updateStatistics()
                
                return true
            }
            return false
        } catch (error) {
            console.error('加载矢量数据失败:', error)
            return false
        } finally {
            loading.value = false
        }
    }

    // 上传GeoJSON
    const uploadGeoJSONFile = async (file) => {
        loading.value = true
        try {
            const response = await uploadGeoJSON(file)
            if (response.success) {
                // 重新加载易发性数据
                await loadSusceptibility()
                return true
            }
            return false
        } catch (error) {
            console.error('上传GeoJSON失败:', error)
            return false
        } finally {
            loading.value = false
        }
    }

    // 上传本地 TIF 栅格文件
    const uploadLocalTIFFile = async (file, options = {}) => {
        loading.value = true
        try {
            const response = await uploadLocalTIF(file, options)
            console.log('TIF上传响应:', response)
            console.log('response 类型:', typeof response)
            console.log('response 的所有键:', Object.keys(response || {}))
            console.log('response.success:', response?.success)
            console.log('当前图层数量(添加前):', layers.value.length)
            
            // 检查 success 字段，兼容不同的返回格式
            const isSuccess = response?.success === true || response?.success === 'true'
            console.log('isSuccess:', isSuccess)
            
            if (isSuccess) {
                // 添加到图层列表，包含 tif_data 用于渲染
                const layerData = {
                    id: response.layer_id,
                    name: response.layer_name,
                    type: 'raster',
                    dataType: 'local',
                    data: response.data,
                    bounds: response.bounds,
                    metadata: response.metadata,
                    tifData: response.tif_data,  // 保存 base64 TIF 数据用于渲染
                    fitBounds: true
                }
                console.log('准备添加图层:', layerData)
                addLayer(layerData)
                console.log('当前图层数量(添加后):', layers.value.length)
                console.log('当前所有图层:', layers.value.map(l => ({ id: l.id, name: l.name })))
                
                return { success: true, layerId: response.layer_id, data: response }
            }
            console.log('上传失败，response.success 为:', response?.success)
            return { success: false, error: response?.error || '上传失败' }
        } catch (error) {
            console.error('上传TIF文件失败:', error)
            return { success: false, error: error.message || '上传失败' }
        } finally {
            loading.value = false
        }
    }

    // 上传本地 SHP 矢量文件
    const uploadLocalSHPFiles = async (files, options = {}) => {
        loading.value = true
        try {
            const response = await uploadLocalSHP(files, options)
            console.log('SHP上传响应:', response)
            console.log('SHP response.data:', response?.data)
            console.log('SHP response.data.features:', response?.data?.features?.length)
            
            if (response.success) {
                // 添加到图层列表
                const layerData = {
                    id: response.layer_id,
                    name: response.layer_name,
                    type: 'vector',
                    dataType: 'local',
                    data: response.data,
                    bounds: response.bounds,
                    metadata: response.metadata,
                    fitBounds: true
                }
                console.log('准备添加矢量图层:', layerData)
                console.log('矢量图层要素数:', layerData.data?.features?.length || 0)
                
                addLayer(layerData)
                
                // 更新统计信息
                const { nextTick } = await import('vue')
                await nextTick()
                updateStatistics()
                
                return { success: true, layerId: response.layer_id, data: response }
            }
            console.log('SHP上传失败，response.success 为:', response?.success)
            return { success: false, error: response.error || '上传失败' }
        } catch (error) {
            console.error('上传SHP文件失败:', error)
            return { success: false, error: error.message || '上传失败' }
        } finally {
            loading.value = false
        }
    }

    // 删除本地图层
    const deleteLocalLayerById = async (layerId) => {
        try {
            const response = await deleteLocalLayer(layerId)
            if (response.success) {
                removeLayer(layerId)
                return true
            }
            return false
        } catch (error) {
            console.error('删除本地图层失败:', error)
            return false
        }
    }

    // 更新统计信息（支持从所有图层计算）
    const updateStatistics = (geojsonData = null) => {
        console.log('updateStatistics 被调用，参数:', geojsonData ? 'geojsonData' : '从图层计算')
        
        // 如果没有传入数据，则从所有可见图层计算统计
        let allFeatures = []
        
        if (geojsonData && geojsonData.features) {
            allFeatures = geojsonData.features
            console.log('使用传入的 GeoJSON 数据，要素数量:', allFeatures.length)
        } else {
            // 创建图层的快照，避免在遍历过程中触发响应式更新
            const layersSnapshot = [...layers.value]
            console.log('从图层计算统计，当前图层数量:', layersSnapshot.length)
            
            // 从所有可见的滑坡/泥石流图层收集要素
            layersSnapshot.forEach(layer => {
                console.log('检查图层:', layer.name, '可见:', layer.visible, '有数据:', !!layer.data, '特征数量:', layer.data?.features?.length || 0)
                if (layer.visible && layer.data && layer.data.features) {
                    // 检查是否是滑坡或泥石流相关图层
                    const isRelevant = layer.style === 'landslide' || 
                                     layer.style === 'risk' || 
                                     layer.name?.includes('滑坡') || 
                                     layer.name?.includes('泥石流') ||
                                     layer.name?.includes('易发性') ||
                                     layer.name?.includes('风险评价')
                    if (isRelevant) {
                        console.log('  -> 图层相关，添加 ' + layer.data.features.length + ' 个要素')
                        allFeatures = allFeatures.concat(layer.data.features)
                    }
                }
            })
        }

        console.log('总要素数量:', allFeatures.length)
        statistics.value.total = allFeatures.length

        const levelCounts = {
            very_low: 0,
            low: 0,
            medium: 0,
            high: 0,
            very_high: 0,
        }

        let totalValue = 0
        allFeatures.forEach((feature) => {
            // 支持多种属性名称
            const level = feature.properties?.level || 
                         feature.properties?.risk_level || 
                         feature.properties?.susceptibility_level
            if (level && levelCounts.hasOwnProperty(level)) {
                levelCounts[level]++
            }
            const value = feature.properties?.value
            if (value !== undefined) {
                totalValue += value
            }
        })

        statistics.value.by_level = levelCounts
        statistics.value.average_value = allFeatures.length > 0 ? totalValue / allFeatures.length : 0
        
        console.log('统计信息已更新:', JSON.parse(JSON.stringify(statistics.value)))
    }

    // 计算GeoJSON数据的边界范围
    const calculateBounds = (geojsonData) => {
        if (!geojsonData || !geojsonData.features || geojsonData.features.length === 0) {
            return null
        }

        let minLng = Infinity
        let maxLng = -Infinity
        let minLat = Infinity
        let maxLat = -Infinity

        const processCoordinates = (coords) => {
            if (typeof coords[0] === 'number') {
                // Single coordinate [lng, lat]
                const lng = coords[0]
                const lat = coords[1]
                minLng = Math.min(minLng, lng)
                maxLng = Math.max(maxLng, lng)
                minLat = Math.min(minLat, lat)
                maxLat = Math.max(maxLat, lat)
            } else {
                // Array of coordinates
                coords.forEach(processCoordinates)
            }
        }

        geojsonData.features.forEach((feature) => {
            if (feature.geometry && feature.geometry.coordinates) {
                processCoordinates(feature.geometry.coordinates)
            }
        })

        if (minLng === Infinity) return null

        return {
            west: minLng,
            east: maxLng,
            south: minLat,
            north: maxLat
        }
    }

    // 缩放到指定图层
    const zoomToLayer = async (layerId) => {
        const layer = layers.value.find((l) => l.id === layerId)
        if (!layer) {
            console.warn('Layer not found:', layerId)
            return false
        }

        const viewer = mapStore.map
        if (!viewer || !viewer.scene) {
            console.warn('Cesium viewer not available')
            return false
        }

        try {
            // 优先使用图层的 bounds 属性
            let bounds = layer.bounds

            // 如果没有 bounds，尝试从 data 计算
            if (!bounds && layer.data) {
                bounds = calculateBounds(layer.data)
            }

            if (!bounds) {
                console.warn('Could not get bounds for layer:', layerId)
                return false
            }

            // Import Cesium dynamically to avoid SSR issues
            const Cesium = await import('cesium')

            // Create a rectangle from bounds
            const rectangle = Cesium.Rectangle.fromDegrees(
                bounds.west,
                bounds.south,
                bounds.east,
                bounds.north
            )

            // Fly to the rectangle
            viewer.camera.flyTo({
                destination: rectangle,
                duration: 1.5
            })

            return true
        } catch (error) {
            console.error('Failed to zoom to layer:', error)
            return false
        }
    }

    return {
        layers,
        statistics,
        loading,
        addLayer,
        removeLayer,
        toggleLayerVisibility,
        loadSusceptibility,
        loadVector,
        uploadGeoJSONFile,
        uploadLocalTIFFile,
        uploadLocalSHPFiles,
        deleteLocalLayerById,
        updateStatistics,
        calculateBounds,
        zoomToLayer,
    }
})

