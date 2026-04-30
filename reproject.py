# reproject.py
import geopandas as gpd
import rasterio
from rasterio.warp import calculate_default_transform, reproject, Resampling
import os

def reproject_data(source_path, target_path, output_path):
    """
    Reprojects a source shapefile or raster to match the target's spatial reference system.

    :param source_path: Path to the source data (shapefile or raster).
    :param target_path: Path to the target data with the desired CRS.
    :param output_path: Path to save the reprojected data.
    """
    # Get the target CRS
    try:
        with rasterio.open(target_path) as target_ds:
            target_crs = target_ds.crs
            is_target_raster = True
    except rasterio.errors.RasterioIOError:
        try:
            target_gdf = gpd.read_file(target_path)
            target_crs = target_gdf.crs
            is_target_raster = False
        except Exception as e:
            print(f"Error reading target file CRS: {e}")
            return

    if not target_crs:
        print("Could not determine the CRS from the target file.")
        return

    # Check source file type and reproject
    if source_path.lower().endswith('.shp'):
        print("Reprojecting vector data...")
        source_gdf = gpd.read_file(source_path)
        reprojected_gdf = source_gdf.to_crs(target_crs)
        reprojected_gdf.to_file(output_path)
        print(f"Vector data reprojected and saved to {output_path}")

    elif source_path.lower().endswith(('.tif', '.tiff', '.img')):
        print("Reprojecting raster data...")
        with rasterio.open(source_path) as src:
            transform, width, height = calculate_default_transform(
                src.crs, target_crs, src.width, src.height, *src.bounds)
            
            kwargs = src.meta.copy()
            kwargs.update({
                'crs': target_crs,
                'transform': transform,
                'width': width,
                'height': height
            })

            with rasterio.open(output_path, 'w', **kwargs) as dst:
                for i in range(1, src.count + 1):
                    reproject(
                        source=rasterio.band(src, i),
                        destination=rasterio.band(dst, i),
                        src_transform=src.transform,
                        src_crs=src.crs,
                        dst_transform=transform,
                        dst_crs=target_crs,
                        resampling=Resampling.nearest)
        print(f"Raster data reprojected and saved to {output_path}")
    else:
        print("Unsupported source file type. Please use a .shp, .tif, .tiff, or .img file.")

if __name__ == '__main__':
 
    SOURCE_VECTOR_PATH = r'D:\Users\Lenovo\Desktop\dta\plant.shp'
    TARGET_FOR_VECTOR_PATH = r'C:\Users\Lenovo\Documents\ArcGIS\Packages\研究区概况\commondata\10_21\研究区范围.shp' # or .shp
    OUTPUT_VECTOR_PATH = r'D:\Users\Lenovo\Desktop\dta\植被.shp'
    reproject_data(SOURCE_VECTOR_PATH, TARGET_FOR_VECTOR_PATH, OUTPUT_VECTOR_PATH)

    # Raster reprojection example:
    # SOURCE_RASTER_PATH = 'path/to/your/source_raster.tif'
    # TARGET_FOR_RASTER_PATH = 'path/to/your/target_data.shp' # or .tif
    # OUTPUT_RASTER_PATH = 'path/to/your/reprojected_raster.tif'
    # reproject_data(SOURCE_RASTER_PATH, TARGET_FOR_RASTER_PATH, OUTPUT_RASTER_PATH)
    
    print("Script finished. Please edit the file to provide source, target, and output paths.")
