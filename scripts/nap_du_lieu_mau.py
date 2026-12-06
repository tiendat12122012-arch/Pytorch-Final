import json
from pathlib import Path

from cleaner import clean_all_jobs
from database import DB_MAC_DINH, QuanLyCSDLTuyenDung


def main():
    thu_muc = Path(__file__).resolve().parent
    file_mau = thu_muc / "dataset_mau.json"

    with file_mau.open("r", encoding="utf-8") as f:
        du_lieu_tho = json.load(f)

    # Làm sạch & chống trùng lặp theo ID bằng cleaner.py
    du_lieu_sach = clean_all_jobs(du_lieu_tho)

    db = QuanLyCSDLTuyenDung(DB_MAC_DINH)
    try:
        so_luong = db.them_nhieu_tin(du_lieu_sach, ghi_de_neu_trung=True)
        tong = db.dem_so_tin()
        print(f"Đã nạp/cập nhật {so_luong} tin từ dataset_mau.json. Tổng tin trong DB: {tong}")
    finally:
        db.dong_ket_noi()


if __name__ == "__main__":
    main()