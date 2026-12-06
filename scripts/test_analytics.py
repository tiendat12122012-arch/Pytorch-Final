import unittest
from pathlib import Path
import tempfile
import hashlib
import pandas as pd
from analytics import doc_du_lieu, chuan_hoa, tinh_kpi, tao_bieu_do, thong_ke_ky_nang, xuat_dashboard, NHOM_IT, THU_MUC

class TestAnalytics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.duLieu = doc_du_lieu()

    def test_mau_sqlite(self):
        kpi = tinh_kpi(self.duLieu)
        self.assertEqual(kpi['tong_tin'], 100)
        self.assertEqual(kpi['so_tin_co_luong'], 69)
        self.assertAlmostEqual(kpi['luong_trung_binh_usd_nam'], 128090.47347826087)
        self.assertEqual(kpi['ky_nang_hot'], 'AI')
        self.assertEqual(kpi['so_tin_ky_nang_hot'], 8)
        self.assertEqual(kpi['dia_diem_top'], 'USA')
        self.assertEqual(kpi['so_tin_dia_diem_top'], 65)
        self.assertEqual(kpi['so_tin_co_thanh_pho'], 1)

    def test_json_csv(self):
        for ten in ['dataset_mau.json','dataset_mau.csv']:
            kpi = tinh_kpi(doc_du_lieu(THU_MUC / ten))
            self.assertEqual(kpi['tong_tin'],100)
            self.assertEqual(kpi['so_tin_co_luong'],69)
            self.assertAlmostEqual(kpi['luong_trung_binh_usd_nam'],128090.47347826087)

    def test_loc_it(self):
        kpi = tinh_kpi(self.duLieu[self.duLieu['category_group'].isin(NHOM_IT)])
        self.assertEqual(kpi['tong_tin'],32)
        self.assertEqual(kpi['so_tin_co_luong'],20)
        self.assertAlmostEqual(kpi['luong_trung_binh_usd_nam'],150388.845)
        self.assertEqual(kpi['so_tin_ky_nang_hot'],7)

    def test_luong_va_trung_lap(self):
        mau = {'id':'a','title':'Senior Developer','category_group':'Software & Engineering','publication_date':'2026-11-22','skills':['Python','python','SQL'],'locations':['USA','Canada'],'salary_min':10,'salary_max':20,'salary_currency':'USD','salary_period':'hour'}
        d = chuan_hoa(pd.DataFrame([mau,mau,{**mau,'id':'b','salary_currency':'PHP'},{**mau,'id':'c','salary_min':None,'salary_max':None}]))
        self.assertEqual(len(d),3)
        self.assertEqual(tinh_kpi(d)['so_tin_co_luong'],1)
        self.assertEqual(tinh_kpi(d)['luong_trung_binh_usd_nam'],31200)
        self.assertEqual(thong_ke_ky_nang(d).set_index('ky_nang').loc['Python','so_tin'],3)
        self.assertTrue(d['dia_diem'].eq('Nhiều địa điểm').all())

    def test_rong(self):
        d = self.duLieu.iloc[:0]
        self.assertEqual(tinh_kpi(d)['tong_tin'],0)
        self.assertIsNone(tinh_kpi(d)['luong_trung_binh_usd_nam'])
        self.assertEqual(len(tao_bieu_do(d)),6)

    def test_bieu_do(self):
        hinh = tao_bieu_do(self.duLieu)
        self.assertEqual(len(hinh),6)
        self.assertEqual(sum(hinh[4].data[0].values),100)
        self.assertEqual(sum(hinh[5].data[0].y),100)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/'test.html'
            xuat_dashboard(self.duLieu,p)
            text = p.read_text(encoding='utf-8')
            self.assertIn('Plotly.newPlot',text)
            self.assertIn('128,090.47',text)

    def test_khong_sua_db(self):
        p = THU_MUC/'tuyen_dung.db'
        truoc = hashlib.sha256(p.read_bytes()).hexdigest()
        doc_du_lieu(p)
        self.assertEqual(truoc,hashlib.sha256(p.read_bytes()).hexdigest())

if __name__ == '__main__':
    unittest.main()
