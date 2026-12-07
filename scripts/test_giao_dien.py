"""Kiểm thử chéo giao diện (TV4): chạy các trang Streamlit bằng streamlit.testing và đối chiếu với CSDL.

Chạy:  python -m unittest test_giao_dien -v
Dùng bản sao tạm của tuyen_dung.db nên không làm hỏng dữ liệu thật.
"""
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

THU_MUC = Path(__file__).resolve().parent
sys.path.insert(0, str(THU_MUC))

from streamlit.testing.v1 import AppTest  # noqa: E402

TRANG_DASH = str(THU_MUC / "pages" / "1_Dashboard.py")
TRANG_QL = str(THU_MUC / "pages" / "2_Quan_ly_viec_lam.py")


def dem(db_path, where="1=1", args=()):
    with sqlite3.connect(db_path) as c:
        return c.execute(f"SELECT COUNT(*) FROM jobs WHERE {where}", args).fetchone()[0]


def lay(db_path, job_id):
    with sqlite3.connect(db_path) as c:
        c.row_factory = sqlite3.Row
        r = c.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
        return dict(r) if r else None


class CoSoKiemThu(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.db = os.path.join(self.tmp, "test.db")
        shutil.copy(THU_MUC / "tuyen_dung.db", self.db)
        self.tong = dem(self.db)  # số tin ban đầu (không ghi cứng, dùng được với mọi bộ dữ liệu)
        os.environ["TUYEN_DUNG_DB"] = self.db

    def tearDown(self):
        os.environ.pop("TUYEN_DUNG_DB", None)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def trang_ql(self):
        at = AppTest.from_file(TRANG_QL, default_timeout=60).run()
        self.assertFalse(at.exception, at.exception)
        return at

    def chon_che_do_them(self, at):
        at.radio(key="che_do").set_value("➕ Thêm tin mới").run()
        self.assertFalse(at.exception, at.exception)
        return at

    def dien_form_them(self, at, **gt):
        mac_dinh = {"title": "Junior Python Developer", "company": "HCMUE Tech", "dd": "Vietnam, Singapore",
                    "tags": "python, sql, streamlit", "smin": 1000.0, "smax": 1500.0, "url": ""}
        mac_dinh.update(gt)
        for k, v in mac_dinh.items():
            w = at.text_input(key=f"them0_{k}") if k in {"title", "company", "dd", "tags", "url"} else at.number_input(key=f"them0_{k}")
            w.set_value(v)
        return at


class KiemThuCRUD(CoSoKiemThu):
    def test_01_thong_ke_ban_dau(self):
        at = self.trang_ql()
        tong = dem(self.db)
        self.assertGreater(tong, 0)
        self.assertIn(f"tổng cộng {tong} tin", at.caption[0].value)

    def test_02_them_tin_hop_le(self):
        at = self.chon_che_do_them(self.trang_ql())
        self.dien_form_them(at)
        at.button[0].click().run()
        self.assertFalse(at.exception, at.exception)
        self.assertEqual(dem(self.db), self.tong + 1)
        with sqlite3.connect(self.db) as c:
            c.row_factory = sqlite3.Row
            r = dict(c.execute("SELECT * FROM jobs WHERE title='Junior Python Developer'").fetchone())
        self.assertEqual(r["company_name"], "HCMUE Tech")
        self.assertEqual(r["tags"], "python|sql|streamlit")
        self.assertEqual(r["so_tag"], 3)
        self.assertEqual(r["locations"], "Vietnam|Singapore")
        self.assertEqual((r["salary_min"], r["salary_max"], r["salary_currency"], r["co_cong_bo_luong"]), (1000.0, 1500.0, "USD", 1))
        self.assertEqual((r["publication_year"], r["publication_month"]), (int(r["publication_date"][:4]), int(r["publication_date"][5:7])))
        self.assertTrue(r["url"].startswith("https://manual.local/jobs/"))
        self.assertTrue(any("Đã thêm" in s.value for s in at.success))
        self.assertEqual(at.text_input(key="them1_title").value, "")  # form được xóa trắng sau khi thêm

    def test_03_them_thieu_truong_bat_buoc(self):
        at = self.chon_che_do_them(self.trang_ql())
        self.dien_form_them(at, title="  ", company="")
        at.button[0].click().run()
        self.assertEqual(dem(self.db), self.tong)
        self.assertEqual(len(at.error), 2)

    def test_04_them_luong_min_lon_hon_max(self):
        at = self.chon_che_do_them(self.trang_ql())
        self.dien_form_them(at, smin=2000.0, smax=1000.0)
        at.button[0].click().run()
        self.assertEqual(dem(self.db), self.tong)
        self.assertTrue(any("tối thiểu" in e.value for e in at.error))

    def test_05_them_url_trung(self):
        with sqlite3.connect(self.db) as c:
            url_co_san = c.execute("SELECT url FROM jobs LIMIT 1").fetchone()[0]
        at = self.chon_che_do_them(self.trang_ql())
        self.dien_form_them(at, url=url_co_san)
        at.button[0].click().run()
        self.assertFalse(at.exception, at.exception)
        self.assertEqual(dem(self.db), self.tong)
        self.assertTrue(any("đã tồn tại" in e.value for e in at.error))

    def test_06_them_khong_luong(self):
        at = self.chon_che_do_them(self.trang_ql())
        self.dien_form_them(at, smin=0.0, smax=0.0)
        at.button[0].click().run()
        with sqlite3.connect(self.db) as c:
            r = c.execute("SELECT salary_min, salary_max, co_cong_bo_luong FROM jobs WHERE title='Junior Python Developer'").fetchone()
        self.assertEqual(r, (None, None, 0))

    def test_07_sua_tin(self):
        at = self.trang_ql()
        job_id = at.selectbox(key="chon_0").options[1].split(" — ")[0]  # tin đầu tiên đang hiển thị
        goc = lay(self.db, job_id)
        at.selectbox(key="chon_0").set_value(job_id).run()
        self.assertFalse(at.exception, at.exception)
        at.text_input(key=f"sua_{job_id}_title").set_value("Tiêu đề đã sửa")
        at.number_input(key=f"sua_{job_id}_smax").set_value(999999.0)
        at.text_input(key=f"sua_{job_id}_tags").set_value("a, b")
        next(b for b in at.button if b.label == "Lưu thay đổi").click().run()
        self.assertFalse(at.exception, at.exception)
        moi = lay(self.db, job_id)
        self.assertEqual(moi["title"], "Tiêu đề đã sửa")
        self.assertEqual(moi["salary_max"], 999999.0)
        self.assertEqual((moi["tags"], moi["so_tag"]), ("a|b", 2))
        # Các trường không đụng tới phải giữ nguyên (kể cả chuỗi ngày có giờ)
        for cot in ("company_name", "url", "publication_date", "source", "category_group"):
            self.assertEqual(moi[cot], goc[cot], cot)
        self.assertEqual(dem(self.db), self.tong)

    def test_08_xoa_tin_can_xac_nhan(self):
        at = self.trang_ql()
        job_id = at.selectbox(key="chon_0").options[1].split(" — ")[0]  # tin đầu tiên đang hiển thị
        at.selectbox(key="chon_0").set_value(job_id).run()
        nut = next(b for b in at.button if b.label == "Xóa tin")
        self.assertTrue(nut.disabled)
        at.checkbox(key=f"xacnhan_{job_id}").check().run()
        next(b for b in at.button if b.label == "Xóa tin").click().run()
        self.assertFalse(at.exception, at.exception)
        self.assertEqual(dem(self.db), self.tong - 1)
        self.assertIsNone(lay(self.db, job_id))

    def test_09_loc_tim_kiem(self):
        at = self.trang_ql()
        at.text_input(key="loc_tukhoa").set_value("engineer").run()
        self.assertFalse(at.exception, at.exception)
        mong_doi = dem(self.db, "LOWER(title) LIKE '%engineer%' OR LOWER(company_name) LIKE '%engineer%' OR LOWER(category) LIKE '%engineer%' OR LOWER(category_group) LIKE '%engineer%' OR LOWER(tags) LIKE '%engineer%'")
        self.assertIn(f"Hiển thị **{min(mong_doi, 50)}** tin", at.caption[0].value)
        at.selectbox(key="loc_remote").set_value("Có").run()
        mong_doi2 = dem(self.db, "is_remote=1 AND (LOWER(title) LIKE '%engineer%' OR LOWER(company_name) LIKE '%engineer%' OR LOWER(category) LIKE '%engineer%' OR LOWER(category_group) LIKE '%engineer%' OR LOWER(tags) LIKE '%engineer%')")
        self.assertIn(f"Hiển thị **{min(mong_doi2, 50)}** tin", at.caption[0].value)
        self.assertLessEqual(mong_doi2, mong_doi)

    def test_10_loc_khong_co_ket_qua(self):
        at = self.trang_ql()
        at.text_input(key="loc_tukhoa").set_value("zzzkhongtontai").run()
        self.assertFalse(at.exception, at.exception)
        self.assertTrue(any("Không có tin nào" in i.value for i in at.info))


class KiemThuDashboard(CoSoKiemThu):
    def setUp(self):
        super().setUp()
        import analytics
        self.d = analytics.doc_du_lieu(self.db)

    def trang(self):
        at = AppTest.from_file(TRANG_DASH, default_timeout=120).run()
        self.assertFalse(at.exception, at.exception)
        return at

    def so_tin(self, at):
        return int(at.metric[0].value.replace(",", ""))

    def test_01_kpi_va_6_bieu_do(self):
        at = self.trang()
        self.assertEqual(self.so_tin(at), len(self.d))
        self.assertEqual(len(at.get("plotly_chart")), 6)

    def test_02_loc_ky_nang(self):
        top = self.d["ky_nang_it"].explode().value_counts().index[0]
        mong_doi = int(self.d["ky_nang_it"].map(lambda ds: top in ds).sum())
        at = self.trang()
        at.multiselect[1].set_value([top]).run()  # [0]=nhóm, [1]=kỹ năng, [2]=địa điểm, [3]=nguồn
        self.assertFalse(at.exception, at.exception)
        self.assertEqual(self.so_tin(at), mong_doi)
        self.assertEqual(len(at.get("plotly_chart")), 6)

    def test_03_loc_dia_diem(self):
        dd = self.d["dia_diem"].value_counts().index[0]
        at = self.trang()
        at.multiselect[2].set_value([dd]).run()
        self.assertEqual(self.so_tin(at), int((self.d["dia_diem"] == dd).sum()))

    def test_04_loc_nguon(self):
        nguon = self.d["source"].value_counts().index[-1]
        at = self.trang()
        at.multiselect[3].set_value([nguon]).run()
        self.assertEqual(self.so_tin(at), int((self.d["source"] == nguon).sum()))

    def test_05_loc_khoang_luong(self):
        luong = self.d["luong_usd_nam"].dropna()
        lo, hi = float(luong.quantile(0.4) // 1000 * 1000), float(luong.quantile(0.6) // 1000 * 1000)
        at = self.trang()
        at.slider[0].set_range(lo, hi).run()
        at.checkbox[1].uncheck().run()  # [0]=loại lương bất thường, [1]=gồm tin không công bố lương
        self.assertFalse(at.exception, at.exception)
        self.assertEqual(self.so_tin(at), int(self.d["luong_usd_nam"].between(lo, hi).sum()))

    def test_06_loc_chi_it(self):
        at = self.trang()
        at.toggle[0].set_value(True).run()
        self.assertEqual(self.so_tin(at), dem(self.db, "category_group IN ('Software & Engineering','Data & AI','DevOps & IT')"))

    def test_07_loc_khong_ket_qua_khong_loi(self):
        # tìm một cặp (nguồn, địa điểm) không có tin nào để ép ra kết quả rỗng
        cap = next((n, dd) for n in self.d["source"].unique() for dd in self.d["dia_diem"].unique()
                   if not ((self.d["source"] == n) & (self.d["dia_diem"] == dd)).any())
        at = self.trang()
        at.multiselect[3].set_value([cap[0]]).run()
        at.multiselect[2].set_value([cap[1]]).run()
        self.assertFalse(at.exception, at.exception)
        self.assertTrue(any("Không có tin nào khớp" in w.value for w in at.warning))

    def test_08_dashboard_cap_nhat_sau_khi_them_tin(self):
        """Thêm tin vào DB -> Dashboard thấy ngay (cache đọc lại theo thời gian sửa file DB)."""
        at = self.trang()
        truoc = self.so_tin(at)
        from database import QuanLyCSDLTuyenDung
        db = QuanLyCSDLTuyenDung(self.db)
        db.them_tin({"id": "t1", "source": "Manual", "title": "Data Engineer", "company_name": "X", "category": "Backend",
                     "category_group": "Data & AI", "job_type": "Full-time", "publication_date": "2026-12-01T00:00:00",
                     "locations": ["Vietnam"], "tags": ["python", "sql"], "url": "https://x/1"})
        db.dong_ket_noi()
        at.run()
        self.assertEqual(self.so_tin(at), truoc + 1)


if __name__ == "__main__":
    unittest.main()
