from database import QuanLyCSDLTuyenDung

db = QuanLyCSDLTuyenDung()

# 1. THÊM
tin_test = {
    "id": "test_sv3_001",
    "source": "Manual",
    "title": "Junior Python Backend Developer",
    "company_name": "HCMUE Tech",
    "category": "Backend",
    "category_group": "Software & Engineering",
    "job_type": "Full-time",
    "publication_date": "2026-12-03T12:00:00",
    "locations": "Ho Chi Minh City",
    "is_remote": True,
    "salary_max": 1500.0,
    "salary_currency": "USD",
    "co_cong_bo_luong": True,
    "tags": "python|sql|fastapi",
    "so_tag": 3,
    "url": "https://example.com/jobs/test_sv3_001",
}
db.them_tin(tin_test, ghi_de_neu_trung=True)
print("1. Thêm xong. Tổng tin:", db.dem_so_tin())

# 2. XEM
print("2. Xem theo ID:", db.xem_theo_id("test_sv3_001")["title"])

# 3. SỬA
db.sua_tin("test_sv3_001", {"title": "Python Developer (Updated)", "salary_max": 1800.0})
print("3. Sau khi sửa:", db.xem_theo_id("test_sv3_001")["title"], db.xem_theo_id("test_sv3_001")["salary_max"])

# 5. TÌM KIẾM & LỌC
ket_qua = db.tim_kiem_va_loc(tu_khoa="python", category_group="Software & Engineering", is_remote=True, limit=3)
print("5. Tìm kiếm/lọc thấy:", len(ket_qua), "tin đầu:", ket_qua[0]["title"] if ket_qua else None)

# 4. XÓA tin thử
db.xoa_tin("test_sv3_001")
print("4. Xóa tin test xong. Tổng tin:", db.dem_so_tin())

db.dong_ket_noi()