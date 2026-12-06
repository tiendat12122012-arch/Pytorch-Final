import csv
import json
from pathlib import Path

from database import DB_MAC_DINH, QuanLyCSDLTuyenDung


def doc_du_lieu_sach(file_json: Path, file_csv: Path) -> list[dict]:
    if file_json.exists():
        with file_json.open("r", encoding="utf-8") as f:
            du_lieu = json.load(f)
        if isinstance(du_lieu, list) and len(du_lieu) > 0:
            return du_lieu

    if file_csv.exists():
        with file_csv.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            return [{k: (v if v != "" else None) for k, v in row.items()} for row in reader]

    raise FileNotFoundError("Không tìm thấy tệp dữ liệu sạch (.json hoặc .csv).")


def main():
    thu_muc = Path(__file__).resolve().parent
    file_json = thu_muc / "du_lieu_tuyen_dung_gop_sach.json"
    file_csv = thu_muc / "du_lieu_tuyen_dung_gop_sach.csv"

    danh_sach_tin = doc_du_lieu_sach(file_json, file_csv)
    db = QuanLyCSDLTuyenDung(DB_MAC_DINH)
    try:
        so_luong = db.them_nhieu_tin(danh_sach_tin, ghi_de_neu_trung=True)
        tong = db.dem_so_tin()
        print(f"Đã nạp/cập nhật {so_luong} bản ghi. Tổng số tin trong DB: {tong}")
    finally:
        db.dong_ket_noi()


if __name__ == "__main__":
    main()