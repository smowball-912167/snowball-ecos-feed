import sys,unittest,datetime as dt,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import ecos_feed_builder as b

class FeedTests(unittest.TestCase):
    def test_catalog_shape(self):
        self.assertEqual(len(b.SPECS),19)
        self.assertEqual(sum(x['cycle']=='D' for x in b.SPECS.values()),8)
        self.assertEqual(sum(x['cycle']=='M' for x in b.SPECS.values()),11)

    def test_fail_closed_when_sources_unavailable(self):
        with self.assertRaises(b.DataError):
            b.produce(dt.date(2026,12,9),lambda spec,now: (_ for _ in ()).throw(b.DataError('offline')))

    def test_only_five_staged_series_are_published_by_default(self):
        os.environ.pop('ECOS_15_PUBLIC_APPROVED_IDS',None)
        def fake(spec,now):
            cycle=spec['cycle']
            latest='20261208' if cycle=='D' else '202610'
            history=[[latest,1.0]]
            return {'name':spec['name'],'table':spec['table'],'item':spec['item'],'cycle':cycle,
                    'unit':spec['unit'],'latest':latest,'value':1.0,'history':history,
                    'status':'observed_not_auto_approved'}
        result=b.produce(dt.date(2026,12,9),fake)
        self.assertEqual(result['sourceCount'],5)
        self.assertEqual(set(result['sources']),{'kr_base_d','kr_treasury_3y_d','kr_cpi_m','ppi_m','exports_m'})
        self.assertNotIn('ECOS_API_KEY',str(result))

if __name__=='__main__': unittest.main()
