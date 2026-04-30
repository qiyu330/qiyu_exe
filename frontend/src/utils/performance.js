/**
 * Performance Monitoring and Optimization Utilities
 * For Map Theme Styling System
 */

/**
 * Measure theme switch performance
 * @param {Function} themeFunction - The theme switching function to measure
 * @param {string} themeName - Name of the theme being applied
 * @returns {Promise<Object>} Performance metrics
 */
export async function measureThemeSwitch(themeFunction, themeName = 'theme') {
  const metrics = {
    themeName,
    startTime: performance.now(),
    endTime: null,
    duration: null,
    fps: null,
    memoryBefore: null,
    memoryAfter: null,
    memoryDelta: null
  }

  // Capture memory before (if available)
  if (performance.memory) {
    metrics.memoryBefore = {
      usedJSHeapSize: performance.memory.usedJSHeapSize,
      totalJSHeapSize: performance.memory.totalJSHeapSize
    }
  }

  // Measure FPS during transition
  const fpsPromise = measureFPS(350) // Slightly longer than transition duration

  // Execute theme function
  try {
    await themeFunction()
  } catch (error) {
    console.error('Error during theme switch:', error)
    metrics.error = error.message
  }

  // Wait for transition to complete
  await new Promise(resolve => setTimeout(resolve, 350))

  metrics.endTime = performance.now()
  metrics.duration = metrics.endTime - metrics.startTime

  // Capture memory after (if available)
  if (performance.memory) {
    metrics.memoryAfter = {
      usedJSHeapSize: performance.memory.usedJSHeapSize,
      totalJSHeapSize: performance.memory.totalJSHeapSize
    }
    metrics.memoryDelta = metrics.memoryAfter.usedJSHeapSize - metrics.memoryBefore.usedJSHeapSize
  }

  // Get FPS measurement
  metrics.fps = await fpsPromise

  return metrics
}

/**
 * Measure FPS over a duration
 * @param {number} duration - Duration in milliseconds
 * @returns {Promise<Object>} FPS metrics
 */
function measureFPS(duration) {
  return new Promise((resolve) => {
    const frames = []
    let lastTime = performance.now()
    let rafId

    function measureFrame() {
      const currentTime = performance.now()
      const delta = currentTime - lastTime
      frames.push(1000 / delta) // FPS for this frame
      lastTime = currentTime

      if (currentTime - frames[0] < duration) {
        rafId = requestAnimationFrame(measureFrame)
      } else {
        cancelAnimationFrame(rafId)
        
        // Calculate statistics
        const avgFPS = frames.reduce((a, b) => a + b, 0) / frames.length
        const minFPS = Math.min(...frames)
        const maxFPS = Math.max(...frames)
        
        resolve({
          average: Math.round(avgFPS),
          min: Math.round(minFPS),
          max: Math.round(maxFPS),
          samples: frames.length
        })
      }
    }

    rafId = requestAnimationFrame(measureFrame)
  })
}

/**
 * Batch DOM updates using requestAnimationFrame
 * @param {Function} updateFunction - Function containing DOM updates
 * @returns {Promise<void>}
 */
export function batchDOMUpdates(updateFunction) {
  return new Promise((resolve) => {
    requestAnimationFrame(() => {
      try {
        updateFunction()
        resolve()
      } catch (error) {
        console.error('Error in batched DOM update:', error)
        resolve()
      }
    })
  })
}

/**
 * Optimize CSS selector performance by reducing specificity
 * @param {string} selector - CSS selector to analyze
 * @returns {Object} Optimization suggestions
 */
export function analyzeCSSSelector(selector) {
  const analysis = {
    selector,
    specificity: 0,
    hasUniversal: false,
    hasDescendant: false,
    suggestions: []
  }

  // Check for universal selector
  if (selector.includes('*')) {
    analysis.hasUniversal = true
    analysis.suggestions.push('Avoid universal selector (*) for better performance')
  }

  // Check for descendant selectors
  if (selector.includes(' ') && !selector.includes('>')) {
    analysis.hasDescendant = true
    analysis.suggestions.push('Consider using child selector (>) instead of descendant selector')
  }

  // Count specificity
  const ids = (selector.match(/#/g) || []).length
  const classes = (selector.match(/\./g) || []).length
  const elements = (selector.match(/[a-z]/g) || []).length
  
  analysis.specificity = ids * 100 + classes * 10 + elements

  if (analysis.specificity > 50) {
    analysis.suggestions.push('High specificity detected. Consider simplifying selector')
  }

  return analysis
}

/**
 * Monitor memory usage over time
 * @param {number} interval - Sampling interval in milliseconds
 * @param {number} duration - Total duration in milliseconds
 * @returns {Promise<Array>} Array of memory samples
 */
export function monitorMemory(interval = 1000, duration = 10000) {
  return new Promise((resolve) => {
    if (!performance.memory) {
      console.warn('Memory monitoring not available in this browser')
      resolve([])
      return
    }

    const samples = []
    const startTime = performance.now()

    const intervalId = setInterval(() => {
      const currentTime = performance.now()
      
      samples.push({
        timestamp: currentTime - startTime,
        usedJSHeapSize: performance.memory.usedJSHeapSize,
        totalJSHeapSize: performance.memory.totalJSHeapSize,
        jsHeapSizeLimit: performance.memory.jsHeapSizeLimit
      })

      if (currentTime - startTime >= duration) {
        clearInterval(intervalId)
        resolve(samples)
      }
    }, interval)
  })
}

/**
 * Detect browser capabilities for theme system
 * @returns {Object} Browser capability report
 */
export function detectBrowserCapabilities() {
  const capabilities = {
    cssVariables: false,
    classList: false,
    requestAnimationFrame: false,
    performanceAPI: false,
    performanceMemory: false,
    cssTransitions: false,
    cssGradients: false,
    willChange: false
  }

  // CSS Variables
  try {
    if (window.CSS && window.CSS.supports) {
      capabilities.cssVariables = window.CSS.supports('--test', '0')
    }
  } catch (e) {
    capabilities.cssVariables = false
  }

  // classList API
  capabilities.classList = 'classList' in document.documentElement

  // requestAnimationFrame
  capabilities.requestAnimationFrame = typeof requestAnimationFrame === 'function'

  // Performance API
  capabilities.performanceAPI = typeof performance !== 'undefined' && typeof performance.now === 'function'

  // Performance Memory
  capabilities.performanceMemory = typeof performance !== 'undefined' && typeof performance.memory !== 'undefined'

  // CSS Transitions
  try {
    if (window.CSS && window.CSS.supports) {
      capabilities.cssTransitions = window.CSS.supports('transition', 'all 300ms')
    }
  } catch (e) {
    capabilities.cssTransitions = false
  }

  // CSS Gradients
  try {
    if (window.CSS && window.CSS.supports) {
      capabilities.cssGradients = window.CSS.supports('background', 'linear-gradient(red, blue)')
    }
  } catch (e) {
    capabilities.cssGradients = false
  }

  // will-change
  try {
    if (window.CSS && window.CSS.supports) {
      capabilities.willChange = window.CSS.supports('will-change', 'transform')
    }
  } catch (e) {
    capabilities.willChange = false
  }

  return capabilities
}

/**
 * Generate performance report
 * @param {Array<Object>} metrics - Array of performance metrics
 * @returns {Object} Performance report
 */
export function generatePerformanceReport(metrics) {
  if (!metrics || metrics.length === 0) {
    return {
      error: 'No metrics provided'
    }
  }

  const durations = metrics.map(m => m.duration).filter(d => d !== null)
  const fpsSamples = metrics.map(m => m.fps?.average).filter(f => f !== null && f !== undefined)
  const memoryDeltas = metrics.map(m => m.memoryDelta).filter(d => d !== null && d !== undefined)

  const report = {
    totalSamples: metrics.length,
    duration: {
      average: durations.length > 0 ? durations.reduce((a, b) => a + b, 0) / durations.length : null,
      min: durations.length > 0 ? Math.min(...durations) : null,
      max: durations.length > 0 ? Math.max(...durations) : null,
      samples: durations.length
    },
    fps: {
      average: fpsSamples.length > 0 ? fpsSamples.reduce((a, b) => a + b, 0) / fpsSamples.length : null,
      min: fpsSamples.length > 0 ? Math.min(...fpsSamples) : null,
      max: fpsSamples.length > 0 ? Math.max(...fpsSamples) : null,
      samples: fpsSamples.length
    },
    memory: {
      averageDelta: memoryDeltas.length > 0 ? memoryDeltas.reduce((a, b) => a + b, 0) / memoryDeltas.length : null,
      maxDelta: memoryDeltas.length > 0 ? Math.max(...memoryDeltas) : null,
      samples: memoryDeltas.length
    },
    recommendations: []
  }

  // Generate recommendations
  if (report.duration.average > 500) {
    report.recommendations.push('Theme switch duration exceeds 500ms. Consider optimizing CSS selectors.')
  }

  if (report.fps.average < 30) {
    report.recommendations.push('Low FPS detected during theme switch. Consider reducing animated elements.')
  }

  if (report.memory.maxDelta > 5 * 1024 * 1024) { // 5MB
    report.recommendations.push('Significant memory increase detected. Check for memory leaks.')
  }

  return report
}

/**
 * Log performance metrics in a readable format
 * @param {Object} metrics - Performance metrics object
 */
export function logPerformanceMetrics(metrics) {
  console.group(`🎨 Theme Performance: ${metrics.themeName}`)
  console.log(`⏱️  Duration: ${metrics.duration?.toFixed(2)}ms`)
  
  if (metrics.fps) {
    console.log(`📊 FPS: avg=${metrics.fps.average}, min=${metrics.fps.min}, max=${metrics.fps.max}`)
  }
  
  if (metrics.memoryDelta !== null && metrics.memoryDelta !== undefined) {
    const deltaMB = (metrics.memoryDelta / (1024 * 1024)).toFixed(2)
    console.log(`💾 Memory Delta: ${deltaMB}MB`)
  }
  
  if (metrics.error) {
    console.error(`❌ Error: ${metrics.error}`)
  }
  
  console.groupEnd()
}
