/**
 * GeoTIFF 加载工具类
 * 用于在 Cesium 中加载和显示 GeoTIFF 栅格数据，保留3D效果
 */
import * as GeoTIFF from 'geotiff'

/**
 * 风险等级颜色映射（泥石流）- 极低风险透明
 */
export const DEBRIS_FLOW_COLOR_MAP = {
  0: [31, 136, 115, 0],      // very_low - 透明
  1: [46, 213, 115, 217],    // low - 浅绿色
  2: [255, 165, 2, 217],     // medium - 黄色
  3: [255, 71, 87, 217],     // high - 橙红色
  4: [214, 48, 49, 217],     // very_high - 深红色
  255: [0, 0, 0, 0]          // nodata - 透明
}

/**
 * 易发性等级颜色映射（滑坡）
 */
export const LANDSLIDE_COLOR_MAP = {
  1: [0, 184, 148, 217],     // very_low - 绿色
  2: [46, 213, 115, 217],    // low - 浅绿色
  3: [255, 165, 2, 217],     // medium - 黄色
  4: [255, 71, 87, 217],     // high - 橙红色
  5: [214, 48, 49, 217],     // very_high - 深红色
  255: [0, 0, 0, 0]          // nodata - 透明
}

/**
 * 生成连续值的颜色映射（viridis 风格）
 */
export function generateContinuousColorMap(minVal, maxVal, colorRamp = 'viridis') {
  const colorRamps = {
    viridis: [
      [68, 1, 84],      // 深紫色
      [72, 40, 120],    // 紫色
      [62, 74, 137],    // 蓝紫色
      [49, 104, 142],   // 蓝色
      [38, 130, 142],   // 青蓝色
      [31, 158, 137],   // 青色
      [53, 183, 121],   // 青绿色
      [109, 205, 89],   // 黄绿色
      [180, 222, 44],   // 黄色
      [253, 231, 37]    // 亮黄色
    ],
    terrain: [
      [0, 97, 0],       // 深绿色（低海拔）
      [34, 139, 34],    // 森林绿
      [144, 238, 144],  // 浅绿色
      [255, 255, 0],    // 黄色
      [255, 165, 0],    // 橙色
      [139, 69, 19],    // 棕色
      [128, 128, 128],  // 灰色（高海拔）
      [255, 255, 255]   // 白色（雪）
    ],
    hot: [
      [0, 0, 0],        // 黑色
      [128, 0, 0],      // 深红
      [255, 0, 0],      // 红色
      [255, 128, 0],    // 橙色
      [255, 255, 0],    // 黄色
      [255, 255, 255]   // 白色
    ],
    cool: [
      [0, 255, 255],    // 青色
      [128, 0, 255],    // 紫色
      [255, 0, 255]     // 品红
    ]
  }
  
  const colors = colorRamps[colorRamp] || colorRamps.viridis
  
  return function(value) {
    if (value === null || value === undefined || !isFinite(value)) {
      return [0, 0, 0, 0] // 透明
    }
    
    // 归一化到 0-1
    const range = maxVal - minVal
    if (range === 0) return [...colors[0], 200]
    
    const normalized = Math.max(0, Math.min(1, (value - minVal) / range))
    
    // 在颜色数组中插值
    const idx = normalized * (colors.length - 1)
    const lowIdx = Math.floor(idx)
    const highIdx = Math.min(lowIdx + 1, colors.length - 1)
    const t = idx - lowIdx
    
    const lowColor = colors[lowIdx]
    const highColor = colors[highIdx]
    
    return [
      Math.round(lowColor[0] + (highColor[0] - lowColor[0]) * t),
      Math.round(lowColor[1] + (highColor[1] - lowColor[1]) * t),
      Math.round(lowColor[2] + (highColor[2] - lowColor[2]) * t),
      200 // alpha
    ]
  }
}

/**
 * 从 base64 数据加载 GeoTIFF 并创建 Canvas
 */
export async function loadTiffFromBase64(base64Data, colorMap, noDataValue = 255) {
  // 将 base64 转换为 ArrayBuffer
  const binaryString = atob(base64Data)
  const bytes = new Uint8Array(binaryString.length)
  for (let i = 0; i < binaryString.length; i++) {
    bytes[i] = binaryString.charCodeAt(i)
  }
  
  // 解析 GeoTIFF
  const tiff = await GeoTIFF.fromArrayBuffer(bytes.buffer)
  const image = await tiff.getImage()
  
  // 获取边界
  const [west, south, east, north] = image.getBoundingBox()
  
  // 读取栅格数据
  const rasters = await image.readRasters()
  const data = rasters[0]
  
  // 创建 Canvas
  const width = image.getWidth()
  const height = image.getHeight()
  const canvas = document.createElement('canvas')
  canvas.width = width
  canvas.height = height
  
  const ctx = canvas.getContext('2d')
  const imageData = ctx.createImageData(width, height)
  
  // 应用颜色映射
  for (let i = 0; i < data.length; i++) {
    const value = data[i]
    const color = colorMap[value] || [128, 128, 128, 255]
    
    imageData.data[i * 4 + 0] = color[0]
    imageData.data[i * 4 + 1] = color[1]
    imageData.data[i * 4 + 2] = color[2]
    imageData.data[i * 4 + 3] = value === noDataValue ? 0 : color[3]
  }
  
  ctx.putImageData(imageData, 0, 0)
  
  return {
    canvas,
    rectangle: [west, south, east, north],
    bounds: { west, south, east, north },
    width,
    height
  }
}

/**
 * 将 GeoTIFF 加载到 Cesium 作为影像图层
 */
export async function addTiffToViewer(viewer, Cesium, base64Data, colorMap, options = {}) {
  const result = await loadTiffFromBase64(base64Data, colorMap)
  
  // 创建 Cesium Rectangle
  const [west, south, east, north] = result.rectangle
  const rectangle = Cesium.Rectangle.fromDegrees(west, south, east, north)
  
  // 将 Canvas 转换为 Data URL
  const dataUrl = result.canvas.toDataURL('image/png')
  
  // 创建影像图层提供者
  const imageryProvider = new Cesium.SingleTileImageryProvider({
    url: dataUrl,
    rectangle: rectangle,
    tileWidth: result.width,
    tileHeight: result.height
  })
  
  // 添加到 Cesium
  const imageryLayer = viewer.imageryLayers.addImageryProvider(imageryProvider)
  
  // 设置透明度
  if (options.alpha !== undefined) {
    imageryLayer.alpha = options.alpha
  }
  
  // 飞到该区域
  if (options.flyTo !== false) {
    await viewer.camera.flyTo({
      destination: rectangle,
      duration: options.duration || 2.5
    })
  }
  
  return {
    imageryLayer,
    rectangle,
    bounds: result.bounds
  }
}

/**
 * 加载泥石流风险评价结果
 */
export async function loadDebrisFlowTiff(viewer, Cesium, tifData, options = {}) {
  return await addTiffToViewer(viewer, Cesium, tifData, DEBRIS_FLOW_COLOR_MAP, {
    alpha: 0.85,
    ...options
  })
}

/**
 * 加载滑坡易发性评价结果
 */
export async function loadLandslideTiff(viewer, Cesium, tifData, options = {}) {
  return await addTiffToViewer(viewer, Cesium, tifData, LANDSLIDE_COLOR_MAP, {
    alpha: 0.85,
    ...options
  })
}


/**
 * 从 base64 数据加载通用 GeoTIFF 并创建 Canvas（支持连续值）
 */
export async function loadGenericTiffFromBase64(base64Data, options = {}) {
  // 将 base64 转换为 ArrayBuffer
  const binaryString = atob(base64Data)
  const bytes = new Uint8Array(binaryString.length)
  for (let i = 0; i < binaryString.length; i++) {
    bytes[i] = binaryString.charCodeAt(i)
  }
  
  // 解析 GeoTIFF
  const tiff = await GeoTIFF.fromArrayBuffer(bytes.buffer)
  const image = await tiff.getImage()
  
  // 获取边界
  const [west, south, east, north] = image.getBoundingBox()
  
  // 读取栅格数据
  const rasters = await image.readRasters()
  const data = rasters[0]
  
  // 获取 nodata 值
  const noDataValue = options.noDataValue !== undefined ? options.noDataValue : image.getGDALNoData()
  
  // 计算有效数据的最小/最大值
  let minVal = Infinity
  let maxVal = -Infinity
  const validData = []
  
  for (let i = 0; i < data.length; i++) {
    const value = data[i]
    // 过滤 nodata 和无效值
    if (value !== noDataValue && 
        isFinite(value) && 
        value > -3.4e+38 && 
        value < 3.4e+38) {
      validData.push(value)
      if (value < minVal) minVal = value
      if (value > maxVal) maxVal = value
    }
  }
  
  console.log(`TIF 数据统计: min=${minVal}, max=${maxVal}, 有效像素=${validData.length}/${data.length}`)
  
  // 如果提供了自定义范围，使用它
  if (options.minValue !== undefined) minVal = options.minValue
  if (options.maxValue !== undefined) maxVal = options.maxValue
  
  // 生成颜色映射函数
  const colorRamp = options.colorRamp || 'viridis'
  const getColor = generateContinuousColorMap(minVal, maxVal, colorRamp)
  
  // 创建 Canvas
  const width = image.getWidth()
  const height = image.getHeight()
  const canvas = document.createElement('canvas')
  canvas.width = width
  canvas.height = height
  
  const ctx = canvas.getContext('2d')
  const imageData = ctx.createImageData(width, height)
  
  // 应用颜色映射
  for (let i = 0; i < data.length; i++) {
    const value = data[i]
    let color
    
    // 检查是否是 nodata 或无效值
    if (value === noDataValue || 
        !isFinite(value) || 
        value <= -3.4e+38 || 
        value >= 3.4e+38) {
      color = [0, 0, 0, 0] // 透明
    } else {
      color = getColor(value)
    }
    
    imageData.data[i * 4 + 0] = color[0]
    imageData.data[i * 4 + 1] = color[1]
    imageData.data[i * 4 + 2] = color[2]
    imageData.data[i * 4 + 3] = color[3]
  }
  
  ctx.putImageData(imageData, 0, 0)
  
  return {
    canvas,
    rectangle: [west, south, east, north],
    bounds: { west, south, east, north },
    width,
    height,
    stats: { min: minVal, max: maxVal, validPixels: validData.length }
  }
}

/**
 * 加载通用 TIF 文件到 Cesium（支持任意栅格数据）
 */
export async function loadGenericTiff(viewer, Cesium, tifData, options = {}) {
  try {
    const result = await loadGenericTiffFromBase64(tifData, options)
    
    // 创建 Cesium Rectangle
    const [west, south, east, north] = result.rectangle
    const rectangle = Cesium.Rectangle.fromDegrees(west, south, east, north)
    
    // 将 Canvas 转换为 Data URL
    const dataUrl = result.canvas.toDataURL('image/png')
    
    // 创建影像图层提供者
    const imageryProvider = new Cesium.SingleTileImageryProvider({
      url: dataUrl,
      rectangle: rectangle,
      tileWidth: result.width,
      tileHeight: result.height
    })
    
    // 添加到 Cesium
    const imageryLayer = viewer.imageryLayers.addImageryProvider(imageryProvider)
    
    // 设置透明度
    if (options.alpha !== undefined) {
      imageryLayer.alpha = options.alpha
    } else {
      imageryLayer.alpha = 0.85
    }
    
    // 飞到该区域
    if (options.flyTo !== false) {
      await viewer.camera.flyTo({
        destination: rectangle,
        duration: options.duration || 1.5
      })
    }
    
    console.log(`通用 TIF 图层已加载: ${result.width}x${result.height}, 范围: [${west}, ${south}, ${east}, ${north}]`)
    
    return {
      imageryLayer,
      rectangle,
      bounds: result.bounds,
      stats: result.stats
    }
  } catch (error) {
    console.error('加载通用 TIF 失败:', error)
    throw error
  }
}
