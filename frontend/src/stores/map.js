import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useMapStore = defineStore('map', () => {
    const map = ref(null)
    const currentBounds = ref(null)

    const setMap = (mapInstance) => {
        map.value = mapInstance
    }

    const updateBounds = (bounds) => {
        currentBounds.value = bounds
    }

    // Adapt to Cesium or Leaflet
    const fitBounds = (bounds) => {
        if (!map.value) return

        // Check if Cesium Viewer (has scene/camera)
        if (map.value.scene && map.value.camera) {
             // Cesium implementation (simplified)
             // Bounds is usually [minX, minY, maxX, maxY] or LatLngBounds
             // This is tricky to map directly without knowing bounds format.
             // For now, do nothing or log warning to avoid crash
             console.warn('fitBounds not fully implemented for Cesium yet')
        } else if (map.value.fitBounds) {
            // Leaflet
            map.value.fitBounds(bounds)
        }
    }

    const flyTo = (latlng, zoom = 13) => {
        if (!map.value) return

        if (map.value.scene && map.value.camera) {
             // Cesium implementation
             // latlng is [lat, lng] or {lat, lng}
             let lat, lng
             if (Array.isArray(latlng)) {
                 lat = latlng[0]
                 lng = latlng[1]
             } else {
                 lat = latlng.lat
                 lng = latlng.lng
             }
             
             // Convert zoom to height (approximate)
             const height = 10000000 / Math.pow(2, zoom - 1)
             
             // Cesium uses degrees
             import('cesium').then((Cesium) => {
                map.value.camera.flyTo({
                    destination: Cesium.Cartesian3.fromDegrees(lng, lat, height)
                })
             })
        } else if (map.value.flyTo) {
            // Leaflet
            map.value.flyTo(latlng, zoom)
        }
    }

    return {
        map,
        currentBounds,
        setMap,
        updateBounds,
        fitBounds,
        flyTo,
    }
})