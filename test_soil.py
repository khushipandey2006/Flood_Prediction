import unittest
from unittest.mock import patch
import sys
import numpy as np
from rasterio.io import MemoryFile
from rasterio.transform import from_origin
from rasterio.warp import transform
from rasterio.errors import RasterioIOError
try:
    from src import soil
except ImportError as exc:
    if exc.name not in ('src', 'src.soil'): raise
    import soil

class Tests(unittest.TestCase):
    def test_codes_and_nodata(self):
        codes = [1,2,3,4,11,12,13,14,255,99]
        with MemoryFile() as mem:
            with mem.open(driver='GTiff',height=1,width=len(codes),count=1,dtype='uint8',crs='EPSG:4326',transform=from_origin(70,20,.1,.1),nodata=255) as src:
                src.write(np.array([codes],dtype='uint8'),1)
                for i, expected in enumerate(['A','B','C','D','D','D','D','D',None,None]):
                    with self.subTest(code=codes[i]):
                        self.assertEqual(soil.read_soil_details(src,19.95,70.05+i*.1)['soil_group'],expected)
                self.assertEqual(soil.read_soil_details(src,19.95,69)['status'],'outside raster')
                self.assertEqual(soil.read_soil_details(src,19.95,70.85)['status'],'NoData')
                self.assertEqual(soil.read_soil_details(src,19.95,70.95)['status'],'unknown code')
    def test_projected_crs(self):
        x,y=transform('EPSG:4326','EPSG:3857',[77.75],[13])
        with MemoryFile() as mem:
            with mem.open(driver='GTiff',height=1,width=1,count=1,dtype='uint8',crs='EPSG:3857',transform=from_origin(x[0]-100,y[0]+100,200,200)) as src:
                src.write(np.array([[2]],dtype='uint8'),1)
                self.assertEqual(soil.read_soil_details(src,13,77.75)['soil_group'],'B')
    def test_invalid_coordinates(self):
        for lat,lon in [(91,0),(0,181),(float('nan'),0),(None,0)]:
            self.assertEqual(soil.get_soil_details(lat,lon)['status'],'invalid coordinates')
    def test_missing_crs(self):
        with MemoryFile() as mem:
            with mem.open(driver='GTiff',height=1,width=1,count=1,dtype='uint8',transform=from_origin(70,20,.1,.1)) as src:
                with self.assertRaises(ValueError): soil.read_soil_details(src,19.95,70.05)
    def test_failure(self):
        with patch.object(soil.rasterio,'open',side_effect=RasterioIOError('simulated failure')) as opened, patch.object(soil.time,'sleep'):
            self.assertIsNone(soil.get_soil_group(13,77.75))
            self.assertEqual(opened.call_count,2)

if __name__ == '__main__':
    live='--live' in sys.argv
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Tests)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful(): sys.exit(1)
    if live:
        for name,lat,lon in [('Whitefield',12.9957428,77.7579489),('Chennai',13.0800915,80.2807978),('Delhi',28.6139,77.2090),('Indian Ocean',0,80)]:
            print(name,soil.get_soil_details(lat,lon))
