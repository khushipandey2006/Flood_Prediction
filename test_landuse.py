import argparse
import unittest
from unittest.mock import patch, Mock
import requests
from shapely.geometry import Point
from src import landuse as m

def way(tags, coords, id=1):
    return dict(type='way',id=id,tags=tags,geometry=[dict(lon=x/111320,lat=y/111320) for x,y in coords])
def square(x=0,y=0): return [(x-10,y-10),(x+10,y-10),(x+10,y+10),(x-10,y+10),(x-10,y-10)]
class Tests(unittest.TestCase):
    def test_categories(self):
        for tags, expected in [({'landuse':'residential'},'Residential'),({'landuse':'retail'},'Commercial'),({'landuse':'industrial'},'Industrial'),({'leisure':'park'},'Green'),({'amenity':'school'},'Institutional'),({'natural':'water'},'Water'),({'landuse':'mixed_use'},'Mixed'),({'residential':'informal_settlement'},'Informal')]:
            with self.subTest(expected=expected): self.assertEqual(m.classify_elements(0,0,[way(tags,square())])['model_land_use'],expected)
    def test_road(self):
        road=way({'highway':'primary'},[(-20,0),(20,0)],2)
        area=way({'landuse':'residential'},square())
        self.assertEqual(m.classify_elements(0,0,[road,area])['model_land_use'],'Roads')
        road['tags']['bridge']='yes'
        self.assertEqual(m.classify_elements(0,0,[road,area])['model_land_use'],'Residential')
    def test_fallback(self):
        self.assertEqual(m.classify_elements(0,0,[way({'landuse':'residential'},square(30))])['model_land_use'],'Residential')
        self.assertIsNone(m.classify_elements(0,0,[way({'landuse':'residential'},square(100))])['model_land_use'])
        self.assertIsNone(m.classify_elements(0,0,[])['model_land_use'])
        self.assertIsNone(m.classify_elements(0,0,[way({'landuse':'unknown'},square())])['model_land_use'])
    def test_relation(self):
        def member(role,coords): return dict(type='way',role=role,geometry=[dict(lon=x,lat=y) for x,y in coords])
        outer=square(); members=[member('outer',outer[i:i+2]) for i in range(4)]
        members += [member('inner',[(-5,-5),(5,-5),(5,5),(-5,5),(-5,-5)]),member('outer',square(40))]
        g=m.build_relation_polygon({'members':members},lambda x,y:(x,y))
        self.assertEqual(g.geom_type,'MultiPolygon'); self.assertAlmostEqual(g.area,700)
        self.assertFalse(g.covers(Point(0,0))); self.assertTrue(g.covers(Point(40,0)))
        self.assertIsNone(m.build_relation_polygon({'members':members[1:]},lambda x,y:(x,y)))
    def test_api(self):
        m._fetch.cache_clear()
        response=Mock(); response.json.return_value={'elements':[]}
        with patch.object(m.requests,'post',side_effect=[requests.Timeout(),response]) as post:
            self.assertIsNone(m.get_containing_landuse(0,0)['model_land_use']); self.assertEqual(post.call_count,2)
            m.get_containing_landuse(0,0); self.assertEqual(post.call_count,2)
        m._fetch.cache_clear()
        with patch.object(m.requests,'post',side_effect=requests.Timeout()): self.assertIsNone(m.get_containing_landuse(0,0))
        m._fetch.cache_clear()
    def test_schema(self):
        self.assertIn('model_land_use',m.classify_elements(0,0,[]))
if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--live',action='store_true'); args=parser.parse_args()
    result=unittest.main(argv=['test_landuse'],exit=False,verbosity=2).result
    if not result.wasSuccessful(): raise SystemExit(1)
    if args.live:
        for name,lat,lon in [('Whitefield',12.9957428,77.7579489),('SH35',12.9947496,77.7578274),('Bellandur candidate',12.9355,77.6710)]:
            print(name,m.get_containing_landuse(lat,lon))
