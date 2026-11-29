import unittest
import os
from unittest.mock import patch, Mock
from src import location_features as lf
from src.geocoding import search_location
from src.storm_drain_type import classify_tags
from src.rainfall import get_historical_rainfall

class Tests(unittest.TestCase):
    def setUp(self):
        cache_patch = patch.dict(
            os.environ, {"FLOOD_OSM_TEST": "1"}
        )
        cache_patch.start()
        self.addCleanup(cache_patch.stop)

    def test_coordinates(self):
        self.assertEqual(search_location('12,77')['latitude'],12)
        self.assertIsNone(search_location('91,77'))
        self.assertIsNone(search_location(''))
    def test_storm(self):
        self.assertIsNone(classify_tags({'man_made':'manhole'}))
        self.assertEqual(classify_tags({'man_made':'manhole','manhole':'stormwater'}),'Manhole')
    @patch('src.rainfall.requests.get')
    def test_rain(self,get):
        get.return_value.json.return_value={'hourly_units':{'precipitation':'mm'},'hourly':{'precipitation':[0,2,8]}}
        self.assertEqual(get_historical_rainfall(12,77),8)
    def test_collector(self):
        with patch.multiple(lf, search_location=Mock(return_value={'name':'test','latitude':12,'longitude':77}),get_elevation=Mock(return_value=800),get_containing_landuse=Mock(return_value={'model_land_use':'Residential'}),get_soil_group=Mock(return_value='D'),analyze_drainage=Mock(return_value={'drainage_density_km_per_km2':1.2,'storm_drain_proximity_m':100}),get_storm_drain_type=Mock(return_value=None),get_historical_rainfall=Mock(return_value=20)):
            result=lf.get_location_features('test')
            self.assertEqual(len(result),10)
            self.assertEqual(result['historical_rainfall_intensity_mm_hr'],20)
            self.assertIsNone(result['storm_drain_type'])
            self.assertEqual(lf.get_location_features('test',50,10,storm_drain_type_override='CurbInlet')['storm_drain_type'],'CurbInlet')
            with self.assertRaises(ValueError): lf.get_location_features('test',50,3)
    @patch('builtins.input', side_effect=['bad','nan','-1','12.5'])
    def test_input_validation(self, _):
        self.assertEqual(lf.read_number('rain', None, float, lambda x: __import__('math').isfinite(x) and x > 0),12.5)
    @patch('src.storm_drain_type.requests.post')
    def test_storm_fallback(self, post):
        import requests
        from src.storm_drain_type import get_storm_drain_type
        response = Mock()
        response.json.return_value = {'elements':[{'lat':12,'lon':77,'tags':{'man_made':'manhole','manhole':'stormwater'}}]}
        post.side_effect = [requests.Timeout('simulated'), response]
        self.assertEqual(get_storm_drain_type(12,77),'Manhole')
        self.assertEqual(post.call_count,2)
    @patch('src.storm_drain_type.requests.post')
    def test_storm_unknown(self, post):
        from src.storm_drain_type import get_storm_drain_type
        post.return_value.json.return_value = {'elements':[]}
        self.assertIsNone(get_storm_drain_type(12,77))
        self.assertEqual(post.call_count,1)

if __name__=='__main__':
    import sys
    live = '--live' in sys.argv
    if live: sys.argv.remove('--live')
    result = unittest.main(verbosity=2, exit=False)
    if not result.result.wasSuccessful(): sys.exit(1)
    if live:
        import json
        for location in ['Whitefield, Bengaluru, India','13.0800915,80.2807978']:
            print('LIVE:',location,flush=True)
            try:
                features = lf.get_location_features(location)
                print(json.dumps(features,indent=2,allow_nan=False))
                print('Missing:',[k for k,v in features.items() if v is None])
            except Exception as exc:
                print('Live lookup failed:',exc)

