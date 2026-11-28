"""Hydrologic soil group lookup using Stanford's HYSOGs250m raster."""
import math
import time
import numpy as np
import rasterio
from rasterio.warp import transform
from rasterio.windows import Window

SOIL_RASTER_URL = '/vsicurl/https://data.naturalcapitalalliance.stanford.edu/download/global/HYSOGs250m/HYSOGs250m_Soil_Groups_reclassified.tif'
SOIL_GROUP_MAPPING = {1:'A', 2:'B', 3:'C', 4:'D', 11:'D', 12:'D', 13:'D', 14:'D'}

def read_soil_details(src, latitude, longitude):
    if src.crs is None:
        raise ValueError('Raster has no CRS')
    xs, ys = transform('EPSG:4326', src.crs, [longitude], [latitude])
    row, col = src.index(xs[0], ys[0])
    result = dict(soil_group=None, raw_code=None, crs=str(src.crs), resolution=src.res, nodata=src.nodata, row=row, col=col, status='outside raster')
    if not (0 <= row < src.height and 0 <= col < src.width):
        return result
    value = src.read(1, window=Window(col,row,1,1), masked=True)[0,0]
    if np.ma.is_masked(value) or not np.isfinite(value):
        result['status'] = 'NoData'
        return result
    result['raw_code'] = float(value)
    result['soil_group'] = SOIL_GROUP_MAPPING.get(float(value))
    result['status'] = 'valid' if result['soil_group'] else 'unknown code'
    return result

def get_soil_details(latitude, longitude, raster_path=None, attempts=2):
    try:
        latitude, longitude = float(latitude), float(longitude)
        if not (math.isfinite(latitude) and math.isfinite(longitude) and -90 <= latitude <= 90 and -180 <= longitude <= 180):
            raise ValueError('Coordinates outside geographic range')
    except (TypeError, ValueError, OverflowError):
        return {'soil_group':None, 'status':'invalid coordinates'}
    for attempt in range(max(1, attempts)):
        try:
            with rasterio.Env(GDAL_HTTP_TIMEOUT='25', GDAL_HTTP_CONNECTTIMEOUT='10', GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR'):
                with rasterio.open(raster_path or SOIL_RASTER_URL) as src:
                    return read_soil_details(src, latitude, longitude)
        except (rasterio.errors.RasterioError, OSError, ValueError) as exc:
            print(f'Soil lookup attempt {attempt+1} failed: {exc}')
            if attempt+1 < attempts:
                time.sleep(1)
    return {'soil_group':None, 'status':'raster lookup failed'}

def get_soil_group(latitude, longitude):
    return get_soil_details(latitude, longitude)['soil_group']

if __name__ == '__main__':
    for name, lat, lon in [('Whitefield',12.9957428,77.7579489), ('Chennai',13.0800915,80.2807978)]:
        print(name, get_soil_details(lat,lon))
