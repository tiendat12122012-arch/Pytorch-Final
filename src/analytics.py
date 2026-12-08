import argparse
import html
import json
import re
import sqlite3
from collections import Counter
from contextlib import closing
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from src.cleaner import TY_GIA_VE_USD, TU_DIEN_KY_NANG

THU_MUC = Path(__file__).resolve().parent
NHOM_IT = {'Software & Engineering', 'Data & AI', 'DevOps & IT'}


def doc_du_lieu(duongDan=THU_MUC.parent / 'data' / 'tuyen_dung.db'):
    duongDan = Path(duongDan).resolve()
    if not duongDan.is_file():
        raise FileNotFoundError(duongDan)
    if duongDan.suffix.lower() in {'.db', '.sqlite', '.sqlite3'}:
        with closing(sqlite3.connect(duongDan.as_uri() + '?mode=ro', uri=True)) as db:
            co_view = db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='view' AND name='v_jobs_full'"
            ).fetchone()
            bang_doc = 'v_jobs_full' if co_view else 'jobs'
            duLieu = pd.read_sql_query(f'SELECT * FROM {bang_doc}', db)
    elif duongDan.suffix.lower() == '.json':
        duLieu = pd.read_json(duongDan, convert_dates=False)
    elif duongDan.suffix.lower() == '.csv':
        duLieu = pd.read_csv(duongDan, encoding='utf-8-sig').rename(columns={
            'ID':'id', 'Nguon':'source', 'Vi Tri':'title', 'Cong Ty':'company_name',
            'Nhom Nganh':'category_group', 'Ngay Dang':'publication_date',
            'Dia Diem':'location', 'Ky Nang (Skills)':'skills', 'Link':'url', 'Luong Goc':'salary_raw',
            'Min Salary (USD/nam)':'min_salary_usd', 'Max Salary (USD/nam)':'max_salary_usd'})
    else:
        raise ValueError('Chỉ hỗ trợ SQLite, JSON và CSV.')
    return chuan_hoa(duLieu)


def tach_danh_sach(giaTri):
    if isinstance(giaTri, list):
        return [str(x).strip() for x in giaTri if str(x).strip()]
    if pd.isna(giaTri):
        return []
    return [x.strip() for x in str(giaTri).split('|') if x.strip()]


def ky_nang_it(giaTri):
    ketQua = set()
    for tag in tach_danh_sach(giaTri):
        for ten, mau in TU_DIEN_KY_NANG:
            # Go/JS/TS/ML chỉ nhận dạng nhãn chính xác để tránh khớp từ thông thường.
            if ten in {'Go', 'JavaScript', 'TypeScript', 'Machine Learning'} and tag.casefold() in {'go', 'js', 'ts', 'ml'}:
                if tag.casefold() == {'Go':'go','JavaScript':'js','TypeScript':'ts','Machine Learning':'ml'}[ten]:
                    ketQua.add(ten)
            elif ten == 'Go':
                if tag.casefold() == 'go' or re.search(r'\bgolang\b', tag, re.I):
                    ketQua.add(ten)
            elif re.search(mau, tag, re.I):
                ketQua.add(ten)
    return sorted(ketQua)


def nhom_kinh_nghiem(tieuDe):
    tieuDe = str(tieuDe).lower()
    for nhom, mau in [('Thực tập', r'\b(intern|internship|trainee)\b'),
                      ('Junior', r'\b(junior|jr\d*|entry[- ]level|fresher)\b'),
                      ('Senior', r'\b(senior|sr)\b'),
                      ('Lead/Principal/Staff', r'\b(lead|principal|staff)\b'),
                      ('Mid-level', r'\b(mid[- ]level|intermediate)\b')]:
        if re.search(mau, tieuDe):
            return nhom
    return 'Không xác định'


def chuan_hoa(duLieu):
    duLieu = duLieu.copy()
    for cot in ['id', 'title', 'category_group', 'publication_date']:
        if cot not in duLieu:
            raise ValueError(f'Thiếu cột {cot}')
    duLieu = duLieu.dropna(subset=['id']).drop_duplicates('id').copy()
    def cot(ten, macDinh=None):
        return duLieu[ten] if ten in duLieu else pd.Series(macDinh, index=duLieu.index, dtype=object)
    duLieu['category_group'] = cot('category_group').fillna('Unknown')
    duLieu['source'] = cot('source').fillna('Unknown')
    duLieu['ngay'] = pd.to_datetime(cot('publication_date'), errors='coerce', utc=True, format='mixed').dt.tz_localize(None).dt.normalize()
    duLieu['kinh_nghiem'] = cot('title').map(nhom_kinh_nghiem)
    duLieu['ky_nang_it'] = cot('skills').combine_first(cot('tags')).map(ky_nang_it)
    def dia_diem(dong):
        ds = tach_danh_sach(dong.get('locations')) or tach_danh_sach(dong.get('location')) or tach_danh_sach(dong.get('candidate_required_location'))
        if str(dong.get('is_worldwide', '')).lower() in {'1','true'}:
            return 'Worldwide'
        ds = list(dict.fromkeys(x for x in ds if x.lower() not in {'unknown','none','nan'}))
        return ds[0] if len(ds)==1 else ('Nhiều địa điểm' if ds else 'Không xác định')
    duLieu['dia_diem'] = duLieu.apply(dia_diem, axis=1) if len(duLieu) else pd.Series(dtype=str)
    # Berlin là địa danh thành phố có ghi trực tiếp trong bộ mẫu; không suy thành phố từ quốc gia.
    duLieu['thanh_pho'] = cot('city').combine_first(cot('thanh_pho')).fillna('').astype(str).str.strip()
    duLieu.loc[(duLieu['thanh_pho'] == '') & duLieu['dia_diem'].str.casefold().eq('berlin'), 'thanh_pho'] = 'Berlin'
    def luong(dong):
        # Ưu tiên trường USD/năm có sẵn, nhưng loại tiền tệ gốc không hỗ trợ.
        tienTe = str(dong.get('salary_currency') or dong.get('currency') or '').upper().strip()
        if tienTe in {'', 'NAN', 'NONE'}:
            # CSV mẫu không giữ cột tiền tệ, lấy mã ISO từ chuỗi lương gốc nếu có.
            ma = re.search(r'\b([A-Z]{3})\s*/\s*(?:year|month|hour)\b', str(dong.get('salary_raw','')))
            if ma:
                tienTe = ma.group(1)
        if tienTe not in {'', 'NAN', 'NONE'} and tienTe not in TY_GIA_VE_USD:
            return None
        def so(x):
            try:
                x = float(x)
                return x if 0 < x < float('inf') else None
            except (TypeError, ValueError):
                return None
        ds = [so(dong.get(k)) for k in ('min_salary_usd','max_salary_usd')]
        ds = [x for x in ds if x is not None]
        if not ds:
            chuKy = str(dong.get('salary_period','')).lower()
            if tienTe not in TY_GIA_VE_USD or chuKy not in {'hour','month','year'}:
                return None
            ds = [so(dong.get('salary_min', dong.get('min_salary'))), so(dong.get('salary_max', dong.get('max_salary')))]
            ds = [x * TY_GIA_VE_USD[tienTe] * {'hour':2080,'month':12,'year':1}[chuKy] for x in ds if x is not None]
        return sum(ds)/len(ds) if ds else None
    duLieu['luong_usd_nam'] = pd.to_numeric(duLieu.apply(luong, axis=1), errors='coerce') if len(duLieu) else pd.Series(dtype=float)
    return duLieu


def thong_ke_ky_nang(duLieu):
    dem = Counter(kyNang for ds in duLieu['ky_nang_it'] for kyNang in ds)
    return pd.DataFrame(sorted(dem.items(), key=lambda x:(-x[1],x[0])), columns=['ky_nang','so_tin'])


def tinh_kpi(duLieu):
    kyNang = thong_ke_ky_nang(duLieu)
    diaDiem = duLieu.loc[~duLieu['dia_diem'].isin(['Nhiều địa điểm','Worldwide','Không xác định']), 'dia_diem'].value_counts()
    luong = duLieu['luong_usd_nam'].dropna()
    thanhPho = duLieu.loc[duLieu['thanh_pho'].ne(''), 'thanh_pho'].value_counts()
    return {'tong_tin':len(duLieu), 'so_tin_co_luong':len(luong),
            'luong_trung_binh_usd_nam':float(luong.mean()) if len(luong) else None,
            'ky_nang_hot':kyNang.iloc[0]['ky_nang'] if len(kyNang) else None,
            'so_tin_ky_nang_hot':int(kyNang.iloc[0]['so_tin']) if len(kyNang) else 0,
            'dia_diem_top':str(diaDiem.index[0]) if len(diaDiem) else None,
            'so_tin_dia_diem_top':int(diaDiem.iloc[0]) if len(diaDiem) else 0,
            'thanh_pho_top':str(thanhPho.index[0]) if len(thanhPho) else None,
            'so_tin_thanh_pho_top':int(thanhPho.iloc[0]) if len(thanhPho) else 0,
            'so_tin_co_thanh_pho':int(thanhPho.sum()), 'so_tin_co_ngay':int(duLieu['ngay'].notna().sum())}


def tao_bieu_do(duLieu):
    kyNang = thong_ke_ky_nang(duLieu).head(15)
    luong = duLieu.dropna(subset=['luong_usd_nam'])
    diaDiem = duLieu['dia_diem'].value_counts().rename_axis('dia_diem').reset_index(name='so_tin')
    theoNgay = duLieu.dropna(subset=['ngay']).groupby('ngay').size().rename('so_tin').reset_index()
    def trong(tieuDe):
        hinh = go.Figure(); hinh.update_layout(title=tieuDe); hinh.add_annotation(text='Không có dữ liệu phù hợp', x=.5,y=.5,xref='paper',yref='paper',showarrow=False); return hinh
    def box(cot, tieuDe):
        return px.box(luong, x='luong_usd_nam', y=cot, points='all', hover_data=['title','source'], title=tieuDe, labels={'luong_usd_nam':'USD/năm',cot:'Nhóm'}) if len(luong) else trong(tieuDe)
    hinh = [px.bar(kyNang.sort_values('so_tin'), x='so_tin',y='ky_nang',orientation='h',title='Top 15 kỹ năng CNTT',labels={'so_tin':'Số tin','ky_nang':'Kỹ năng'}) if len(kyNang) else trong('Top kỹ năng CNTT'),
            box('category_group','Phân bố lương theo nhóm vị trí'),
            box('kinh_nghiem','Phân bố lương theo cấp bậc suy ra từ tiêu đề'),
            px.scatter(luong, x='luong_usd_nam', y='category_group', color='category_group', hover_name='title', hover_data=['source','kinh_nghiem'], title='Mức lương từng tin tuyển dụng (rê chuột để xem vị trí)', labels={'luong_usd_nam':'USD/năm','category_group':'Nhóm vị trí'}) if len(luong) else trong('Mức lương từng tin tuyển dụng'),
            px.pie(diaDiem,names='dia_diem',values='so_tin',hole=.45,title='Tỷ trọng tin theo địa điểm (mỗi tin một nhóm)') if len(diaDiem) else trong('Tỷ trọng theo địa điểm'),
            px.line(theoNgay,x='ngay',y='so_tin',markers=True,title='Số tin theo ngày đăng',labels={'ngay':'Ngày đăng','so_tin':'Số tin'}) if len(theoNgay) else trong('Số tin theo ngày đăng')]
    for bieuDo in hinh:
        bieuDo.update_layout(template='plotly_white', margin=dict(l=30,r=25,t=65,b=40), font=dict(family='Arial'), height=460)
    if len(theoNgay)==1:
        hinh[-1].add_annotation(text='Chỉ có một ngày dữ liệu; chưa thể kết luận xu hướng.',x=.5,y=.95,xref='paper',yref='paper',showarrow=False)
    return hinh


def xuat_dashboard(duLieu, duongDan, tenPhamVi='Toàn bộ tin'):
    kpi = tinh_kpi(duLieu)
    luong = kpi['luong_trung_binh_usd_nam']
    cards = [('Tổng tin',str(kpi['tong_tin'])),('Lương trung bình',f'{luong:,.2f} USD/năm' if luong is not None else 'Không có dữ liệu'),('Kỹ năng CNTT nổi bật',str(kpi['ky_nang_hot'] or 'Không có dữ liệu')),('Thành phố có ghi nhận',f"{kpi['thanh_pho_top']} ({kpi['so_tin_thanh_pho_top']} tin) – dữ liệu thiếu" if kpi['thanh_pho_top'] else 'Không đủ dữ liệu'),('Địa điểm đơn phổ biến nhất',str(kpi['dia_diem_top'] or 'Không có dữ liệu'))]
    noiDung = ''.join(f'<div class="card"><small>{html.escape(a)}</small><strong>{html.escape(b)}</strong></div>' for a,b in cards)
    bieuDo = ''.join(fig.to_html(full_html=False,include_plotlyjs=True if i==0 else False,config={'responsive':True,'displaylogo':False}) for i,fig in enumerate(tao_bieu_do(duLieu)))
    trang = f'''<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Analytics tuyển dụng</title><style>body{{font:16px Arial,sans-serif;background:#f4f6fa;color:#17263d;margin:0;padding:24px}}main{{max-width:1200px;margin:auto}}.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px}}.card{{background:white;border:1px solid #dce3ec;border-radius:10px;padding:18px}}strong{{display:block;font-size:21px;margin-top:10px}}.plotly-graph-div{{margin-top:16px;border-radius:8px;overflow:hidden}}p{{line-height:1.5}}</style></head><body><main><h1>Phân tích dữ liệu tuyển dụng</h1><p>Phạm vi: {html.escape(tenPhamVi)}. Số tin có lương quy đổi hợp lệ: {kpi['so_tin_co_luong']}/{kpi['tong_tin']}.</p><div class="cards">{noiDung}</div><p> Lương là trung điểm khoảng lương USD/năm; không thay lương thiếu bằng 0. Cấp bậc chỉ suy từ tiêu đề, không phải số năm kinh nghiệm. Địa điểm gồm quốc gia/khu vực; tin nhiều địa điểm được gom riêng. Kỹ năng CNTT dựa trên từ điển cleaner.py. Chỉ ghi nhận thành phố có trường city/thanh_pho hoặc địa danh Berlin đã xác định trong mẫu; không suy thành phố từ quốc gia. Không đủ dữ liệu để kết luận thành phố tuyển nhiều nhất toàn thị trường.</p>{bieuDo}</main></body></html>'''
    duongDan = Path(duongDan); duongDan.parent.mkdir(parents=True,exist_ok=True); duongDan.write_text(trang,encoding='utf-8')
    return kpi


def main():
    parser = argparse.ArgumentParser(description='Phân tích dữ liệu tuyển dụng')
    parser.add_argument('--data',type=Path,default=THU_MUC/'tuyen_dung.db')
    parser.add_argument('--it-only',action='store_true',help='Chỉ lấy ba nhóm CNTT theo category_group')
    parser.add_argument('--output',type=Path,default=THU_MUC/'dashboard.html')
    args=parser.parse_args()
    duLieu=doc_du_lieu(args.data)
    if args.it_only:
        duLieu=duLieu[duLieu['category_group'].isin(NHOM_IT)].copy()
    print(json.dumps(xuat_dashboard(duLieu,args.output,'Ba nhóm CNTT' if args.it_only else 'Toàn bộ tin'),ensure_ascii=False,indent=2))
    print('Đã lưu:',args.output)

if __name__=='__main__':
    main()
