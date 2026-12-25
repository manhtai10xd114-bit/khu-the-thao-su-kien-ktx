#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_shop_drawings.py — Bộ Hồ Sơ Bản Vẽ Thi Công (Shop Drawings) Chuẩn TCVN (8 Tờ A3)
Công trình: KHU THỂ THAO & QUẢNG TRƯỜNG SỰ KIỆN KTX ĐHQG-HCM (Quy mô 130m × 76m)
Xuất:
  - 08 file .dxf chuẩn TCVN (KT-01..KT-05, KC-01..KC-02, ME-01)
  - 01 file tổng hợp in ngay A3: KhuTheThao_SuKien_KTX_130x76m_FULL_8BanVe_1File.dxf
  - 08 ảnh kiểm tra PNG + 01 bộ hồ sơ PDF nhiều trang A3 + Báo cáo QA 0 lỗi
"""

import math
import sys
from pathlib import Path
from ezdxf.enums import TextEntityAlignment

from tcvn_cad_core import TCVNDrawingBuilder, audit_dxf, render_dxf_to_png
from gop_a3_in_ngay import merge_dxf_to_a3

OUT_DIR = Path(__file__).resolve().parent / "output"
PROJ = "KHU THỂ THAO & QUẢNG TRƯỜNG SỰ KIỆN KTX ĐHQG-HCM (130×76m)"


def rounded_rect_pts(cx, cy, hx, hy, r, segs=6):
    pts = []
    corners = [
        (cx + hx - r, cy + hy - r, 0.0, math.pi / 2),
        (cx - hx + r, cy + hy - r, math.pi / 2, math.pi),
        (cx - hx + r, cy - hy + r, math.pi, math.pi * 1.5),
        (cx + hx - r, cy - hy + r, math.pi * 1.5, math.pi * 2),
    ]
    for kx, ky, a0, a1 in corners:
        for i in range(segs + 1):
            a = a0 + (a1 - a0) * (i / segs)
            pts.append((kx + r * math.cos(a), ky + r * math.sin(a)))
    return pts


def u_track_pts_horiz(ox, cy, off_mm, segs=8):
    """
    Đường chạy 4 làn dạng chữ U nằm ngang (Nam bên trái X=ox, Bắc sân khấu bên phải X=ox+130000).
    Tâm bo góc SW/NW ở X = ox + 13500, Y = cy ± 24500, bán kính trong R0 = 4500.
    """
    r = 4500.0 + off_mm
    cx_s = ox + 13500.0
    cy_bot = cy - 24500.0
    cy_top = cy + 24500.0
    x_north = ox + 102500.0  # Dừng gọn trước mái che trạm sạc
    pts = [(x_north, cy_top + r), (cx_s, cy_top + r)]
    # Góc trên-trái (pi/2 -> pi)
    for i in range(1, segs + 1):
        a = math.pi / 2 + (math.pi / 2) * (i / segs)
        pts.append((cx_s + r * math.cos(a), cy_top + r * math.sin(a)))
    # Góc dưới-trái (pi -> 3pi/2)
    for i in range(0, segs + 1):
        a = math.pi + (math.pi / 2) * (i / segs)
        pts.append((cx_s + r * math.cos(a), cy_bot + r * math.sin(a)))
    pts.append((x_north, cy_bot - r))
    return pts


def draw_master_base_1_500(b: TCVNDrawingBuilder, ox: float, oy: float, is_mep: bool = False):
    """Vẽ nền mặt bằng tổng thể 130,000 × 76,000 mm (Nam bên trái, Bắc sân khấu bên phải)."""
    L, W = 130000.0, 76000.0
    cy = oy + W / 2.0
    road_w = 8000.0

    # 1. Đường nhựa bao quanh 4 phía (2 làn)
    b.add_rect(ox - road_w, oy - road_w, L + 2 * road_w, W + 2 * road_w, layer="3_THAY")
    # Tim đường đứt nét
    b.add_line((ox - road_w, oy - road_w / 2), (ox + L + road_w, oy - road_w / 2), layer="1_TRUC", linetype="DASHED")
    b.add_line((ox - road_w, oy + W + road_w / 2), (ox + L + road_w, oy + W + road_w / 2), layer="1_TRUC", linetype="DASHED")
    b.add_line((ox - road_w / 2, oy - road_w), (ox - road_w / 2, oy + W + road_w), layer="1_TRUC", linetype="DASHED")
    b.add_line((ox + L + road_w / 2, oy - road_w), (ox + L + road_w / 2, oy + W + road_w), layer="1_TRUC", linetype="DASHED")

    # 2. Đảo quy hoạch 130m × 76m (bó vỉa vỉa hè bo góc R=6200)
    isl_pts = rounded_rect_pts(ox + L / 2, cy, L / 2, W / 2, 6200.0, 6)
    b.add_closed_poly(isl_pts, layer="2_TUONG" if not is_mep else "3_THAY")

    # 3. Đường chạy Tartan đỏ 4 làn dạng chữ U (rộng 4,800mm)
    in_pts = u_track_pts_horiz(ox, cy, 0.0, 8)
    out_pts = u_track_pts_horiz(ox, cy, 4800.0, 8)
    track_poly = in_pts + list(reversed(out_pts))
    b.add_closed_poly(track_poly, layer="2_TUONG" if not is_mep else "3_THAY")
    if not is_mep:
        b.add_hatch_poly(track_poly, pattern="ANSI31", scale=650.0, angle=0.0)
        for lane in (1200.0, 2400.0, 3600.0):
            b.add_open_poly(u_track_pts_horiz(ox, cy, lane, 8), layer="3_THAY", linetype="DASHED")

    # 4. Sân bóng đá cỏ nhân tạo (29m dài theo X × 50m rộng theo Y -> X: ox+14000..43000, Y: cy±25000)
    fx0, fx1 = ox + 14000.0, ox + 43000.0
    fy0, fy1 = cy - 25000.0, cy + 25000.0
    b.add_rect(fx0, fy0, fx1 - fx0, fy1 - fy0, layer="2_TUONG" if not is_mep else "3_THAY")
    # Vạch sân bóng chuẩn (25.6m × 46.0m)
    px0, px1, py0, py1 = fx0 + 1700.0, fx1 - 1700.0, fy0 + 2000.0, fy1 - 2000.0
    b.add_rect(px0, py0, px1 - px0, py1 - py0, layer="3_THAY")
    b.add_line((px0, cy), (px1, cy), layer="3_THAY")
    b.add_circle(((px0 + px1) / 2, cy), 4600.0, layer="3_THAY")
    # Vùng cấm địa 2 đầu (Y trên & Y dưới)
    b.add_rect((px0 + px1) / 2 - 7400.0, py0, 14800.0, 7600.0, layer="3_THAY")
    b.add_rect((px0 + px1) / 2 - 7400.0, py1 - 7600.0, 14800.0, 7600.0, layer="3_THAY")

    # Dải bồn hoa phân cách (X: ox+43000..46000)
    b.add_rect(ox + 43400.0, fy0, 2200.0, 50000.0, layer="3_THAY")
    if not is_mep:
        b.add_hatch_rect(ox + 43400.0, fy0, 2200.0, 50000.0, pattern="NET", scale=450.0)

    # 5. Sân đa năng xanh dương (30m × 50m -> X: ox+46000..76000, Y: cy±25000)
    cx0, cx1 = ox + 46000.0, ox + 76000.0
    b.add_rect(cx0, fy0, cx1 - cx0, fy1 - fy0, layer="2_TUONG" if not is_mep else "3_THAY")
    # Biên trong sân đa năng + 2 đầu bóng rổ + khu giữa bóng chuyền/cầu lông
    b.add_rect(cx0 + 1400.0, fy0 + 1500.0, 27200.0, 47000.0, layer="3_THAY")
    b.add_line((cx0 + 1400.0, cy), (cx1 - 1400.0, cy), layer="3_THAY")
    b.add_circle(((cx0 + cx1) / 2, cy), 2600.0, layer="3_THAY")
    # Vùng ném bóng rổ 2 đầu (Y dưới & Y trên)
    b.add_rect((cx0 + cx1) / 2 - 2600.0, fy0 + 1500.0, 5200.0, 6200.0, layer="3_THAY")
    b.add_rect((cx0 + cx1) / 2 - 2600.0, fy1 - 7700.0, 5200.0, 6200.0, layer="3_THAY")
    # Khu bóng chuyền/cầu lông giữa
    b.add_rect((cx0 + cx1) / 2 - 11500.0, cy - 8800.0, 23000.0, 17600.0, layer="3_THAY")

    # 6. Khán đài bậc thang 7 cấp (X: ox+90000..102250, Y: cy±11200) — 1 khung bao + 6 nét chia tránh trùng cạnh
    b.add_rect(ox + 90000.0, cy - 11200.0, 12250.0, 22400.0, layer="3_THAY")
    for t in range(1, 7):
        tx = ox + 90000.0 + t * 1750.0
        b.add_line((tx, cy - 11200.0), (tx, cy + 11200.0), layer="3_THAY")
    # Lối cầu thang giữa khán đài (2 nét ngang biên hành lang)
    b.add_line((ox + 90000.0, cy - 1800.0), (ox + 102250.0, cy - 1800.0), layer="3_THAY")
    b.add_line((ox + 90000.0, cy + 1800.0), (ox + 102250.0, cy + 1800.0), layer="3_THAY")

    # 7. Sân khấu mái vòm ĐHQG-HCM (12.5m × 23.5m -> X: ox+110200..122700, Y: cy±11750)
    b.add_rect(ox + 110200.0, cy - 11750.0, 12500.0, 23500.0, layer="2_TUONG")
    if not is_mep:
        b.add_hatch_rect(ox + 110200.0, cy - 11750.0, 12500.0, 23500.0, pattern="ANSI31", scale=700.0)
    # Đường mái vòm
    b.add_rect(ox + 110500.0, cy - 12200.0, 12000.0, 24400.0, layer="3_THAY", linetype="DASHED")

    # 8. 02 Khối nhà WC (6.6m × 10.6m tại X: ox+115200..121800, Y: cy±24200)
    for sy in (-1, 1):
        wy = cy + sy * 24200.0 - 5300.0
        b.add_rect(ox + 115200.0, wy, 6600.0, 10600.0, layer="2_TUONG")
        if not is_mep:
            b.add_hatch_rect(ox + 115200.0, wy, 6600.0, 10600.0, pattern="AR-CONC", scale=350.0)

    # 9. 02 Mái che Trạm sạc xe máy điện (4.4m × 11.4m tại X: ox+104000..108400, Y: cy±27500)
    for sy in (-1, 1):
        ey = cy + sy * 27500.0 - 5700.0
        b.add_rect(ox + 104000.0, ey, 4400.0, 11400.0, layer="2_TUONG" if not is_mep else "3_THAY")
        # Biển hiệu trạm sạc
        b.add_rect(ox + 94000.0, cy + sy * 24800.0 - 2700.0, 800.0, 5400.0, layer="3_THAY")

    # 10. 02 Cụm biểu tượng KTX&ĐTĐH (tròn D=6.6m tại X: ox+101500, Y: cy±16200)
    for sy in (-1, 1):
        b.add_circle((ox + 101500.0, cy + sy * 16200.0), 3300.0, layer="3_THAY")
        b.add_rect(ox + 101200.0, cy + sy * 16200.0 - 2500.0, 600.0, 5000.0, layer="2_TUONG")


def build_kt01() -> Path:
    """KT-01: Mặt bằng tổng thể & Định vị công trình 130m × 76m (1:500)."""
    b = TCVNDrawingBuilder(
        scale=500,
        drawing_code="KT-01",
        drawing_title="MẶT BẰNG TỔNG THỂ & ĐỊNH VỊ",
        project_name=PROJ,
        subtitle="QUY MÔ 130.0m × 76.0m (9,880 m²) - HỆ TRỤC & ĐƯỜNG CẮT",
    )
    b.add_tcvn_a3_frame()

    ox, oy = 31000.0, 49000.0
    L, W = 130000.0, 76000.0
    cy = oy + W / 2.0
    draw_master_base_1_500(b, ox, oy, is_mep=False)

    # Hệ trục ngang (1..8 theo chiều dài 130m)
    xs_grid = [
        (ox, "1"),
        (ox + 14000.0, "2"),
        (ox + 43000.0, "3"),
        (ox + 46000.0, "4"),
        (ox + 76000.0, "5"),
        (ox + 90000.0, "6"),
        (ox + 110200.0, "7"),
        (ox + 130000.0, "8"),
    ]
    for xg, lbl in xs_grid:
        b.add_line((xg, oy - 10000.0), (xg, oy + W + 10000.0), layer="1_TRUC", linetype="CENTER")
        b.add_grid_bubble((xg, oy + W + 12000.0), lbl, radius_paper=3.4)

    # Hệ trục đứng (A..E theo chiều rộng 76m)
    ys_grid = [
        (oy, "A"),
        (oy + 13000.0, "B"),
        (cy, "C"),
        (oy + W - 13000.0, "D"),
        (oy + W, "E"),
    ]
    for yg, lbl in ys_grid:
        b.add_line((ox - 11000.0, yg), (ox + L + 10000.0, yg), layer="1_TRUC", linetype="CENTER")
        b.add_grid_bubble((ox - 13000.0, yg), lbl, radius_paper=3.4)

    # 3 lớp Dimension ngang (dưới — nằm trọn phía trên khung tên y=21,000)
    b.add_dim_chain_h([x for x, _ in xs_grid], oy - 8000.0, oy - 13000.0)
    b.add_dim_h(ox, ox + 43000.0, oy - 8000.0, oy - 18500.0)
    b.add_dim_h(ox + 43000.0, ox + 76000.0, oy - 8000.0, oy - 18500.0)
    b.add_dim_h(ox + 76000.0, ox + 130000.0, oy - 8000.0, oy - 18500.0)
    b.add_dim_h(ox, ox + L, oy - 8000.0, oy - 24000.0)

    # 3 lớp Dimension đứng (bên trái)
    b.add_dim_chain_v([y for y, _ in ys_grid], ox - 8000.0, ox - 18500.0)
    b.add_dim_v(oy, oy + W, ox - 8000.0, ox - 24500.0)

    # Ký hiệu các đường cắt A-A, B-B, C-C, D-D
    b.add_section_marker((ox - 5000.0, cy), (ox + L + 5000.0, cy), "A", arrow_dir="left")
    b.add_section_marker((ox + 28500.0, oy - 4000.0), (ox + 28500.0, oy + W + 4000.0), "B", arrow_dir="left")
    b.add_section_marker((ox + 61000.0, oy - 4000.0), (ox + 61000.0, oy + W + 4000.0), "C", arrow_dir="left")
    b.add_section_marker((ox + 116500.0, oy - 4000.0), (ox + 116500.0, oy + W + 4000.0), "D", arrow_dir="left")

    # Ghi tên từng hạng mục chính (căn giữa thoáng, không chồng chữ)
    b.add_text("SÂN BÓNG ĐÁ CỎ NHÂN TẠO", (ox + 28500.0, cy + 12000.0), height_paper_mm=2.1)
    b.add_text("50.0×29.0m (+0.350)", (ox + 28500.0, cy + 7500.0), height_paper_mm=1.7)
    b.add_text("SÂN ĐA NĂNG ACRYLIC", (ox + 61000.0, cy + 14500.0), height_paper_mm=2.1)
    b.add_text("50.0×30.0m (+0.350)", (ox + 61000.0, cy + 10000.0), height_paper_mm=1.7)
    b.add_text("KHÁN ĐÀI 7 CẤP", (ox + 96000.0, cy + 6800.0), height_paper_mm=1.8)
    b.add_text("SÂN KHẤU", (ox + 116400.0, cy + 4500.0), height_paper_mm=2.0)
    b.add_text("ĐHQG-HCM", (ox + 116400.0, cy - 2500.0), height_paper_mm=1.8)
    b.add_text("WC-01", (ox + 118500.0, cy + 24200.0), height_paper_mm=1.7)
    b.add_text("WC-02", (ox + 118500.0, cy - 24200.0), height_paper_mm=1.7)
    b.add_text("TRẠM SẠC 1", (ox + 106200.0, cy + 35500.0), height_paper_mm=1.5)
    b.add_text("TRẠM SẠC 2", (ox + 106200.0, cy - 35500.0), height_paper_mm=1.5)
    b.add_text("ĐƯỜNG CHẠY TARTAN ĐỎ 4 LÀN (R=4.8m)", (ox + 58000.0, oy + 11200.0), height_paper_mm=1.6)

    # Cột bảng tổng hợp bên phải (X: 171,500..203,000, Y: 44,000..136,000)
    tx = 172000.0
    # Hoa gió Bắc (hướng Bắc sang phải theo trục 1->8)
    b.add_circle((tx + 15000.0, 128000.0), 4200.0, layer="3_THAY")
    b.add_line((tx + 10800.0, 128000.0), (tx + 19200.0, 128000.0), layer="2_TUONG")
    b.add_text("BẮC (N)", (tx + 15000.0, 134800.0), height_paper_mm=2.0, layer="0_KHUNG")

    b.add_text("BẢNG CƠ CẤU SỬ DỤNG ĐẤT", (tx + 15500.0, 117500.0), height_paper_mm=2.0, layer="0_KHUNG")
    rows = [
        ("Tổng diện tích đảo", "9,880 m²"),
        ("Sân bóng đá 50×29m", "1,450 m²"),
        ("Sân đa năng 50×30m", "1,500 m²"),
        ("Đường chạy đỏ 4 làn", "1,320 m²"),
        ("Quảng trường & vỉa hè", "3,680 m²"),
        ("Sân khấu mái vòm", "294 m²"),
        ("02 Nhà WC công cộng", "140 m²"),
        ("02 Trạm sạc EV", "100 m²"),
        ("Cây xanh & bồn hoa", "1,396 m²"),
    ]
    b.add_rect(tx, 60000.0, 31000.0, 54000.0, layer="0_KHUNG")
    for idx, (k, v) in enumerate(rows):
        yy = 111000.0 - idx * 5800.0
        b.add_line((tx, yy - 2900.0), (tx + 31000.0, yy - 2900.0), layer="3_THAY")
        b.add_text(k, (tx + 1000.0, yy), height_paper_mm=1.55, align=TextEntityAlignment.MIDDLE_LEFT)
        b.add_text(v, (tx + 30000.0, yy), height_paper_mm=1.55, align=TextEntityAlignment.MIDDLE_RIGHT)

    # Ghi chú chung dưới-trái
    b.add_text("GHI CHÚ: 1. Cao độ ±0.000 tương ứng mặt đường nhựa hiện hữu.", (16000.0, 12000.0), height_paper_mm=1.7, align=TextEntityAlignment.MIDDLE_LEFT)
    b.add_text("2. Toàn bộ kích thước ghi bằng milimet (mm), cao độ ghi bằng mét (m).", (16000.0, 8200.0), height_paper_mm=1.7, align=TextEntityAlignment.MIDDLE_LEFT)

    out = OUT_DIR / "01_KT01_MatBang_TongThe.dxf"
    b.save(out)
    return out


def build_kt02() -> Path:
    """KT-02: Mặt cắt dọc A-A (130m) & Mặt cắt ngang B-B, C-C (76m) (1:500)."""
    b = TCVNDrawingBuilder(
        scale=500,
        drawing_code="KT-02",
        drawing_title="MẶT CẮT DỌC A-A & NGANG B-B, C-C",
        project_name=PROJ,
        subtitle="CAO ĐỘ THIẾT KẾ, ĐỘ DỐC THOÁT NƯỚC & KHÔNG GIAN TOÀN KHU",
    )
    b.add_tcvn_a3_frame()

    # === 1. MẶT CẮT DỌC A-A (L = 130,000 mm) ===
    ox, y0 = 32000.0, 102000.0
    L = 130000.0
    b.add_text("MẶT CẮT DỌC A-A (TỶ LỆ 1:500)", (ox + L / 2, 136500.0), height_paper_mm=2.6, layer="0_KHUNG")

    # Nền đất tự nhiên + đường nhựa 2 đầu
    b.add_rect(ox - 8000.0, y0 - 2400.0, L + 16000.0, 2400.0, layer="2_TUONG")
    b.add_hatch_rect(ox - 8000.0, y0 - 2400.0, L + 16000.0, 2400.0, pattern="EARTH", scale=550.0)
    # Nền đảo + sân thể thao
    b.add_rect(ox, y0, L, 350.0, layer="2_TUONG")
    # Sân bóng đá (ox+14000..43000), bồn hoa (43400..45600), Sân đa năng (46000..76000)
    b.add_rect(ox + 43400.0, y0 + 350.0, 2200.0, 500.0, layer="2_TUONG")
    # Cột đèn pha H=7.8m (tại ox+28500, ox+61000)
    for lx in (ox + 28500.0, ox + 61000.0):
        b.add_line((lx, y0 + 350.0), (lx, y0 + 8150.0), layer="3_THAY")
        b.add_rect(lx - 600.0, y0 + 7950.0, 1200.0, 350.0, layer="3_THAY")
    # Khung thành sân bóng & Trụ bóng rổ + lưới giữa
    b.add_rect(ox + 15700.0, y0 + 350.0, 1700.0, 2250.0, layer="3_THAY")
    b.add_rect(ox + 40000.0, y0 + 350.0, 1700.0, 2250.0, layer="3_THAY")
    b.add_line((ox + 61000.0, y0 + 350.0), (ox + 61000.0, y0 + 2600.0), layer="3_THAY")
    # Khán đài bậc thang 7 cấp (ox+90000..102250, cao +0.25 -> +1.79m)
    kd_pts = [(ox + 90000.0, y0 + 250.0)]
    for t in range(7):
        x_a = ox + 90000.0 + t * 1750.0
        z_a = y0 + 250.0 + (t + 1) * 220.0
        kd_pts.append((x_a, z_a))
        kd_pts.append((x_a + 1750.0, z_a))
    kd_pts.append((ox + 102250.0, y0 + 250.0))
    b.add_closed_poly(kd_pts, layer="2_TUONG")
    b.add_hatch_poly(kd_pts, pattern="AR-CONC", scale=350.0)

    # Sân khấu mái vòm ĐHQG-HCM (ox+110200..122700, sàn +1.650, mái đỉnh +12.850)
    b.add_rect(ox + 110200.0, y0 + 250.0, 12500.0, 1400.0, layer="2_TUONG")
    b.add_hatch_rect(ox + 110200.0, y0 + 250.0, 12500.0, 1400.0, pattern="AR-CONC", scale=350.0)
    # Khung giàn trụ + mái vòm (cắt dọc: thấy hình chiếu vòm cao +12.850)
    b.add_rect(ox + 111000.0, y0 + 1650.0, 1200.0, 7500.0, layer="2_TUONG")
    b.add_rect(ox + 120500.0, y0 + 1650.0, 1200.0, 7500.0, layer="2_TUONG")
    b.add_rect(ox + 110200.0, y0 + 9150.0, 12500.0, 3700.0, layer="2_TUONG")
    # Màn hình LED cắt qua
    b.add_rect(ox + 119200.0, y0 + 2350.0, 500.0, 6400.0, layer="2_TUONG")

    # Trục & Dim cho A-A
    xs_aa = [ox, ox + 14000.0, ox + 43000.0, ox + 46000.0, ox + 76000.0, ox + 90000.0, ox + 110200.0, ox + 130000.0]
    for idx, xg in enumerate(xs_aa, 1):
        b.add_line((xg, y0 - 4500.0), (xg, y0 + 17500.0), layer="1_TRUC", linetype="CENTER")
        b.add_grid_bubble((xg, y0 + 19500.0), str(idx), radius_paper=3.2)
    b.add_dim_chain_h(xs_aa, y0 - 2400.0, y0 - 7500.0)
    b.add_dim_h(ox, ox + L, y0 - 2400.0, y0 - 13500.0)

    # Cao độ trên mặt cắt A-A
    b.add_elevation_mark(ox - 4000.0, y0, "±0.000", direction="left")
    b.add_elevation_mark(ox + 28500.0, y0 + 350.0, "+0.350", direction="right")
    b.add_elevation_mark(ox + 96000.0, y0 + 1790.0, "+1.790", direction="left")
    b.add_elevation_mark(ox + 123200.0, y0 + 1650.0, "+1.650", direction="right")
    b.add_elevation_mark(ox + 123200.0, y0 + 12850.0, "+12.850", direction="right")

    # === 2. MẶT CẮT NGANG B-B (W = 76,000 mm — QUA SÂN BÓNG ĐÁ & ĐƯỜNG CHẠY) ===
    bx, by0 = 26000.0, 52000.0
    W = 76000.0
    b.add_text("MẶT CẮT NGANG B-B - SÂN BÓNG ĐÁ (1:500)", (bx + W / 2, 76500.0), height_paper_mm=2.3, layer="0_KHUNG")
    b.add_rect(bx - 5000.0, by0 - 2200.0, W + 10000.0, 2200.0, layer="2_TUONG")
    b.add_hatch_rect(bx - 5000.0, by0 - 2200.0, W + 10000.0, 2200.0, pattern="EARTH", scale=550.0)
    b.add_rect(bx, by0, W, 350.0, layer="2_TUONG")
    # 02 Khung thành + 02 cột đèn pha
    b.add_rect(bx + 15000.0, by0 + 350.0, 1700.0, 2250.0, layer="3_THAY")
    b.add_rect(bx + W - 16700.0, by0 + 350.0, 1700.0, 2250.0, layer="3_THAY")
    for lx in (bx + 11500.0, bx + W - 11500.0):
        b.add_line((lx, by0 + 350.0), (lx, by0 + 8150.0), layer="3_THAY")
        b.add_rect(lx - 500.0, by0 + 7950.0, 1000.0, 350.0, layer="3_THAY")
    xs_bb = [bx, bx + 4000.0, bx + 8800.0, bx + 13000.0, bx + 63000.0, bx + 67200.0, bx + 72000.0, bx + W]
    b.add_dim_chain_h(xs_bb, by0 - 2200.0, by0 - 7000.0)
    b.add_dim_h(bx, bx + W, by0 - 2200.0, by0 - 12500.0)
    b.add_elevation_mark(bx - 2000.0, by0, "±0.000", direction="left")
    b.add_elevation_mark(bx + W + 1000.0, by0 + 8150.0, "+8.150", direction="right")
    b.add_text("i=0.5% <- ĐỈNH SÂN (+0.350) -> i=0.5%", (bx + W / 2, by0 + 5200.0), height_paper_mm=1.65)

    # === 3. MẶT CẮT NGANG C-C (W = 76,000 mm — QUA SÂN ĐA NĂNG XANH DƯƠNG) ===
    cx, cy0 = 122000.0, 52000.0
    b.add_text("MẶT CẮT NGANG C-C - SÂN ĐA NĂNG (1:500)", (cx + W / 2, 76500.0), height_paper_mm=2.3, layer="0_KHUNG")
    b.add_rect(cx - 5000.0, cy0 - 2200.0, W + 10000.0, 2200.0, layer="2_TUONG")
    b.add_hatch_rect(cx - 5000.0, cy0 - 2200.0, W + 10000.0, 2200.0, pattern="EARTH", scale=550.0)
    b.add_rect(cx, cy0, W, 350.0, layer="2_TUONG")
    # 02 Trụ bóng rổ + Lưới giữa + 02 cột đèn pha
    for hx, d in ((cx + 14200.0, 1), (cx + W - 14200.0, -1)):
        b.add_line((hx, cy0 + 350.0), (hx, cy0 + 3950.0), layer="3_THAY")
        b.add_line((hx, cy0 + 3600.0), (hx + d * 2100.0, cy0 + 3600.0), layer="3_THAY")
        b.add_rect(hx + d * 2100.0 - 100.0, cy0 + 3050.0, 200.0, 1050.0, layer="3_THAY")
    b.add_line((cx + W / 2, cy0 + 350.0), (cx + W / 2, cy0 + 2600.0), layer="3_THAY")
    for lx in (cx + 11500.0, cx + W - 11500.0):
        b.add_line((lx, cy0 + 350.0), (lx, cy0 + 8150.0), layer="3_THAY")
        b.add_rect(lx - 500.0, cy0 + 7950.0, 1000.0, 350.0, layer="3_THAY")
    xs_cc = [cx, cx + 4000.0, cx + 8800.0, cx + 13000.0, cx + 63000.0, cx + 67200.0, cx + 72000.0, cx + W]
    b.add_dim_chain_h(xs_cc, cy0 - 2200.0, cy0 - 7000.0)
    b.add_dim_h(cx, cx + W, cy0 - 2200.0, cy0 - 12500.0)
    b.add_text("TRỤ BÓNG RỔ H=3.05m | LƯỚI GIỮA H=2.24m", (cx + W / 2, cy0 + 5200.0), height_paper_mm=1.65)

    # Ghi chú cao độ chuẩn dưới-trái
    b.add_text("QUY ĐỊNH CAO ĐỘ & THOÁT NƯỚC:", (18000.0, 22500.0), height_paper_mm=1.9, layer="0_KHUNG", align=TextEntityAlignment.MIDDLE_LEFT)
    b.add_text("- Mặt đường nhựa hiện hữu: ±0.000 | Vỉa hè Terrazzo: +0.180 (dốc ra đường 1.5%)", (18000.0, 18000.0), height_paper_mm=1.65, align=TextEntityAlignment.MIDDLE_LEFT)
    b.add_text("- Đường chạy Tartan 4 làn: +0.300 (dốc vào mương trong 0.8%) | Mặt sân bóng & đa năng: +0.350 (dốc 2 mái 0.5%)", (18000.0, 13800.0), height_paper_mm=1.65, align=TextEntityAlignment.MIDDLE_LEFT)
    b.add_text("- Sàn sân khấu chính: +1.650 | Đỉnh mái vòm sân khấu: +12.850 | Đỉnh cột đèn pha LED: +8.150", (18000.0, 9600.0), height_paper_mm=1.65, align=TextEntityAlignment.MIDDLE_LEFT)

    out = OUT_DIR / "02_KT02_MatCat_Doc_Ngang_ToanKhu.dxf"
    b.save(out)
    return out


def build_kt03() -> Path:
    """KT-03: Mặt đứng chính Bắc & Mặt cắt D-D Sân khấu mái vòm - Khán đài (1:200)."""
    b = TCVNDrawingBuilder(
        scale=200,
        drawing_code="KT-03",
        drawing_title="MẶT ĐỨNG CHÍNH & MẶT CẮT D-D SÂN KHẤU",
        project_name=PROJ,
        subtitle="SÂN KHẤU MÁI VÒM ĐHQG-HCM, KHÁN ĐÀI 7 CẤP, 02 WC & 02 TRẠM SẠC",
    )
    b.add_tcvn_a3_frame()

    # === 1. MẶT ĐỨNG CHÍNH CỤM BẮC (1:200, X = 11,000..75,000 -> rộng 64m) ===
    cx, y0 = 43000.0, 35500.0
    b.add_text("MẶT ĐỨNG CHÍNH CỤM SÂN KHẤU - WC - BIỂU TƯỢNG KTX&ĐTĐH (1:200)", (cx, 54000.0), height_paper_mm=2.4, layer="0_KHUNG")
    b.add_line((cx - 34000.0, y0), (cx + 34000.0, y0), layer="2_TUONG")

    # Sân khấu chính ở giữa (rộng 23.5m, sàn +1.650, mái vòm +9.15 -> +12.850)
    b.add_rect(cx - 11750.0, y0 + 250.0, 23500.0, 1400.0, layer="2_TUONG")
    # 02 tháp giàn thép hai bên
    for sx in (-10600.0, 10600.0):
        b.add_rect(cx + sx - 600.0, y0 + 1650.0, 1200.0, 7500.0, layer="2_TUONG")
        for k in range(5):
            yy = y0 + 1650.0 + k * 1500.0
            b.add_line((cx + sx - 600.0, yy), (cx + sx + 600.0, yy + 1500.0), layer="3_THAY")
            b.add_line((cx + sx + 600.0, yy), (cx + sx - 600.0, yy + 1500.0), layer="3_THAY")
    # Mái vòm bạt căng PVDF (nhịp 24.4m, cong parabol từ +9.15 -> +12.85m)
    arch_top, arch_bot = [], []
    for i in range(21):
        x = -12200.0 + 24400.0 * (i / 20.0)
        z = 9150.0 + 3700.0 * math.cos((x / 12200.0) * (math.pi / 2))
        arch_top.append((cx + x, y0 + z))
        arch_bot.append((cx + x, y0 + z - 450.0))
    b.add_closed_poly(arch_top + list(reversed(arch_bot)), layer="2_TUONG")
    # Màn hình LED ĐHQG-HCM (15.4m × 6.4m)
    b.add_rect(cx - 7700.0, y0 + 2350.0, 15400.0, 6400.0, layer="3_THAY")
    b.add_text("MÀN HÌNH LED ĐHQG-HCM (15.4×6.4m)", (cx, y0 + 5550.0), height_paper_mm=1.9)

    # 02 Cụm biểu tượng KTX&ĐTĐH hai bên (±16.2m)
    for sgn in (-1, 1):
        mx = cx + sgn * 16200.0
        b.add_rect(mx - 2500.0, y0 + 850.0, 5000.0, 3900.0, layer="2_TUONG")
        b.add_arc((mx, y0 + 1850.0), 3500.0, 0.0, 180.0, layer="3_THAY")
        b.add_text("KTX&ĐTĐH", (mx, y0 + 2800.0), height_paper_mm=1.6)

    # 02 Khối nhà WC hiện đại (±24.8m, rộng 10.6m, cao 4.45m)
    for sgn in (-1, 1):
        wx = cx + sgn * 25500.0
        b.add_rect(wx - 5300.0, y0 + 250.0, 10600.0, 3950.0, layer="2_TUONG")
        b.add_rect(wx - 5800.0, y0 + 4200.0, 11600.0, 420.0, layer="2_TUONG")
        b.add_rect(wx - 2100.0, y0 + 1500.0, 4200.0, 2300.0, layer="3_THAY")
        b.add_text("WC", (wx, y0 + 2650.0), height_paper_mm=1.9)
        # Lam gỗ trang trí 2 cánh
        for dx in (-4400, -3700, -3000, 3000, 3700, 4400):
            b.add_line((wx + dx, y0 + 250.0), (wx + dx, y0 + 4200.0), layer="3_THAY")

    # Dim ngang & cao độ Mặt đứng
    b.add_dim_chain_h([cx - 30800.0, cx - 20200.0, cx - 11750.0, cx + 11750.0, cx + 20200.0, cx + 30800.0], y0, y0 - 3000.0)
    b.add_dim_h(cx - 30800.0, cx + 30800.0, y0, y0 - 5400.0)
    b.add_elevation_mark(cx - 32500.0, y0, "±0.000", direction="left")
    b.add_elevation_mark(cx - 32500.0, y0 + 4620.0, "+4.620", direction="left")
    b.add_elevation_mark(cx + 12800.0, y0 + 9150.0, "+9.150", direction="right")
    b.add_elevation_mark(cx + 12800.0, y0 + 12850.0, "+12.850", direction="right")

    # === 2. MẶT CẮT D-D QUA SÂN KHẤU MÁI VÒM & KHÁN ĐÀI BẬC THANG 7 CẤP (1:200) ===
    dx0, dy0 = 11500.0, 9500.0
    b.add_text("MẶT CẮT D-D - SÂN KHẤU MÁI VÒM & KHÁN ĐÀI 7 CẤP (1:200)", (dx0 + 18500.0, 26500.0), height_paper_mm=2.2, layer="0_KHUNG")
    # Đất nền
    b.add_rect(dx0 - 2000.0, dy0 - 1800.0, 41000.0, 1800.0, layer="2_TUONG")
    b.add_hatch_rect(dx0 - 2000.0, dy0 - 1800.0, 41000.0, 1800.0, pattern="EARTH", scale=260.0)
    # Khán đài 7 cấp (dx0..dx0+12250)
    kd_pts = [(dx0, dy0 + 250.0)]
    for t in range(7):
        x_a = dx0 + t * 1750.0
        z_a = dy0 + 250.0 + (t + 1) * 220.0
        kd_pts.append((x_a, z_a))
        kd_pts.append((x_a + 1750.0, z_a))
    kd_pts.append((dx0 + 12250.0, dy0 + 250.0))
    b.add_closed_poly(kd_pts, layer="2_TUONG")
    b.add_hatch_poly(kd_pts, pattern="AR-CONC", scale=220.0)
    # Sân đệm trước sân khấu (dx0+12250..20200) + bậc lên sân khấu (1 đa giác khép kín tránh trùng cạnh)
    b.add_rect(dx0 + 12250.0, dy0, 7950.0, 250.0, layer="2_TUONG")
    st_pts = [(dx0 + 18490.0, dy0 + 250.0)]
    for s in range(4):
        sx = dx0 + 18490.0 + s * 425.0
        sh = dy0 + 250.0 + (s + 1) * 350.0
        st_pts.append((sx, sh))
        st_pts.append((sx + 425.0, sh))
    st_pts.append((dx0 + 20190.0, dy0 + 250.0))
    b.add_closed_poly(st_pts, layer="2_TUONG")
    # Sân khấu chính (dx0+20200..32700, sàn +1.650, kho kỹ thuật bên dưới)
    b.add_rect(dx0 + 20200.0, dy0 + 250.0, 12500.0, 1400.0, layer="2_TUONG")
    b.add_rect(dx0 + 21000.0, dy0 + 450.0, 10900.0, 950.0, layer="3_THAY")  # Phòng kho/kỹ thuật âm thanh
    b.add_text("KHO KỸ THUẬT", (dx0 + 26450.0, dy0 + 920.0), height_paper_mm=1.45)
    # Móng trụ sân khấu M-SK1 (-1.600)
    b.add_rect(dx0 + 20500.0, dy0 - 1600.0, 2600.0, 1850.0, layer="2_TUONG")
    b.add_rect(dx0 + 29800.0, dy0 - 1600.0, 2600.0, 1850.0, layer="2_TUONG")
    # Cột giàn thép + Dàn mái vòm cắt qua (giàn không gian)
    b.add_rect(dx0 + 21200.0, dy0 + 1650.0, 1200.0, 7500.0, layer="2_TUONG")
    b.add_rect(dx0 + 30500.0, dy0 + 1650.0, 1200.0, 7500.0, layer="2_TUONG")
    b.add_rect(dx0 + 20200.0, dy0 + 9150.0, 12500.0, 3700.0, layer="2_TUONG")
    for k in range(5):
        kx = dx0 + 20200.0 + k * 2500.0
        b.add_line((kx, dy0 + 9150.0), (kx + 2500.0, dy0 + 12850.0), layer="3_THAY")
        b.add_line((kx + 2500.0, dy0 + 9150.0), (kx, dy0 + 12850.0), layer="3_THAY")
    # Màn hình LED cắt qua
    b.add_rect(dx0 + 29500.0, dy0 + 2350.0, 500.0, 6400.0, layer="2_TUONG")

    b.add_dim_chain_h([dx0, dx0 + 12250.0, dx0 + 20200.0, dx0 + 32700.0], dy0 - 1800.0, dy0 - 4200.0)
    b.add_dim_h(dx0, dx0 + 32700.0, dy0 - 1800.0, dy0 - 6600.0)
    b.add_dim_v(dy0, dy0 + 1650.0, dx0 + 32700.0, dx0 + 35800.0)
    b.add_dim_v(dy0 + 1650.0, dy0 + 9150.0, dx0 + 32700.0, dx0 + 35800.0)
    b.add_dim_v(dy0 + 9150.0, dy0 + 12850.0, dx0 + 32700.0, dx0 + 35800.0)
    b.add_dim_v(dy0, dy0 + 12850.0, dx0 + 32700.0, dx0 + 38400.0)

    b.add_leader((dx0 + 26450.0, dy0 + 12850.0), (dx0 + 26450.0, dy0 + 14800.0), (dx0 + 35500.0, dy0 + 14800.0),
                 "MÁI BẠT CĂNG PVDF 950g/m² + GIÀN THÉP MẠ KẼM", text_height_paper=1.5)
    b.add_leader((dx0 + 6000.0, dy0 + 1200.0), (dx0 + 6000.0, dy0 + 4800.0), (dx0 + 16000.0, dy0 + 4800.0),
                 "KHÁN ĐÀI BTCT 7 CẤP (220×1750mm)", text_height_paper=1.5)

    out = OUT_DIR / "03_KT03_MatDung_MatCat_SanKhau.dxf"
    b.save(out)
    return out


def build_kt04() -> Path:
    """KT-04: Shop Drawing Nhà vệ sinh công cộng (WC) - Mặt bằng, Mặt đứng & Mặt cắt 1-1, 2-2 (1:100)."""
    b = TCVNDrawingBuilder(
        scale=100,
        drawing_code="KT-04",
        drawing_title="SHOP DRAWING NHÀ VỆ SINH CÔNG CỘNG (WC)",
        project_name=PROJ,
        subtitle="MẶT BẰNG, MẶT ĐỨNG & MẶT CẮT 1-1, 2-2 (ÁP DỤNG CHO 02 KHỐI WC-01 & WC-02)",
    )
    b.add_tcvn_a3_frame()

    # === 1. MẶT BẰNG WC (10,600 × 6,600 mm) ===
    ox, oy = 6800.0, 17800.0
    W, D = 10600.0, 6600.0
    t_ext, t_int = 200.0, 100.0
    b.add_text("MẶT BẰNG NHÀ VỆ SINH WC (1:100)", (ox + W / 2, oy + D + 3800.0), height_paper_mm=2.2, layer="0_KHUNG")

    # Trục định vị
    xs = [ox, ox + 4200.0, ox + 6400.0, ox + W]
    ys = [oy, oy + 2400.0, oy + D]
    for idx, xg in enumerate(xs, 1):
        b.add_line((xg, oy - 1800.0), (xg, oy + D + 1800.0), layer="1_TRUC", linetype="CENTER")
        b.add_grid_bubble((xg, oy + D + 2400.0), str(idx), radius_paper=3.0)
    for idx, yg in enumerate(ys):
        b.add_line((ox - 2800.0, yg), (ox + W + 1600.0, yg), layer="1_TRUC", linetype="CENTER")
        b.add_grid_bubble((ox - 3400.0, yg), chr(65 + idx), radius_paper=2.8)

    # Tường bao 200mm (tách khối chữ nhật kín để Hatch ANSI31 không tràn)
    walls_ext = [
        (ox, oy + D - t_ext, W, t_ext),                     # Tường Bắc
        (ox, oy, t_ext, D - t_ext),                         # Tường Tây
        (ox + W - t_ext, oy, t_ext, D - t_ext),             # Tường Đông
        (ox + t_ext, oy, 2200.0, t_ext),                    # Tường Nam trái (trước cửa WC Nam)
        (ox + 3400.0, oy, 3800.0, t_ext),                   # Tường Nam giữa (trụ bảng hiệu WC)
        (ox + 8200.0, oy, 2200.0, t_ext),                   # Tường Nam phải (trước cửa WC Nữ)
    ]
    for wx, wy, ww, wh in walls_ext:
        b.add_rect(wx, wy, ww, wh, layer="2_TUONG")
        b.add_hatch_rect(wx, wy, ww, wh, pattern="ANSI31", scale=110.0)

    # Tường ngăn khu Nam / Trung tâm (WC NKT + Kho) / Khu Nữ
    for xw in (ox + 4150.0, ox + 6350.0):
        b.add_rect(xw, oy + t_ext, t_int, D - 2 * t_ext, layer="2_TUONG")
        b.add_hatch_rect(xw, oy + t_ext, t_int, D - 2 * t_ext, pattern="ANSI31", scale=100.0)
    # Ngăn WC NKT & Kho kỹ thuật ở giữa
    b.add_rect(ox + 4250.0, oy + 3000.0, 2100.0, t_int, layer="2_TUONG")

    # Vách ngăn 3 buồng WC Nam (phía trên trái) & 3 buồng WC Nữ (phía trên phải)
    for k in range(3):
        b.add_rect(ox + 200.0 + k * 1300.0, oy + 4600.0, 1250.0, 1800.0, layer="3_THAY")
        b.add_circle((ox + 820.0 + k * 1300.0, oy + 5850.0), 220.0, layer="3_THAY")
        b.add_rect(ox + 6500.0 + k * 1300.0, oy + 4600.0, 1250.0, 1800.0, layer="3_THAY")
        b.add_circle((ox + 7120.0 + k * 1300.0, oy + 5850.0), 220.0, layer="3_THAY")
    # Bàn lavabo 2 khu
    b.add_rect(ox + 350.0, oy + 1400.0, 550.0, 2600.0, layer="3_THAY")
    b.add_rect(ox + W - 900.0, oy + 1400.0, 550.0, 2600.0, layer="3_THAY")
    # Cửa đi (cánh + cung mở)
    b.add_arc((ox + 2400.0, oy + 200.0), 1000.0, 0.0, 90.0, layer="3_THAY")
    b.add_arc((ox + 8200.0, oy + 200.0), 1000.0, 90.0, 180.0, layer="3_THAY")

    b.add_text("WC NAM", (ox + 2200.0, oy + 2700.0), height_paper_mm=1.8)
    b.add_text("WC NKT", (ox + 5300.0, oy + 1500.0), height_paper_mm=1.6)
    b.add_text("KHO MEP", (ox + 5300.0, oy + 4800.0), height_paper_mm=1.5)
    b.add_text("WC NỮ", (ox + 8500.0, oy + 2700.0), height_paper_mm=1.8)

    # Đường cắt 1-1 & 2-2
    b.add_section_marker((ox - 900.0, oy + 3600.0), (ox + W + 900.0, oy + 3600.0), "1", arrow_dir="left")
    b.add_section_marker((ox + 5300.0, oy - 900.0), (ox + 5300.0, oy + D + 900.0), "2", arrow_dir="left")

    # 3 lớp Dim Mặt bằng
    b.add_dim_chain_h(xs, oy, oy - 1200.0)
    b.add_dim_h(ox, ox + W, oy, oy - 2400.0)
    b.add_dim_chain_v(ys, ox, ox - 1200.0)
    b.add_dim_v(oy, oy + D, ox, ox - 2400.0)

    # === 2. MẶT ĐỨNG CHÍNH NAM WC (1:100) ===
    ex, ey = 25000.0, 18200.0
    b.add_text("MẶT ĐỨNG CHÍNH NAM NHÀ WC (1:100)", (ex + W / 2, ey + 6400.0), height_paper_mm=2.1, layer="0_KHUNG")
    b.add_line((ex - 1500.0, ey), (ex + W + 1500.0, ey), layer="2_TUONG")
    b.add_rect(ex, ey + 250.0, W, 3950.0, layer="2_TUONG")
    b.add_rect(ex - 500.0, ey + 4200.0, W + 1000.0, 400.0, layer="2_TUONG")  # Mái đua BTCT
    b.add_rect(ex + 3200.0, ey + 1350.0, 4200.0, 2300.0, layer="3_THAY")
    b.add_text("BIỂN HIỆU WC CHIẾU SÁNG", (ex + W / 2, ey + 2500.0), height_paper_mm=1.5)
    for k in range(7):
        b.add_line((ex + 350.0 + k * 420.0, ey + 250.0), (ex + 350.0 + k * 420.0, ey + 4200.0), layer="3_THAY")
        b.add_line((ex + W - 350.0 - k * 420.0, ey + 250.0), (ex + W - 350.0 - k * 420.0, ey + 4200.0), layer="3_THAY")
    b.add_elevation_mark(ex - 900.0, ey, "±0.000", direction="left")
    b.add_elevation_mark(ex + W + 900.0, ey + 4200.0, "+4.200", direction="right")
    b.add_elevation_mark(ex + W + 900.0, ey + 4600.0, "+4.600", direction="right")
    b.add_dim_h(ex - 500.0, ex + W + 500.0, ey + 4600.0, ey + 5500.0)

    # === 3. MẶT CẮT 1-1 (CẮT DỌC 10.6m) ===
    s1x, s1y = 6800.0, 6200.0
    b.add_text("MẶT CẮT 1-1 (1:100)", (s1x + W / 2, s1y + 6200.0), height_paper_mm=2.1, layer="0_KHUNG")
    b.add_line((s1x - 1400.0, s1y), (s1x + W + 1400.0, s1y), layer="2_TUONG")
    # Móng băng BTCT (-1.200) + tường móng/tường xây liên tục đến sàn mái (+4.200) tránh trùng nét
    for fx, w_wall in ((s1x, 200.0), (s1x + 4150.0, 100.0), (s1x + 6350.0, 100.0), (s1x + W - 200.0, 200.0)):
        b.add_rect(fx - 350.0, s1y - 1200.0, 900.0, 400.0, layer="2_TUONG")
        b.add_rect(fx, s1y - 800.0, w_wall, 5000.0, layer="2_TUONG")
    # Sàn nền +0.250 tách giữa các tường
    b.add_rect(s1x + 205.0, s1y, 3940.0, 250.0, layer="2_TUONG")
    b.add_rect(s1x + 4255.0, s1y, 2090.0, 250.0, layer="2_TUONG")
    b.add_rect(s1x + 6455.0, s1y, 3940.0, 250.0, layer="2_TUONG")
    # Sàn mái BTCT (+4.200) liền sê-nô (+4.600) — 1 đa giác khép kín tránh trùng cạnh
    roof_u = [
        (s1x - 500.0, s1y + 4200.0),
        (s1x + W + 500.0, s1y + 4200.0),
        (s1x + W + 500.0, s1y + 4600.0),
        (s1x + W + 300.0, s1y + 4600.0),
        (s1x + W + 300.0, s1y + 4350.0),
        (s1x - 300.0, s1y + 4350.0),
        (s1x - 300.0, s1y + 4600.0),
        (s1x - 500.0, s1y + 4600.0),
    ]
    b.add_closed_poly(roof_u, layer="2_TUONG")
    b.add_hatch_poly(roof_u, pattern="AR-CONC", scale=90.0)
    b.add_line((s1x + 200.0, s1y + 3000.0), (s1x + W - 200.0, s1y + 3000.0), layer="3_THAY", linetype="DASHED")
    b.add_dim_v(s1y - 1200.0, s1y, s1x, s1x - 1500.0)
    b.add_dim_v(s1y, s1y + 3000.0, s1x, s1x - 1500.0)
    b.add_dim_v(s1y + 3000.0, s1y + 4600.0, s1x, s1x - 1500.0)
    b.add_dim_chain_h([s1x, s1x + 4200.0, s1x + 6400.0, s1x + W], s1y - 1200.0, s1y - 2500.0)

    # === 4. MẶT CẮT 2-2 (CẮT NGANG 6.6m) ===
    s2x, s2y = 20000.0, 6200.0
    b.add_text("MẶT CẮT 2-2 (1:100)", (s2x + D / 2, s2y + 6200.0), height_paper_mm=2.1, layer="0_KHUNG")
    b.add_line((s2x - 1200.0, s2y), (s2x + D + 1200.0, s2y), layer="2_TUONG")
    for fx in (s2x, s2x + D - 200.0):
        b.add_rect(fx - 350.0, s2y - 1200.0, 900.0, 400.0, layer="2_TUONG")
        b.add_rect(fx, s2y - 800.0, 200.0, 5000.0, layer="2_TUONG")
    b.add_rect(s2x, s2y, D, 250.0, layer="2_TUONG")
    b.add_rect(s2x - 500.0, s2y + 4200.0, D + 1000.0, 150.0, layer="2_TUONG")
    b.add_hatch_rect(s2x - 500.0, s2y + 4200.0, D + 1000.0, 150.0, pattern="AR-CONC", scale=90.0)
    b.add_line((s2x + 200.0, s2y + 3000.0), (s2x + D - 200.0, s2y + 3000.0), layer="3_THAY", linetype="DASHED")
    # Ống thoát nước mái D90 & độ dốc mái 2%
    b.add_line((s2x + D + 150.0, s2y), (s2x + D + 150.0, s2y + 4200.0), layer="3_THAY")
    b.add_text("MÁI DỐC 2%", (s2x + D / 2, s2y + 4950.0), height_paper_mm=1.5)
    b.add_text("TRẦN THẠCH CAO +3.000", (s2x + D / 2, s2y + 2500.0), height_paper_mm=1.45)
    b.add_dim_h(s2x, s2x + D, s2y - 1200.0, s2y - 2500.0)

    out = OUT_DIR / "04_KT04_Shop_NhaVeSinh_WC.dxf"
    b.save(out)
    return out


def build_kt05() -> Path:
    """KT-05: Shop Drawing Trạm sạc xe máy điện (MC E-E) & Biểu tượng KTX&ĐTĐH (MC F-F) (1:100)."""
    b = TCVNDrawingBuilder(
        scale=100,
        drawing_code="KT-05",
        drawing_title="SHOP TRẠM SẠC EV & BIỂU TƯỢNG KTX&ĐTĐH",
        project_name=PROJ,
        subtitle="MẶT BẰNG, MẶT ĐỨNG & MẶT CẮT E-E, F-F (ÁP DỤNG CHO 02 CỤM ĐỐI XỨNG)",
    )
    b.add_tcvn_a3_frame()

    # === 1. MẶT BẰNG TRẠM SẠC XE MÁY ĐIỆN (11,400 × 4,400 mm) ===
    ox, oy = 5600.0, 19800.0
    W, D = 11400.0, 4400.0
    b.add_text("MẶT BẰNG TRẠM SẠC XE MÁY ĐIỆN - 08 VỊ TRÍ/TRẠM (1:100)", (ox + W / 2, oy + D + 3100.0), height_paper_mm=2.0, layer="0_KHUNG")
    b.add_rect(ox, oy, W, D, layer="2_TUONG")
    # 06 cột thép D114 + 08 khoang xe 1,250mm + 08 trụ sạc + mương cáp điện
    for cx in (ox + 900.0, ox + W / 2, ox + W - 900.0):
        for cy_c in (oy + 600.0, oy + D - 600.0):
            b.add_circle((cx, cy_c), 120.0, layer="2_TUONG")
    b.add_rect(ox + 600.0, oy + D - 850.0, W - 1200.0, 350.0, layer="3_THAY")  # Mương cáp điện
    for m in range(8):
        mx = ox + 700.0 + m * 1250.0
        b.add_rect(mx, oy + 400.0, 1150.0, 2600.0, layer="3_THAY", linetype="DASHED")
        b.add_rect(mx + 450.0, oy + D - 950.0, 250.0, 250.0, layer="2_TUONG")  # Trụ sạc EV
    b.add_dim_chain_h([ox, ox + 900.0, ox + W / 2, ox + W - 900.0, ox + W], oy, oy - 1300.0)
    b.add_dim_h(ox, ox + W, oy, oy - 2400.0)
    b.add_dim_v(oy, oy + D, ox, ox - 1400.0)

    # === 2. MẶT ĐỨNG & MẶT CẮT E-E TRẠM SẠC EV ===
    ex, ey = 5600.0, 7500.0
    b.add_text("MẶT CẮT E-E & MẶT ĐỨNG TRẠM SẠC EV (1:100)", (ex + W / 2, ey + 5500.0), height_paper_mm=2.0, layer="0_KHUNG")
    b.add_line((ex - 1200.0, ey), (ex + W + 1200.0, ey), layer="2_TUONG")
    # Móng cột BTCT M1 (1,000 × 1,000 × 1,200)
    for cx in (ex + 900.0, ex + W / 2, ex + W - 900.0):
        b.add_rect(cx - 500.0, ey - 1200.0, 1000.0, 1200.0, layer="2_TUONG")
        b.add_hatch_rect(cx - 500.0, ey - 1200.0, 1000.0, 1200.0, pattern="AR-CONC", scale=95.0)
        b.add_rect(cx - 80.0, ey, 160.0, 3100.0, layer="2_TUONG")
    # Mái vòm tôn cách nhiệt khung thép ống
    b.add_rect(ex - 300.0, ey + 3100.0, W + 600.0, 550.0, layer="2_TUONG")
    # Trụ sạc EV dọc hàng
    for m in range(8):
        mx = ex + 1150.0 + m * 1250.0
        b.add_rect(mx, ey + 100.0, 240.0, 1150.0, layer="3_THAY")
    b.add_elevation_mark(ex - 800.0, ey, "+0.180", direction="left")
    b.add_elevation_mark(ex + W + 700.0, ey + 3650.0, "+3.830", direction="right")
    b.add_dim_v(ey - 1200.0, ey, ex, ex - 1600.0)
    b.add_dim_v(ey, ey + 3650.0, ex, ex - 1600.0)
    b.add_dim_h(ex - 300.0, ex + W + 300.0, ey - 1200.0, ey - 2500.0)

    # Biển hiệu TRẠM SẠC XE MÁY ĐIỆN (5,400 × 2,600 mm)
    bx, by = 19800.0, 7500.0
    b.add_text("BIỂN HIỆU LED TRẠM SẠC", (bx + 2700.0, by + 5500.0), height_paper_mm=1.8, layer="0_KHUNG")
    b.add_line((bx - 600.0, by), (bx + 6000.0, by), layer="2_TUONG")
    b.add_rect(bx + 700.0, by - 1000.0, 800.0, 1000.0, layer="2_TUONG")
    b.add_rect(bx + 3900.0, by - 1000.0, 800.0, 1000.0, layer="2_TUONG")
    b.add_rect(bx + 1000.0, by, 180.0, 1650.0, layer="2_TUONG")
    b.add_rect(bx + 4220.0, by, 180.0, 1650.0, layer="2_TUONG")
    b.add_rect(bx, by + 1650.0, 5400.0, 2600.0, layer="2_TUONG")
    b.add_text("TRẠM SẠC XE MÁY ĐIỆN", (bx + 2700.0, by + 2950.0), height_paper_mm=1.6)
    b.add_dim_h(bx, bx + 5400.0, by - 1000.0, by - 2300.0)

    # === 3. MẶT ĐỨNG & MẶT CẮT F-F CỤM BIỂU TƯỢNG KTX&ĐTĐH ===
    mx, my = 27800.0, 18000.0
    b.add_text("MẶT ĐỨNG & MẶT CẮT F-F BIỂU TƯỢNG KTX&ĐTĐH (1:100)", (mx + 5000.0, my + 8200.0), height_paper_mm=1.9, layer="0_KHUNG")
    b.add_line((mx - 800.0, my), (mx + 11500.0, my), layer="2_TUONG")
    # Mặt đứng (bên trái mx+3300)
    mcx = mx + 3300.0
    b.add_rect(mcx - 3300.0, my, 6600.0, 450.0, layer="2_TUONG")  # Bồn hoa tròn D=6.6m
    b.add_arc((mcx, my + 1650.0), 3500.0, 0.0, 180.0, layer="3_THAY")
    b.add_arc((mcx, my + 1650.0), 3100.0, 0.0, 180.0, layer="3_THAY")
    b.add_rect(mcx - 2500.0, my + 650.0, 5000.0, 3900.0, layer="2_TUONG")
    b.add_text("LOGO KTX&ĐTĐH", (mcx, my + 2600.0), height_paper_mm=1.7)
    # Móng M2
    b.add_rect(mcx - 1200.0, my - 1200.0, 2400.0, 1200.0, layer="2_TUONG")
    b.add_hatch_rect(mcx - 1200.0, my - 1200.0, 2400.0, 1200.0, pattern="AR-CONC", scale=95.0)
    b.add_dim_h(mcx - 3300.0, mcx + 3300.0, my - 1200.0, my - 2600.0)
    # Mặt cắt F-F (bên phải mx+9500)
    scx = mx + 9500.0
    b.add_rect(scx - 700.0, my - 1200.0, 1400.0, 1200.0, layer="2_TUONG")
    b.add_hatch_rect(scx - 700.0, my - 1200.0, 1400.0, 1200.0, pattern="AR-CONC", scale=95.0)
    b.add_rect(scx - 250.0, my, 500.0, 4550.0, layer="2_TUONG")
    b.add_dim_v(my - 1200.0, my + 4550.0, scx + 700.0, scx + 1700.0)
    b.add_text("MC F-F", (scx, my - 2300.0), height_paper_mm=1.6)

    out = OUT_DIR / "05_KT05_Shop_TramSacEV_BieuTuong.dxf"
    b.save(out)
    return out


def build_kc01() -> Path:
    """KC-01: 04 Mặt cắt cấu tạo thi công nền sân, đường chạy & mương thoát nước (1:20)."""
    b = TCVNDrawingBuilder(
        scale=20,
        drawing_code="KC-01",
        drawing_title="CHI TIẾT CẤU TẠO NỀN SÂN & MƯƠNG THOÁT NƯỚC",
        project_name=PROJ,
        subtitle="04 MẶT CẮT CẤU TẠO THI CÔNG CHUẨN TCVN (TỶ LỆ 1:20)",
    )
    b.add_tcvn_a3_frame()

    def draw_layered_section(x0, y_top, w, layers_spec, title, right_x_end):
        """Vẽ mặt cắt lớp cấu tạo theo đúng chiều dày 1:1 mm (1 khung bao kín + nét chia -> 0 trùng nét)."""
        b.add_text(title, (x0 + w / 2 + 500.0, y_top + 420.0), height_paper_mm=2.0, layer="0_KHUNG")
        tot_h = sum(t for t, _, _, _ in layers_spec)
        b.add_rect(x0, y_top - tot_h, w, tot_h, layer="2_TUONG")
        y_cur = y_top
        ys_dim = [y_top]
        label_y_top = y_top + 90.0
        label_step = 210.0
        for idx, (thick, pat, psc, desc) in enumerate(layers_spec):
            y_bot = y_cur - thick
            if idx < len(layers_spec) - 1:
                b.add_line((x0, y_bot), (x0 + w, y_bot), layer="2_TUONG")
            b.add_hatch_rect(x0, y_bot, w, thick, pattern=pat, scale=psc)
            ys_dim.append(y_bot)
            ymid = (y_cur + y_bot) / 2.0
            ylbl = label_y_top - idx * label_step
            b.add_leader((x0 + w - 90.0, ymid), (x0 + w + 220.0, ylbl), (right_x_end, ylbl), desc, text_height_paper=1.55)
            y_cur = y_bot
        b.add_dim_chain_v(list(reversed(ys_dim)), x0, x0 - 240.0)
        b.add_dim_v(y_cur, y_top, x0, x0 - 480.0)
        return y_cur

    # 1. Top-Left: MC-C1 Cấu tạo nền Sân Bóng Đá Cỏ Nhân Tạo
    y_bot1 = draw_layered_section(
        1150.0, 4950.0, 1100.0,
        [
            (50.0, "NET", 14.0, "1. Cỏ nhân tạo 50mm + Cát & hạt cao su EPDM"),
            (30.0, "DOTS", 18.0, "2. Lớp đá mi bụi tạo phẳng dày 30mm lu lèn chặt"),
            (150.0, "ANSI31", 22.0, "3. Cấp phối đá dăm loại 1 (0x4) dày 150mm K>=98"),
            (30.0, "DASH", 18.0, "4. Vải địa kỹ thuật ART12 ngăn bùn"),
            (220.0, "EARTH", 35.0, "5. Đất nền tự nhiên đầm chặt K>=95 (dốc 0.5%)"),
        ],
        "CHI TIẾT MC-C1: NỀN SÂN BÓNG ĐÁ CỎ NHÂN TẠO (1:20)",
        4350.0,
    )
    # Ống HDPE D90 thoát nước ngầm bọc đá 1x2 trong nền
    b.add_rect(1550.0, y_bot1 + 10.0, 300.0, 210.0, layer="3_THAY")
    b.add_circle((1700.0, y_bot1 + 110.0), 45.0, layer="2_TUONG")
    b.add_text("Ống đục lỗ HDPE D90", (1700.0, y_bot1 - 160.0), height_paper_mm=1.45)

    # 2. Top-Right: MC-C2 Cấu tạo nền Sân Đa Năng Acrylic Xanh Dương
    draw_layered_section(
        4850.0, 4950.0, 1100.0,
        [
            (25.0, "NET", 12.0, "1. Hệ sơn Acrylic thể thao 6 lớp màu xanh dương"),
            (120.0, "AR-CONC", 18.0, "2. Bê tông XM M250 dày 120mm (lưới thép Φ8a200)"),
            (25.0, "DASH", 18.0, "3. Màng nilon chống mất nước + khe co giãn Sikaflex"),
            (150.0, "ANSI31", 22.0, "4. Cấp phối đá dăm 0x4 dày 150mm lu lèn K>=98"),
            (200.0, "EARTH", 35.0, "5. Đất nền đầm chặt K>=95 (tạo dốc mái 0.5%)"),
        ],
        "CHI TIẾT MC-C2: NỀN SÂN ĐA NĂNG ACRYLIC (1:20)",
        8050.0,
    )

    # 3. Bottom-Left: MC-C3 Cấu tạo Đường Chạy Tartan Đỏ 4 Làn & Bó Vỉa
    draw_layered_section(
        1150.0, 2500.0, 1100.0,
        [
            (25.0, "NET", 12.0, "1. Mặt chạy Tartan/EPDM đỏ dày 13mm (3mm+10mm)"),
            (40.0, "DOTS", 16.0, "2. Bê tông nhựa mịn C12.5 dày 40mm tạo phẳng"),
            (50.0, "ANSI31", 18.0, "3. Bê tông nhựa thô C19 dày 50mm + nhũ tương"),
            (150.0, "AR-CONC", 22.0, "4. Cấp phối đá dăm 0x4 dày 150mm K>=98"),
            (200.0, "EARTH", 35.0, "5. Đất nền đầm chặt K>=95 + Bó vỉa BTCT 150x260"),
        ],
        "CHI TIẾT MC-C3: ĐƯỜNG CHẠY TARTAN ĐỎ 4 LÀN (1:20)",
        4350.0,
    )
    # Bó vỉa BTCT 150×260 tách khe 15mm bên phải mép đường chạy (chống trùng cạnh)
    b.add_rect(2265.0, 2240.0, 150.0, 280.0, layer="2_TUONG")
    b.add_hatch_rect(2265.0, 2240.0, 150.0, 280.0, pattern="AR-CONC", scale=15.0)

    # 4. Bottom-Right: MC-C4 Mương Thoát Nước B300 Nắp Gang & Vỉa Hè Terrazzo (1 đa giác U khép kín)
    mx, my = 4850.0, 2400.0
    b.add_text("CHI TIẾT MC-C4: MƯƠNG B300 & VỈA HÈ TERRAZZO (1:20)", (mx + 1450.0, my + 480.0), height_paper_mm=1.9, layer="0_KHUNG")
    u_trench = [
        (mx, my),
        (mx + 120.0, my),
        (mx + 120.0, my - 450.0),
        (mx + 420.0, my - 450.0),
        (mx + 420.0, my),
        (mx + 540.0, my),
        (mx + 540.0, my - 570.0),
        (mx, my - 570.0),
    ]
    b.add_closed_poly(u_trench, layer="2_TUONG")
    b.add_hatch_poly(u_trench, pattern="AR-CONC", scale=16.0)
    # Nắp song chắn rác gang cầu B125
    b.add_rect(mx + 125.0, my - 40.0, 290.0, 40.0, layer="3_THAY")
    # BT lót đáy mương M100 dày 100mm (hạ khe 5mm tránh trùng đáy)
    b.add_rect(mx - 80.0, my - 675.0, 700.0, 100.0, layer="2_TUONG")
    # Vỉa hè Terrazzo bên phải mương (1 khung bao + 2 nét chia ngang)
    b.add_rect(mx + 555.0, my - 155.0, 665.0, 155.0, layer="2_TUONG")
    b.add_line((mx + 555.0, my - 30.0), (mx + 1220.0, my - 30.0), layer="2_TUONG")
    b.add_line((mx + 555.0, my - 55.0), (mx + 1220.0, my - 55.0), layer="2_TUONG")
    b.add_hatch_rect(mx + 555.0, my - 155.0, 665.0, 100.0, pattern="AR-CONC", scale=18.0)

    b.add_dim_chain_h([mx, mx + 120.0, mx + 420.0, mx + 540.0], my - 675.0, my - 920.0)
    b.add_dim_v(my - 570.0, my, mx, mx - 240.0)
    b.add_leader((mx + 270.0, my - 20.0), (mx + 1350.0, my + 120.0), (8050.0, my + 120.0),
                 "1. Song chắn rác gang cầu B125 (B=300mm)", text_height_paper=1.55)
    b.add_leader((mx + 880.0, my - 15.0), (mx + 1350.0, my - 110.0), (8050.0, my - 110.0),
                 "2. Gạch Terrazzo 400x400x30 + Vữa XM M75 (25mm)", text_height_paper=1.55)
    b.add_leader((mx + 880.0, my - 105.0), (mx + 1350.0, my - 340.0), (8050.0, my - 340.0),
                 "3. Bê tông lót vỉa hè M150 dày 100mm", text_height_paper=1.55)
    b.add_leader((mx + 480.0, my - 360.0), (mx + 1350.0, my - 570.0), (8050.0, my - 570.0),
                 "4. Mương BTCT M250 thành 120 (Φ10a150) + BT lót", text_height_paper=1.55)

    out = OUT_DIR / "06_KC01_ChiTiet_CauTao_NenSan_Muong.dxf"
    b.save(out)
    return out


def build_kc02() -> Path:
    """KC-02: Shop Kết cấu Móng & Giàn thép Sân khấu, Khán đài BTCT & Móng cột đèn (1:25)."""
    b = TCVNDrawingBuilder(
        scale=25,
        drawing_code="KC-02",
        drawing_title="KẾT CẤU MÓNG SÂN KHẤU, GIÀN VÒM & KHÁN ĐÀI",
        project_name=PROJ,
        subtitle="CHI TIẾT THÉP MÓNG M-SK1, GIÀN THÉP MÁI VÒM, KHÁN ĐÀI BTCT & MÓNG ĐÈN",
    )
    b.add_tcvn_a3_frame()

    # === 1. TOP-LEFT: MÓNG TRỤ THÁP SÂN KHẤU M-SK1 (2,600 × 2,600 × 1,600 mm) ===
    mx, my = 1550.0, 4450.0
    b.add_text("CHI TIẾT MÓNG SÂN KHẤU M-SK1 (1:25)", (mx + 1450.0, my + 2250.0), height_paper_mm=2.0, layer="0_KHUNG")
    # BT lót 100mm + Đế móng 2,600×500 + Cổ cột 700×1,100 + Bản mã thép + Bulông neo
    b.add_rect(mx - 100.0, my - 100.0, 2800.0, 100.0, layer="2_TUONG")
    b.add_rect(mx, my, 2600.0, 500.0, layer="2_TUONG")
    b.add_hatch_rect(mx, my, 2600.0, 500.0, pattern="AR-CONC", scale=24.0)
    b.add_rect(mx + 950.0, my + 500.0, 700.0, 1100.0, layer="2_TUONG")
    b.add_hatch_rect(mx + 950.0, my + 500.0, 700.0, 1100.0, pattern="AR-CONC", scale=24.0)
    # Thép đáy móng Ø16a150 & Thép cổ cột 12Ø20 + Bulông neo 8M24
    b.add_line((mx + 80.0, my + 70.0), (mx + 2520.0, my + 70.0), layer="1_TRUC")
    b.add_line((mx + 1030.0, my + 70.0), (mx + 1030.0, my + 1650.0), layer="1_TRUC")
    b.add_line((mx + 1570.0, my + 70.0), (mx + 1570.0, my + 1650.0), layer="1_TRUC")
    b.add_rect(mx + 1050.0, my + 1600.0, 500.0, 30.0, layer="2_TUONG")  # Bản mã 500x500x24
    b.add_dim_h(mx, mx + 2600.0, my - 100.0, my - 420.0)
    b.add_dim_v(my, my + 500.0, mx, mx - 350.0)
    b.add_dim_v(my + 500.0, my + 1600.0, mx, mx - 350.0)
    b.add_leader((mx + 1550.0, my + 1615.0), (mx + 2750.0, my + 1750.0), (5050.0, my + 1750.0),
                 "Bản mã 500x500x24 + 8 Bulông neo M24 L=800", text_height_paper=1.5)
    b.add_leader((mx + 1650.0, my + 1050.0), (mx + 2750.0, my + 1250.0), (5050.0, my + 1250.0),
                 "Cổ cột 700x700 BTCT M300: 12Φ20, đai Φ8a100", text_height_paper=1.5)
    b.add_leader((mx + 2400.0, my + 220.0), (mx + 2750.0, my + 750.0), (5050.0, my + 750.0),
                 "Đế móng 2600x2600x500: thép đáy Φ16a150 (2P)", text_height_paper=1.5)
    b.add_leader((mx + 2650.0, my - 50.0), (mx + 2750.0, my + 250.0), (5050.0, my + 250.0),
                 "Bê tông lót M100 đá 4x6 dày 100mm", text_height_paper=1.5)

    # === 2. TOP-RIGHT: CHI TIẾT NÚT GIÀN THÉP MÁI VÒM SÂN KHẤU ===
    gx, gy = 5950.0, 4450.0
    b.add_text("CHI TIẾT GIÀN KHÔNG GIAN MÁI VÒM (1:25)", (gx + 1850.0, gy + 2250.0), height_paper_mm=2.0, layer="0_KHUNG")
    # Cánh dưới & cánh trên ống thép D114x4.5, chiều cao giàn 900mm
    b.add_rect(gx, gy, 3200.0, 114.0, layer="2_TUONG")
    b.add_rect(gx, gy + 900.0, 3200.0, 114.0, layer="2_TUONG")
    for k in range(4):
        kx = gx + k * 800.0
        b.add_line((kx, gy + 114.0), (kx + 400.0, gy + 900.0), layer="2_TUONG")
        b.add_line((kx + 400.0, gy + 900.0), (kx + 800.0, gy + 114.0), layer="2_TUONG")
    # Màng bạt căng PVDF phía trên
    b.add_line((gx - 150.0, gy + 1120.0), (gx + 3350.0, gy + 1120.0), layer="3_THAY")
    b.add_dim_v(gy, gy + 1014.0, gx, gx - 350.0)
    b.add_dim_chain_h([gx, gx + 800.0, gx + 1600.0, gx + 2400.0, gx + 3200.0], gy, gy - 350.0)
    b.add_leader((gx + 1200.0, gy + 1120.0), (gx + 1500.0, gy + 1720.0), (9850.0, gy + 1720.0),
                 "Mái bạt căng PVDF 950g/m² chống tia UV", text_height_paper=1.5)
    b.add_leader((gx + 2600.0, gy + 950.0), (gx + 2900.0, gy + 1350.0), (9850.0, gy + 1350.0),
                 "Cánh trên/dưới ống D114x4.5, bụng D60x3.2", text_height_paper=1.5)

    # === 3. BOTTOM-LEFT: MẶT CẮT KẾT CẤU KHÁN ĐÀI BẬC THANG BTCT ===
    kx, ky = 1550.0, 1500.0
    b.add_text("MẶT CẮT KẾT CẤU KHÁN ĐÀI BTCT (1:25)", (kx + 1800.0, ky + 1950.0), height_paper_mm=2.0, layer="0_KHUNG")
    # 2 bậc điển hình (mỗi bậc rộng 1,750mm × cao 220mm) + bản BTCT 150mm + tường đỡ 220mm + móng băng
    b.add_rect(kx, ky - 400.0, 1000.0, 400.0, layer="2_TUONG")
    b.add_hatch_rect(kx, ky - 400.0, 1000.0, 400.0, pattern="AR-CONC", scale=22.0)
    b.add_rect(kx + 390.0, ky, 220.0, 680.0, layer="2_TUONG")
    b.add_hatch_rect(kx + 390.0, ky, 220.0, 680.0, pattern="ANSI31", scale=22.0)
    b.add_rect(kx + 2140.0, ky - 400.0, 1000.0, 400.0, layer="2_TUONG")
    b.add_hatch_rect(kx + 2140.0, ky - 400.0, 1000.0, 400.0, pattern="AR-CONC", scale=22.0)
    b.add_rect(kx + 2530.0, ky, 220.0, 900.0, layer="2_TUONG")
    b.add_hatch_rect(kx + 2530.0, ky, 220.0, 900.0, pattern="ANSI31", scale=22.0)
    # Bản bậc thang BTCT dày 150mm
    b.add_rect(kx + 250.0, ky + 680.0, 1750.0, 150.0, layer="2_TUONG")
    b.add_rect(kx + 2000.0, ky + 900.0, 1750.0, 150.0, layer="2_TUONG")
    b.add_rect(kx + 1850.0, ky + 680.0, 150.0, 370.0, layer="2_TUONG")
    b.add_dim_chain_h([kx + 250.0, kx + 2000.0, kx + 3750.0], ky + 1050.0, ky + 1450.0)
    b.add_dim_v(ky - 400.0, ky, kx, kx - 320.0)
    b.add_dim_v(ky, ky + 830.0, kx, kx - 320.0)
    b.add_text("Bản BTCT M250 dày 150 (Φ12a150 2 lớp) | Tường gạch đặc 220", (kx + 1850.0, ky - 750.0), height_paper_mm=1.5)

    # === 4. BOTTOM-RIGHT: MÓNG CỘT ĐÈN PHA H=7.8m (M-CD1: 800×800×1,200 mm) ===
    dx, dy = 6400.0, 1650.0
    b.add_text("MÓNG CỘT ĐÈN M-CD1 & TIẾP ĐỊA (1:25)", (dx + 1200.0, dy + 1850.0), height_paper_mm=1.9, layer="0_KHUNG")
    b.add_rect(dx - 80.0, dy - 100.0, 960.0, 100.0, layer="2_TUONG")
    b.add_rect(dx, dy, 800.0, 1200.0, layer="2_TUONG")
    b.add_hatch_rect(dx, dy, 800.0, 1200.0, pattern="AR-CONC", scale=22.0)
    b.add_rect(dx + 310.0, dy + 1200.0, 180.0, 450.0, layer="2_TUONG")  # Đế cột đèn
    # Cọc tiếp địa D16 L=2400 bên cạnh
    b.add_line((dx + 1150.0, dy - 200.0), (dx + 1150.0, dy + 1100.0), layer="1_TRUC")
    b.add_line((dx + 490.0, dy + 1100.0), (dx + 1150.0, dy + 1100.0), layer="1_TRUC")
    b.add_dim_h(dx, dx + 800.0, dy - 100.0, dy - 420.0)
    b.add_dim_v(dy, dy + 1200.0, dx, dx - 320.0)
    b.add_leader((dx + 490.0, dy + 1250.0), (dx + 1350.0, dy + 1450.0), (9850.0, dy + 1450.0),
                 "4 Bulông neo M20 + Ống HDPE D50 luồn cáp", text_height_paper=1.45)
    b.add_leader((dx + 1150.0, dy + 650.0), (dx + 1350.0, dy + 900.0), (9850.0, dy + 900.0),
                 "Cọc tiếp địa thép mạ đồng D16 L=2.4m (R<=4 Ohm)", text_height_paper=1.45)

    out = OUT_DIR / "07_KC02_KetCau_Mong_SanKhau_KhanDai.dxf"
    b.save(out)
    return out


def build_me01() -> Path:
    """ME-01: Mặt bằng Điện chiếu sáng, Trạm sạc EV, Thoát nước mưa & Bảng BOQ (1:500)."""
    b = TCVNDrawingBuilder(
        scale=500,
        drawing_code="ME-01",
        drawing_title="MẶT BẰNG ĐIỆN CHIẾU SÁNG, EV & THOÁT NƯỚC",
        project_name=PROJ,
        subtitle="TỦ ĐIỆN MSB/DB-EV, 12 ĐÈN PHA LED, MƯƠNG CỐNG D300-400 & BẢNG BOQ",
    )
    b.add_tcvn_a3_frame()

    ox, oy = 29000.0, 44000.0
    L, W = 130000.0, 76000.0
    cy = oy + W / 2.0
    draw_master_base_1_500(b, ox, oy, is_mep=True)

    # 1. Tủ điện tổng MSB-KTX & các tủ nhánh DB-STAGE, DB-EV1, DB-EV2
    b.add_rect(ox + 123200.0, cy - 1800.0, 2200.0, 3600.0, layer="2_TUONG")
    b.add_text("MSB-KTX", (ox + 124300.0, cy + 3200.0), height_paper_mm=1.6, layer="0_KHUNG")
    # Tuyến cáp nguồn 3P-380V từ MSB đi 2 trạm sạc & 12 cột đèn pha
    b.add_line((ox + 123200.0, cy), (ox + 106200.0, cy + 27500.0), layer="1_TRUC", linetype="CENTER")
    b.add_line((ox + 123200.0, cy), (ox + 106200.0, cy - 27500.0), layer="1_TRUC", linetype="CENTER")

    # 12 Cột đèn pha LED H=7.8m (2x300W IP66)
    lamp_xs = [ox + 17000.0, ox + 39000.0, ox + 55000.0, ox + 73000.0, ox + 89000.0]
    for lx in lamp_xs:
        for sy in (-1, 1):
            ly = cy + sy * 26500.0
            b.add_circle((lx, ly), 1100.0, layer="2_TUONG")
    # Tuyến cáp chiếu sáng nối vòng 2 bên
    b.add_line((ox + 17000.0, cy + 26500.0), (ox + 106200.0, cy + 26500.0), layer="1_TRUC", linetype="CENTER")
    b.add_line((ox + 17000.0, cy - 26500.0), (ox + 106200.0, cy - 26500.0), layer="1_TRUC", linetype="CENTER")
    # 02 đèn quảng trường
    for sy in (-1, 1):
        b.add_circle((ox + 87000.0, cy + sy * 14500.0), 1100.0, layer="2_TUONG")

    # 2. Hệ thống thoát nước mưa: 10 Hố ga 600×600 + tuyến cống BTCT D300-D400 (i=0.5%)
    for gx in (ox + 14000.0, ox + 44500.0, ox + 76000.0, ox + 102000.0, ox + 123000.0):
        for sy in (-1, 1):
            gy = cy + sy * 35500.0
            b.add_rect(gx - 900.0, gy - 900.0, 1800.0, 1800.0, layer="2_TUONG")
    b.add_line((ox + 14000.0, cy + 35500.0), (ox + 123000.0, cy + 35500.0), layer="3_THAY", linetype="DASHED")
    b.add_line((ox + 14000.0, cy - 35500.0), (ox + 123000.0, cy - 35500.0), layer="3_THAY", linetype="DASHED")

    # 02 Bể tự hoại 3 ngăn V=8m³ sau 02 nhà WC
    for sy in (-1, 1):
        b.add_rect(ox + 122600.0, cy + sy * 24200.0 - 2000.0, 3200.0, 4000.0, layer="2_TUONG")

    b.add_text("CÁP NGẦM 4x25mm² (EV) & 4x10mm² (ĐÈN)", (ox + 61000.0, cy + 20000.0), height_paper_mm=1.65)
    b.add_text("TUYẾN CỐNG THOÁT MƯA BTCT D300-D400 (i=0.5%)", (ox + 61000.0, oy - 3500.0), height_paper_mm=1.65)

    # Dim tổng
    b.add_dim_h(ox, ox + L, oy - 8000.0, oy - 16000.0)
    b.add_dim_v(oy, oy + W, ox - 8000.0, ox - 16000.0)

    # Cột Bảng Tổng Hợp Khối Lượng Thi Công (BOQ) bên phải
    tx = 169000.0
    b.add_text("BẢNG TỔNG HỢP KHỐI LƯỢNG (BOQ)", (tx + 17000.0, 134500.0), height_paper_mm=1.9, layer="0_KHUNG")
    boq = [
        ("1. Cỏ nhân tạo 50mm", "1,450 m²"),
        ("2. Sơn Acrylic 6 lớp", "1,500 m²"),
        ("3. Đường chạy Tartan", "1,320 m²"),
        ("4. Đá Terrazzo vỉa hè", "3,680 m²"),
        ("5. Sân khấu + LED", "01 cụm"),
        ("6. Khán đài BTCT", "01 cụm"),
        ("7. Nhà WC công cộng", "02 nhà"),
        ("8. Trạm sạc xe điện", "02 trạm"),
        ("9. Đèn pha LED 7.8m", "12 cột"),
        ("10. Cống D300-D400", "290 md"),
        ("11. Hố ga 600x600", "10 hố"),
        ("12. Bể tự hoại 8m³", "02 bể"),
    ]
    b.add_rect(tx, 58000.0, 34000.0, 73000.0, layer="0_KHUNG")
    for idx, (k, v) in enumerate(boq):
        yy = 128000.0 - idx * 5900.0
        b.add_line((tx, yy - 2950.0), (tx + 34000.0, yy - 2950.0), layer="3_THAY")
        b.add_text(k, (tx + 1000.0, yy), height_paper_mm=1.5, align=TextEntityAlignment.MIDDLE_LEFT)
        b.add_text(v, (tx + 33000.0, yy), height_paper_mm=1.5, align=TextEntityAlignment.MIDDLE_RIGHT)

    # Chú giải kỹ thuật MEP dưới-trái
    b.add_text("THUYẾT MINH MEP: Nguồn 3P-380V/250A -> MSB-KTX; Trạm sạc EV dùng RCBO 16A-30mA/lộ; Tiếp địa an toàn R <= 4 Ohm.",
               (16000.0, 14500.0), height_paper_mm=1.6, align=TextEntityAlignment.MIDDLE_LEFT)
    b.add_text("Thoát nước mưa tách riêng thoát nước thải WC; Toàn bộ cáp ngầm đi trong ống HDPE gân xoắn chôn sâu >= 0.7m.",
               (16000.0, 9500.0), height_paper_mm=1.6, align=TextEntityAlignment.MIDDLE_LEFT)

    out = OUT_DIR / "08_ME01_Dien_EV_ThoatNuoc_BOQ.dxf"
    b.save(out)
    return out


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    builders = [
        (build_kt01, "KT-01_A3", 500),
        (build_kt02, "KT-02_A3", 500),
        (build_kt03, "KT-03_A3", 200),
        (build_kt04, "KT-04_A3", 100),
        (build_kt05, "KT-05_A3", 100),
        (build_kc01, "KC-01_A3", 20),
        (build_kc02, "KC-02_A3", 25),
        (build_me01, "ME-01_A3", 500),
    ]

    entries = []
    all_ok = True
    qa_lines = ["=" * 80, f"BÁO CÁO QA HỒ SƠ BẢN VẼ THI CÔNG TCVN — {PROJ}", "=" * 80]

    for fn, tab, sc in builders:
        dxf_path = fn()
        res = audit_dxf(dxf_path)
        st = "ĐẠT" if res["passed"] else "KHÔNG ĐẠT"
        if not res["passed"]:
            all_ok = False
        line = (
            f"[{st}] {res['file']} | entities={res['entities_total']} | dims={res['dimension_count']} "
            f"| hatches={res['hatch_count']} | dup={res['duplicate_segments']} | open_walls={res['open_wall_polylines']} "
            f"| text_overlaps={len(res['text_overlaps'])} | dxf_audit={res['dxf_audit_errors']}"
        )
        print(line)
        qa_lines.append(line)
        if res["layer_issues"]:
            print("  ! Layers:", res["layer_issues"])
            qa_lines.append("  ! Layers: " + str(res["layer_issues"]))
        for t1, t2 in res["text_overlaps"]:
            print(f"  ! Overlap: {t1!r} <-> {t2!r}")
            qa_lines.append(f"  ! Overlap: {t1!r} <-> {t2!r}")
        entries.append((dxf_path, tab, sc))

    # Gộp 1 file CAD in ngay khổ A3
    master_dxf = OUT_DIR / "KhuTheThao_SuKien_KTX_130x76m_FULL_8BanVe_1File.dxf"
    merge_dxf_to_a3(entries, master_dxf)
    mres = audit_dxf(master_dxf)
    mst = "ĐẠT" if mres["passed"] else "KHÔNG ĐẠT"
    if not mres["passed"]:
        all_ok = False
    mline = (
        f"[{mst}] MASTER {mres['file']} | entities={mres['entities_total']} | dims={mres['dimension_count']} "
        f"| dup={mres['duplicate_segments']} | open_walls={mres['open_wall_polylines']} "
        f"| text_overlaps={len(mres['text_overlaps'])} | dxf_audit={mres['dxf_audit_errors']}"
    )
    print(mline)
    qa_lines.append("-" * 80)
    qa_lines.append(mline)
    (OUT_DIR / "00_BaoCao_QA_TCVN.txt").write_text("\n".join(qa_lines) + "\n", encoding="utf-8")

    # Render PNG cho từng tờ + gộp thành 1 PDF A3 nhiều trang
    png_paths = []
    for dxf_path, tab, _ in entries:
        png_path = OUT_DIR / "preview_png" / (dxf_path.stem + ".png")
        render_dxf_to_png(dxf_path, png_path, dpi=180)
        png_paths.append(png_path)
        print(f"[PNG] {png_path.name}")

    from PIL import Image
    imgs = [Image.open(p).convert("RGB") for p in png_paths]
    pdf_path = OUT_DIR / "HoSo_BanVeThiCong_KTX_130x76m_8To_A3.pdf"
    imgs[0].save(str(pdf_path), save_all=True, append_images=imgs[1:], resolution=180.0)
    print(f"[PDF] {pdf_path.name} ({len(imgs)} trang A3)")

    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
