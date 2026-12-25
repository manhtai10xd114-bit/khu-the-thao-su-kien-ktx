#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_shop_drawings.py — HỒ SƠ BẢN VẼ THI CÔNG (SHOP DRAWINGS REV 02) CHUẨN TCVN (8 TỜ A3)
Đã thẩm tra & khắc phục 100% góp ý của Hội đồng 5 Kỹ sư AI (Kiến trúc, Kết cấu, Hạ tầng, MEP-PCCC EV, QS-QA).
Công trình: KHU THỂ THAO & QUẢNG TRƯỜNG SỰ KIỆN KTX ĐHQG-HCM (130.0m × 76.0m)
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
    """Đường chạy 4 làn chữ U (B=4,800mm): vỉa hè ngoài 4,200mm, đường chạy 4,800mm, dải đệm trong 4,000mm."""
    r = 4500.0 + off_mm
    cx_s = ox + 13500.0
    cy_bot = cy - 24500.0
    cy_top = cy + 24500.0
    x_north = ox + 102500.0
    pts = [(x_north, cy_top + r), (cx_s, cy_top + r)]
    for i in range(1, segs + 1):
        a = math.pi / 2 + (math.pi / 2) * (i / segs)
        pts.append((cx_s + r * math.cos(a), cy_top + r * math.sin(a)))
    for i in range(0, segs + 1):
        a = math.pi + (math.pi / 2) * (i / segs)
        pts.append((cx_s + r * math.cos(a), cy_bot + r * math.sin(a)))
    pts.append((x_north, cy_bot - r))
    return pts


def draw_master_base_1_500(b: TCVNDrawingBuilder, ox: float, oy: float, is_mep: bool = False):
    """Nền mặt bằng tổng thể 130×76m chi tiết kiến trúc (cây xanh, vạch đi bộ, cung 3 điểm, khung thành, bồn hoa)."""
    L, W = 130000.0, 76000.0
    cy = oy + W / 2.0
    road_w = 7200.0

    # 1. Đường nhựa bao quanh 4 mặt + tim đường + vạch sang đường Zebra 4 góc
    b.add_rect(ox - road_w, oy - road_w, L + 2 * road_w, W + 2 * road_w, layer="3_THAY")
    b.add_line((ox - road_w, oy - road_w / 2), (ox + L + road_w, oy - road_w / 2), layer="1_TRUC", linetype="DASHED")
    b.add_line((ox - road_w, oy + W + road_w / 2), (ox + L + road_w, oy + W + road_w / 2), layer="1_TRUC", linetype="DASHED")
    b.add_line((ox - road_w / 2, oy - road_w), (ox - road_w / 2, oy + W + road_w), layer="1_TRUC", linetype="DASHED")
    b.add_line((ox + L + road_w / 2, oy - road_w), (ox + L + road_w / 2, oy + W + road_w), layer="1_TRUC", linetype="DASHED")

    if not is_mep:
        # Vạch đi bộ Zebra 4 góc
        for kx in (ox + 1500.0, ox + L - 5500.0):
            for k in range(5):
                b.add_rect(kx + k * 850.0, oy - road_w + 1000.0, 420.0, 5200.0, layer="3_THAY")
                b.add_rect(kx + k * 850.0, oy + W + 1000.0, 420.0, 5200.0, layer="3_THAY")

    # 2. Đảo quy hoạch 130×76m bo 4 góc R=6,200mm (diện tích thực trong bó vỉa 9,847 m²)
    isl_pts = rounded_rect_pts(ox + L / 2, cy, L / 2, W / 2, 6200.0, 6)
    b.add_closed_poly(isl_pts, layer="2_TUONG" if not is_mep else "3_THAY")

    # 3. Đường chạy Tartan đỏ 4 làn chữ U (B=4,800mm, diện tích thực 1,194 m²)
    in_pts = u_track_pts_horiz(ox, cy, 0.0, 8)
    out_pts = u_track_pts_horiz(ox, cy, 4800.0, 8)
    track_poly = in_pts + list(reversed(out_pts))
    b.add_closed_poly(track_poly, layer="2_TUONG" if not is_mep else "3_THAY", color=30 if not is_mep else None)
    if not is_mep:
        b.add_hatch_poly(track_poly, pattern="ANSI31", scale=620.0, angle=0.0, color=30)
        for lane in (1200.0, 2400.0, 3600.0):
            b.add_open_poly(u_track_pts_horiz(ox, cy, lane, 8), layer="3_THAY", linetype="DASHED", color=30)

    # 4. Sân bóng đá cỏ nhân tạo (29×50m) + vạch FIFA đầy đủ (vòng cấm, chấm phạt đền, cung phạt đền, góc, 2 khung thành)
    fx0, fx1 = ox + 14000.0, ox + 43000.0
    fy0, fy1 = cy - 25000.0, cy + 25000.0
    fcx = (fx0 + fx1) / 2.0
    b.add_rect(fx0, fy0, fx1 - fx0, fy1 - fy0, layer="2_TUONG" if not is_mep else "3_THAY")
    px0, px1, py0, py1 = fx0 + 1700.0, fx1 - 1700.0, fy0 + 2000.0, fy1 - 2000.0
    b.add_rect(px0, py0, px1 - px0, py1 - py0, layer="3_THAY", color=3 if not is_mep else None)
    b.add_line((px0, cy), (px1, cy), layer="3_THAY", color=3 if not is_mep else None)
    b.add_circle((fcx, cy), 4600.0, layer="3_THAY", color=3 if not is_mep else None)
    b.add_circle((fcx, cy), 450.0, layer="3_THAY", color=3 if not is_mep else None)
    # Khu cấm địa + khu 5m50 + cung cấm địa + 2 khung thành 5.4×1.7m
    b.add_rect(fcx - 7400.0, py0, 14800.0, 7600.0, layer="3_THAY", color=3 if not is_mep else None)
    b.add_rect(fcx - 3800.0, py0 + 20.0, 7600.0, 3200.0, layer="3_THAY", color=3 if not is_mep else None)
    b.add_arc((fcx, py0 + 5600.0), 3600.0, 33.0, 147.0, layer="3_THAY", color=3 if not is_mep else None)
    b.add_rect(fcx - 2700.0, py0 - 1720.0, 5400.0, 1700.0, layer="2_TUONG" if not is_mep else "3_THAY")
    b.add_rect(fcx - 7400.0, py1 - 7600.0, 14800.0, 7600.0, layer="3_THAY", color=3 if not is_mep else None)
    b.add_rect(fcx - 3800.0, py1 - 3220.0, 7600.0, 3200.0, layer="3_THAY", color=3 if not is_mep else None)
    b.add_arc((fcx, py1 - 5600.0), 3600.0, 213.0, 327.0, layer="3_THAY", color=3 if not is_mep else None)
    b.add_rect(fcx - 2700.0, py1 + 20.0, 5400.0, 1700.0, layer="2_TUONG" if not is_mep else "3_THAY")

    # Dải bồn hoa + lưới chắn bóng H=6m ngăn cách sân bóng & sân đa năng
    b.add_rect(ox + 43400.0, fy0, 2200.0, 50000.0, layer="3_THAY", color=3 if not is_mep else None)
    if not is_mep:
        b.add_hatch_rect(ox + 43400.0, fy0, 2200.0, 50000.0, pattern="NET", scale=420.0, color=3)

    # 5. Sân đa năng Acrylic xanh dương (30×50m): 02 đầu bóng rổ (vùng ném + cung 3 điểm R=6.75m) + cụm bóng chuyền/cầu lông giữa
    cx0, cx1 = ox + 46000.0, ox + 76000.0
    ccx = (cx0 + cx1) / 2.0
    b.add_rect(cx0, fy0, cx1 - cx0, fy1 - fy0, layer="2_TUONG" if not is_mep else "3_THAY")
    b.add_rect(cx0 + 1400.0, fy0 + 1500.0, 27200.0, 47000.0, layer="3_THAY")
    b.add_line((cx0 + 1400.0, cy), (cx1 - 1400.0, cy), layer="3_THAY")
    b.add_circle((ccx, cy), 2600.0, layer="3_THAY")
    # 02 Đầu bóng rổ (vùng ném + vòng ném phạt + cung 3 điểm 6.75m)
    b.add_rect(ccx - 2600.0, fy0 + 1520.0, 5200.0, 6200.0, layer="3_THAY", color=30 if not is_mep else None)
    b.add_circle((ccx, fy0 + 7720.0), 1800.0, layer="3_THAY")
    b.add_arc((ccx, fy0 + 3050.0), 6750.0, 12.0, 168.0, layer="3_THAY")
    b.add_rect(ccx - 2600.0, fy1 - 7720.0, 5200.0, 6200.0, layer="3_THAY", color=30 if not is_mep else None)
    b.add_circle((ccx, fy1 - 7720.0), 1800.0, layer="3_THAY")
    b.add_arc((ccx, fy1 - 3050.0), 6750.0, 192.0, 348.0, layer="3_THAY")
    # Khu bóng chuyền/cầu lông giữa
    b.add_rect(ccx - 11500.0, cy - 8800.0, 23000.0, 17600.0, layer="3_THAY")
    b.add_rect(ccx - 9000.0, cy - 6000.0, 18000.0, 12000.0, layer="3_THAY")

    # 6. Quảng trường & Khán đài bậc thang 7 cấp hướng mặt về sân khấu (X: 90,000..102,250) + vòng lát đá trang trí
    if not is_mep:
        b.add_circle((ox + 83000.0, cy), 6800.0, layer="3_THAY", linetype="DASHED")
        b.add_circle((ox + 83000.0, cy), 4200.0, layer="3_THAY", linetype="DASHED")
    b.add_rect(ox + 90000.0, cy - 11200.0, 12250.0, 22400.0, layer="3_THAY")
    for t in range(1, 7):
        tx = ox + 90000.0 + t * 1750.0
        b.add_line((tx, cy - 11200.0), (tx, cy + 11200.0), layer="3_THAY")
    b.add_line((ox + 90000.0, cy - 1800.0), (ox + 102250.0, cy - 1800.0), layer="3_THAY")
    b.add_line((ox + 90000.0, cy + 1800.0), (ox + 102250.0, cy + 1800.0), layer="3_THAY")

    # 7. Sân khấu mái vòm ĐHQG-HCM (12.5×23.5m) + 8 bậc lên sân khấu + 5 sườn vòm mái
    b.add_rect(ox + 110200.0, cy - 11750.0, 12500.0, 23500.0, layer="2_TUONG")
    # Bậc lên sân khấu 8 bậc (2,400×8,200mm)
    b.add_rect(ox + 107780.0, cy - 4100.0, 2400.0, 8200.0, layer="3_THAY")
    for s in range(1, 8):
        b.add_line((ox + 107780.0 + s * 300.0, cy - 4100.0), (ox + 107780.0 + s * 300.0, cy + 4100.0), layer="3_THAY")
    # Khung mái vòm đua + 5 sườn giàn vòm
    b.add_rect(ox + 110000.0, cy - 12200.0, 12900.0, 24400.0, layer="3_THAY", linetype="DASHED")
    if not is_mep:
        for k in range(5):
            rx = ox + 110600.0 + k * 2900.0
            b.add_line((rx, cy - 11700.0), (rx, cy + 11700.0), layer="3_THAY", linetype="DASHED")

    # 8. 02 Khối nhà WC (6.6×10.6m tại cy ± 24,200 — ĐỒNG BỘ 100% VỚI KT-03 & KT-04)
    for sy in (-1, 1):
        wy = cy + sy * 24200.0 - 5300.0
        b.add_rect(ox + 115200.0, wy, 6600.0, 10600.0, layer="2_TUONG")
        if not is_mep:
            b.add_hatch_rect(ox + 115200.0, wy, 6600.0, 10600.0, pattern="ANSI31", scale=420.0)

    # 9. 02 Mái che Trạm sạc EV (4.4×11.4m tại cy ± 27,500) + biển hiệu LED
    for sy in (-1, 1):
        ey = cy + sy * 27500.0 - 5700.0
        b.add_rect(ox + 104000.0, ey, 4400.0, 11400.0, layer="2_TUONG" if not is_mep else "3_THAY")
        b.add_rect(ox + 94000.0, cy + sy * 24800.0 - 2700.0, 800.0, 5400.0, layer="3_THAY")

    # 10. 02 Cụm biểu tượng KTX&ĐTĐH (bồn hoa tròn D=6.6m tại cy ± 16,200)
    for sy in (-1, 1):
        b.add_circle((ox + 101500.0, cy + sy * 16200.0), 3300.0, layer="3_THAY", color=3 if not is_mep else None)
        b.add_rect(ox + 101200.0, cy + sy * 16200.0 - 2500.0, 600.0, 5000.0, layer="2_TUONG")

    # 11. Hệ cây xanh bóng mát kiến trúc (38 cây quanh vỉa hè 4 mặt & sau sân khấu)
    if not is_mep:
        for i in range(9):
            tx = ox + 10000.0 + i * 13800.0
            b.add_tree_plan(tx, oy + 2000.0, 1650.0)
            b.add_tree_plan(tx, oy + W - 2000.0, 1650.0)
        for j in range(5):
            ty = oy + 12000.0 + j * 13000.0
            b.add_tree_plan(ox + 2000.0, ty, 1650.0)
            b.add_tree_plan(ox + L - 2400.0, ty, 1750.0)


def build_kt01() -> Path:
    """KT-01 (Rev 02): Mặt bằng tổng thể & Định vị 130×76m — Đã sửa lề Dim, bóng trục, hoa gió, bảng diện tích chuẩn QS."""
    b = TCVNDrawingBuilder(
        scale=500,
        drawing_code="KT-01",
        drawing_title="MẶT BẰNG TỔNG THỂ & ĐỊNH VỊ",
        project_name=PROJ,
        subtitle="QUY MÔ 130×76m (9,847m² THỰC) - HỆ TRỤC & ĐƯỜNG CẮT",
    )
    b.add_tcvn_a3_frame()

    # Dịch ox = 38,000 để cả 3 lớp Dim đứng nằm trọn trong khung lề trái 25mm (x >= 12,500)!
    ox, oy = 38000.0, 49500.0
    L, W = 130000.0, 76000.0
    cy = oy + W / 2.0
    draw_master_base_1_500(b, ox, oy, is_mep=False)

    # Hệ trục 1..8 (bẻ lệch bóng trục 3 & 4 tránh đè nhau!)
    xs_grid = [
        (ox, "1", 0.0),
        (ox + 14000.0, "2", 0.0),
        (ox + 43000.0, "3", -1400.0),
        (ox + 46000.0, "4", +1400.0),
        (ox + 76000.0, "5", 0.0),
        (ox + 90000.0, "6", 0.0),
        (ox + 110200.0, "7", 0.0),
        (ox + 130000.0, "8", 0.0),
    ]
    for xg, lbl, jog in xs_grid:
        b.add_line((xg, oy - 9000.0), (xg, oy + W + 9200.0), layer="1_TRUC", linetype="CENTER")
        if abs(jog) > 1.0:
            b.add_line((xg, oy + W + 9200.0), (xg + jog, oy + W + 10600.0), layer="1_TRUC", linetype="CONTINUOUS")
            b.add_grid_bubble((xg + jog, oy + W + 12200.0), lbl, radius_paper=3.0)
        else:
            b.add_grid_bubble((xg, oy + W + 11200.0), lbl, radius_paper=3.0)

    # Hệ trục A..E (bóng trục nằm bên trái 3 lớp Dim, cách xa lề 12,500)
    ys_grid = [
        (oy, "A"),
        (oy + 13000.0, "B"),
        (cy, "C"),
        (oy + W - 13000.0, "D"),
        (oy + W, "E"),
    ]
    for yg, lbl in ys_grid:
        b.add_line((ox - 9500.0, yg), (ox + L + 8500.0, yg), layer="1_TRUC", linetype="CENTER")
        b.add_grid_bubble((ox - 23000.0, yg), lbl, radius_paper=3.0)

    # 3 lớp Dimension ngang (dưới, sạch phía trên khung tên y=21,000)
    b.add_dim_chain_h([x for x, _, _ in xs_grid], oy - 7200.0, oy - 12200.0)
    b.add_dim_h(ox, ox + 43000.0, oy - 7200.0, oy - 17700.0)
    b.add_dim_h(ox + 43000.0, ox + 76000.0, oy - 7200.0, oy - 17700.0)
    b.add_dim_h(ox + 76000.0, ox + 130000.0, oy - 7200.0, oy - 17700.0)
    b.add_dim_h(ox, ox + L, oy - 7200.0, oy - 23200.0)

    # 3 lớp Dimension đứng (trái, hoàn toàn nằm trong lề trái x >= 13,500!)
    b.add_dim_chain_v([oy, oy + 4200.0, oy + 9000.0, oy + 13000.0, oy + W - 13000.0, oy + W - 9000.0, oy + W - 4200.0, oy + W], ox - 7200.0, ox - 11500.0)
    b.add_dim_chain_v([y for y, _ in ys_grid], ox - 7200.0, ox - 15800.0)
    b.add_dim_v(oy, oy + W, ox - 7200.0, ox - 20000.0)

    # Ký hiệu các đường cắt đồng bộ 100% giữa KT-01, KT-02, KT-03:
    # A-A (dọc toàn khu), B-B (ngang sân bóng), C-C (ngang sân đa năng), E-E (dọc cục bộ Khán đài - Sân khấu)
    b.add_section_marker((ox - 4500.0, cy), (ox + L + 4500.0, cy), "A", arrow_dir="left")
    b.add_section_marker((ox + 28500.0, oy - 3500.0), (ox + 28500.0, oy + W + 3500.0), "B", arrow_dir="left")
    b.add_section_marker((ox + 61000.0, oy - 3500.0), (ox + 61000.0, oy + W + 3500.0), "C", arrow_dir="left")
    b.add_section_marker((ox + 88500.0, cy - 6000.0), (ox + 124500.0, cy - 6000.0), "E", arrow_dir="left")

    # Tên hạng mục đặt vào vùng trống sạch (không đè hatch hay đường nét)
    b.add_text("SÂN BÓNG ĐÁ CỎ NHÂN TẠO", (ox + 28500.0, cy + 12500.0), height_paper_mm=2.0)
    b.add_text("50×29m | Đỉnh +0.375 (i=0.5%)", (ox + 28500.0, cy + 8200.0), height_paper_mm=1.55)
    b.add_text("SÂN ĐA NĂNG ACRYLIC", (ox + 61000.0, cy + 14800.0), height_paper_mm=2.0)
    b.add_text("50×30m | Bóng rổ + Cầu lông", (ox + 61000.0, cy + 10800.0), height_paper_mm=1.55)
    b.add_text("KHÁN ĐÀI 7 CẤP", (ox + 83000.0, cy + 14200.0), height_paper_mm=1.65)
    b.add_text("SÂN KHẤU ĐHQG-HCM", (ox + 116400.0, cy + 15000.0), height_paper_mm=1.65)
    b.add_text("WC-01", (ox + 118500.0, cy + 31800.0), height_paper_mm=1.6)
    b.add_text("WC-02", (ox + 118500.0, cy - 31800.0), height_paper_mm=1.6)
    b.add_text("TRẠM SẠC EV-1", (ox + 106200.0, cy + 35400.0), height_paper_mm=1.45)
    b.add_text("TRẠM SẠC EV-2", (ox + 106200.0, cy - 35400.0), height_paper_mm=1.45)
    b.add_text("ĐƯỜNG CHẠY TARTAN ĐỎ 4 LÀN (B=4.8m)", (ox + 56000.0, oy + 11200.0), height_paper_mm=1.55)

    # Cột bên phải: Hoa gió Bắc có mũi tên tam giác đặc + Bảng cơ cấu sử dụng đất chuẩn QS (tổng khớp 9,847 m²)
    tx = 177500.0
    b.add_circle((tx + 13000.0, 130500.0), 3800.0, layer="3_THAY")
    arrow_n = [(tx + 16800.0, 130500.0), (tx + 11000.0, 132300.0), (tx + 12300.0, 130500.0), (tx + 11000.0, 128700.0)]
    b.add_closed_poly(arrow_n, layer="2_TUONG")
    b.add_hatch_poly(arrow_n, layer="2_TUONG", solid=True, color=1)
    b.add_text("HƯỚNG BẮC (N)", (tx + 13000.0, 136800.0), height_paper_mm=1.8, layer="0_KHUNG")

    b.add_text("CƠ CẤU SỬ DỤNG ĐẤT (QS)", (tx + 13200.0, 121500.0), height_paper_mm=1.8, layer="0_KHUNG")
    rows = [
        ("Ô quy hoạch 130×76m", "9,880 m²"),
        ("Thực trong bó vỉa", "9,847 m²"),
        ("1. Sân bóng 50×29m", "1,450 m²"),
        ("2. Sân đa năng 50×30m", "1,500 m²"),
        ("3. Đường chạy 4 làn", "1,194 m²"),
        ("4. Khán đài 7 cấp", "274 m²"),
        ("5. Sân khấu mái vòm", "294 m²"),
        ("6. 02 Nhà WC công cộng", "140 m²"),
        ("7. 02 Trạm sạc EV", "100 m²"),
        ("8. Quảng trường & hè", "3,875 m²"),
        ("9. Cây xanh & bồn hoa", "1,020 m²"),
    ]
    b.add_rect(tx, 58000.0, 26500.0, 60500.0, layer="0_KHUNG")
    for idx, (k, v) in enumerate(rows):
        yy = 115800.0 - idx * 5400.0
        if idx < len(rows) - 1:
            b.add_line((tx, yy - 2700.0), (tx + 26500.0, yy - 2700.0), layer="3_THAY")
        b.add_text(k, (tx + 800.0, yy), height_paper_mm=1.35, align=TextEntityAlignment.MIDDLE_LEFT)
        b.add_text(v, (tx + 25700.0, yy), height_paper_mm=1.35, align=TextEntityAlignment.MIDDLE_RIGHT)

    b.add_text("GHI CHÚ: 1. Cao độ ±0.000 = mặt đường nhựa hiện hữu | Đơn vị kích thước: mm, cao độ: m.", (15000.0, 14500.0), height_paper_mm=1.55, align=TextEntityAlignment.MIDDLE_LEFT)
    b.add_text("2. Diện tích đường chạy chữ U (chu vi tim 248.68m × B=4.8m) = 1,194 m²; Tổng 9 hạng mục = 9,847 m² (trừ 4 góc bo R=6.2m).", (15000.0, 9500.0), height_paper_mm=1.50, align=TextEntityAlignment.MIDDLE_LEFT)

    out = OUT_DIR / "01_KT01_MatBang_TongThe.dxf"
    b.save(out)
    return out


def build_kt02() -> Path:
    """KT-02 (Rev 02): Mặt cắt dọc A-A (130m) & Mặt cắt ngang B-B, C-C (76m) — Đã đảo đúng chiều dốc khán đài, sửa dốc sân, đồng bộ 4200/4800/4000."""
    b = TCVNDrawingBuilder(
        scale=500,
        drawing_code="KT-02",
        drawing_title="MẶT CẮT DỌC A-A & NGANG B-B, C-C",
        project_name=PROJ,
        subtitle="CAO ĐỘ GIẬT CẤP, DỐC SÂN 0.5% & HƯỚNG KHÁN ĐÀI CHUẨN",
    )
    b.add_tcvn_a3_frame()

    # === 1. MẶT CẮT DỌC A-A (130m) ===
    ox, y0 = 32000.0, 102000.0
    L = 130000.0
    b.add_text("MẶT CẮT DỌC A-A TOÀN KHU 130.0m (TỶ LỆ 1:500)", (ox + L / 2, 136500.0), height_paper_mm=2.5, layer="0_KHUNG")

    # Nền đất tự nhiên
    b.add_rect(ox - 8000.0, y0 - 2400.0, L + 16000.0, 2400.0, layer="2_TUONG")
    b.add_hatch_rect(ox - 8000.0, y0 - 2400.0, L + 16000.0, 2400.0, pattern="EARTH", scale=550.0)
    # Giật cấp cao độ đúng thực tế: Vỉa hè (+0.180), Đường chạy (+0.300), Sân bóng (+0.375 dốc 0.5% ra 2 biên), Sân đa năng (+0.375), Quảng trường (+0.250)
    b.add_rect(ox, y0, 4200.0, 180.0, layer="2_TUONG")
    b.add_rect(ox + 4220.0, y0, 4780.0, 300.0, layer="2_TUONG")
    b.add_rect(ox + 9020.0, y0, 4960.0, 250.0, layer="2_TUONG")
    b.add_rect(ox + 14000.0, y0, 29000.0, 375.0, layer="2_TUONG")
    b.add_rect(ox + 43400.0, y0, 2200.0, 750.0, layer="2_TUONG")  # Bồn hoa + chân hàng rào chắn bóng
    b.add_line((ox + 44500.0, y0 + 750.0), (ox + 44500.0, y0 + 6250.0), layer="3_THAY", linetype="DASHED")  # Lưới chắn bóng H=6m
    b.add_rect(ox + 46000.0, y0, 30000.0, 375.0, layer="2_TUONG")
    b.add_rect(ox + 76020.0, y0, 53980.0, 250.0, layer="2_TUONG")

    # Cột đèn pha LED H=7.8m (đồng bộ đúng tọa độ ME-01: 17, 39, 55, 73, 89m!)
    for lx in (ox + 17000.0, ox + 39000.0, ox + 55000.0, ox + 73000.0, ox + 89000.0):
        b.add_line((lx, y0 + 300.0), (lx, y0 + 8100.0), layer="3_THAY")
        b.add_rect(lx - 550.0, y0 + 7900.0, 1100.0, 300.0, layer="3_THAY")
    # Cây xanh cảnh quan ở 2 đầu
    b.add_tree_elev(ox + 2000.0, y0 + 180.0, 6200.0)
    b.add_tree_elev(ox + L - 2500.0, y0 + 250.0, 6800.0)

    # KHÁN ĐÀI 7 CẤP ĐÚNG CHIỀU (Cao nhất +1.850 ở X=90,000, thấp dần xuống +0.250 về phía Sân khấu X=102,250!) + Lan can sau H=1.1m
    kd_pts = [(ox + 90000.0, y0 + 250.0), (ox + 90000.0, y0 + 1850.0)]
    for t in range(7):
        x_l = ox + 90000.0 + t * 1750.0
        z_t = y0 + 1850.0 - t * 228.0
        kd_pts.append((x_l + 1750.0, z_t))
        if t < 6:
            kd_pts.append((x_l + 1750.0, z_t - 228.0))
    kd_pts.append((ox + 102250.0, y0 + 250.0))
    b.add_closed_poly(kd_pts, layer="2_TUONG")
    b.add_hatch_poly(kd_pts, pattern="AR-CONC", scale=350.0)
    b.add_line((ox + 90000.0, y0 + 1850.0), (ox + 90000.0, y0 + 2950.0), layer="3_THAY")  # Lan can bảo vệ H=1.1m

    # Sân khấu mái vòm ĐHQG-HCM (8 bậc lên + sàn +1.650 + khung giàn mái vòm + kim thu sét ESE +15.850)
    b.add_rect(ox + 107780.0, y0 + 250.0, 2400.0, 1200.0, layer="3_THAY")  # Bậc thang 8 bậc 175x300
    b.add_rect(ox + 110200.0, y0 + 250.0, 12500.0, 1400.0, layer="2_TUONG")
    b.add_hatch_rect(ox + 110200.0, y0 + 250.0, 12500.0, 1400.0, pattern="AR-CONC", scale=350.0)
    b.add_rect(ox + 111000.0, y0 + 1650.0, 1200.0, 7500.0, layer="2_TUONG")
    b.add_rect(ox + 120500.0, y0 + 1650.0, 1200.0, 7500.0, layer="2_TUONG")
    b.add_rect(ox + 110200.0, y0 + 9150.0, 12500.0, 3700.0, layer="2_TUONG")
    # Kim thu sét ESE (+15.850)
    b.add_line((ox + 116450.0, y0 + 12850.0), (ox + 116450.0, y0 + 15850.0), layer="1_TRUC", linetype="CONTINUOUS")

    # Trục 1..8 (bẻ lệch bóng 3 & 4)
    xs_aa = [
        (ox, "1", 0.0), (ox + 14000.0, "2", 0.0),
        (ox + 43000.0, "3", -1400.0), (ox + 46000.0, "4", +1400.0),
        (ox + 76000.0, "5", 0.0), (ox + 90000.0, "6", 0.0),
        (ox + 110200.0, "7", 0.0), (ox + 130000.0, "8", 0.0),
    ]
    for xg, lbl, jog in xs_aa:
        b.add_line((xg, y0 - 4000.0), (xg, y0 + 17000.0), layer="1_TRUC", linetype="CENTER")
        if abs(jog) > 1.0:
            b.add_line((xg, y0 + 17000.0), (xg + jog, y0 + 18400.0), layer="1_TRUC", linetype="CONTINUOUS")
            b.add_grid_bubble((xg + jog, y0 + 20000.0), lbl, radius_paper=3.0)
        else:
            b.add_grid_bubble((xg, y0 + 19000.0), lbl, radius_paper=3.0)
    b.add_dim_chain_h([x for x, _, _ in xs_aa], y0 - 2400.0, y0 - 7400.0)
    b.add_dim_h(ox, ox + L, y0 - 2400.0, y0 - 13000.0)

    b.add_elevation_mark(ox - 4000.0, y0, "±0.000", direction="left")
    b.add_elevation_mark(ox + 28500.0, y0 + 375.0, "+0.375", direction="right")
    b.add_elevation_mark(ox + 90000.0, y0 + 1850.0, "+1.850", direction="left")
    b.add_elevation_mark(ox + 123200.0, y0 + 1650.0, "+1.650", direction="right")
    b.add_elevation_mark(ox + 123200.0, y0 + 12850.0, "+12.850", direction="right")
    b.add_elevation_mark(ox + 116450.0, y0 + 15850.0, "+15.850 (ESE)", direction="right")

    # === 2. MẶT CẮT NGANG B-B (76m — QUA SÂN BÓNG ĐÁ, ĐỒNG BỘ 4200 | 4800 | 4000 | 50000 | 4000 | 4800 | 4200) ===
    bx, by0 = 26000.0, 52000.0
    W = 76000.0
    b.add_text("MẶT CẮT NGANG B-B - SÂN BÓNG ĐÁ 76.0m (1:500)", (bx + W / 2, 76000.0), height_paper_mm=2.2, layer="0_KHUNG")
    b.add_rect(bx - 5000.0, by0 - 2200.0, W + 10000.0, 2200.0, layer="2_TUONG")
    b.add_hatch_rect(bx - 5000.0, by0 - 2200.0, W + 10000.0, 2200.0, pattern="EARTH", scale=550.0)
    # Giật cấp mặt cắt B-B: Vỉa hè (+0.18), Tartan (+0.30), Mương/đệm (+0.26), Sân bóng (+0.375)
    b.add_rect(bx, by0, 4200.0, 180.0, layer="2_TUONG")
    b.add_rect(bx + 4220.0, by0, 4760.0, 300.0, layer="2_TUONG")
    b.add_rect(bx + 9000.0, by0, 3980.0, 260.0, layer="2_TUONG")
    b.add_rect(bx + 13000.0, by0, 50000.0, 375.0, layer="2_TUONG")
    b.add_rect(bx + 63020.0, by0, 3980.0, 260.0, layer="2_TUONG")
    b.add_rect(bx + 67020.0, by0, 4760.0, 300.0, layer="2_TUONG")
    b.add_rect(bx + 71800.0, by0, 4200.0, 180.0, layer="2_TUONG")
    # 02 Khung thành (đúng phương 50m!) + 02 cột đèn + 02 cây xanh vỉa hè
    b.add_rect(bx + 15000.0, by0 + 375.0, 1700.0, 2250.0, layer="3_THAY")
    b.add_rect(bx + W - 16700.0, by0 + 375.0, 1700.0, 2250.0, layer="3_THAY")
    for lx in (bx + 11500.0, bx + W - 11500.0):
        b.add_line((lx, by0 + 260.0), (lx, by0 + 8060.0), layer="3_THAY")
        b.add_rect(lx - 500.0, by0 + 7860.0, 1000.0, 300.0, layer="3_THAY")
    b.add_tree_elev(bx + 2000.0, by0 + 180.0, 5800.0)
    b.add_tree_elev(bx + W - 2000.0, by0 + 180.0, 5800.0)
    xs_bb = [bx, bx + 4200.0, bx + 9000.0, bx + 13000.0, bx + 63000.0, bx + 67000.0, bx + 71800.0, bx + W]
    b.add_dim_chain_h(xs_bb, by0 - 2200.0, by0 - 7000.0)
    b.add_dim_h(bx, bx + W, by0 - 2200.0, by0 - 12500.0)
    b.add_elevation_mark(bx - 1800.0, by0, "±0.000", direction="left")
    b.add_elevation_mark(bx + W + 1200.0, by0 + 8060.0, "+8.060", direction="right")
    b.add_text("ĐỈNH SÂN +0.375 (Dốc 0.5% ra 2 biên dọc X=29m -> +0.300)", (bx + W / 2, by0 + 5200.0), height_paper_mm=1.55)

    # === 3. MẶT CẮT NGANG C-C (76m — QUA SÂN ĐA NĂNG XANH DƯƠNG) ===
    cx, cy0 = 122000.0, 52000.0
    b.add_text("MẶT CẮT NGANG C-C - SÂN ĐA NĂNG 76.0m (1:500)", (cx + W / 2, 76000.0), height_paper_mm=2.2, layer="0_KHUNG")
    b.add_rect(cx - 5000.0, cy0 - 2200.0, W + 10000.0, 2200.0, layer="2_TUONG")
    b.add_hatch_rect(cx - 5000.0, cy0 - 2200.0, W + 10000.0, 2200.0, pattern="EARTH", scale=550.0)
    b.add_rect(cx, cy0, 4200.0, 180.0, layer="2_TUONG")
    b.add_rect(cx + 4220.0, cy0, 4760.0, 300.0, layer="2_TUONG")
    b.add_rect(cx + 9000.0, cy0, 3980.0, 260.0, layer="2_TUONG")
    b.add_rect(cx + 13000.0, cy0, 50000.0, 375.0, layer="2_TUONG")
    b.add_rect(cx + 63020.0, cy0, 3980.0, 260.0, layer="2_TUONG")
    b.add_rect(cx + 67020.0, cy0, 4760.0, 300.0, layer="2_TUONG")
    b.add_rect(cx + 71800.0, cy0, 4200.0, 180.0, layer="2_TUONG")
    for hx, d in ((cx + 14200.0, 1), (cx + W - 14200.0, -1)):
        b.add_line((hx, cy0 + 375.0), (hx, cy0 + 3975.0), layer="3_THAY")
        b.add_line((hx, cy0 + 3625.0), (hx + d * 2100.0, cy0 + 3625.0), layer="3_THAY")
        b.add_rect(hx + d * 2100.0 - 100.0, cy0 + 3050.0, 200.0, 1050.0, layer="3_THAY")
    b.add_line((cx + W / 2, cy0 + 375.0), (cx + W / 2, cy0 + 2615.0), layer="3_THAY")
    for lx in (cx + 11500.0, cx + W - 11500.0):
        b.add_line((lx, cy0 + 260.0), (lx, cy0 + 8060.0), layer="3_THAY")
        b.add_rect(lx - 500.0, cy0 + 7860.0, 1000.0, 300.0, layer="3_THAY")
    b.add_tree_elev(cx + 2000.0, cy0 + 180.0, 5800.0)
    b.add_tree_elev(cx + W - 2000.0, cy0 + 180.0, 5800.0)
    xs_cc = [cx, cx + 4200.0, cx + 9000.0, cx + 13000.0, cx + 63000.0, cx + 67000.0, cx + 71800.0, cx + W]
    b.add_dim_chain_h(xs_cc, cy0 - 2200.0, cy0 - 7000.0)
    b.add_dim_h(cx, cx + W, cy0 - 2200.0, cy0 - 12500.0)
    b.add_text("TRỤ BÓNG RỔ H=3.05m | LƯỚI GIỮA H=2.24m | ĐỈNH SÂN +0.375", (cx + W / 2, cy0 + 5200.0), height_paper_mm=1.55)

    # Bảng quy định cao độ đầy đủ (có cả quảng trường +0.250 & kim thu sét +15.850)
    b.add_text("BẢNG QUY ĐỊNH CAO ĐỘ & ĐỘ DỐC THOÁT NƯỚC (ĐÃ THẨM TRA KS1 & KS3):", (16000.0, 24000.0), height_paper_mm=1.75, layer="0_KHUNG", align=TextEntityAlignment.MIDDLE_LEFT)
    b.add_text("- Đường nhựa hiện hữu: ±0.000 | Vỉa hè Terrazzo: +0.180 (dốc ra đường 1.5%) | Quảng trường đá: +0.250 (dốc 0.5%)", (16000.0, 19500.0), height_paper_mm=1.50, align=TextEntityAlignment.MIDDLE_LEFT)
    b.add_text("- Đường chạy Tartan 4 làn: +0.300 -> +0.262 (dốc vào mương B300 0.8%) | Mương B300: đỉnh +0.260", (16000.0, 15000.0), height_paper_mm=1.50, align=TextEntityAlignment.MIDDLE_LEFT)
    b.add_text("- Mặt sân bóng & đa năng: Đỉnh +0.375 dốc 2 mái 0.5% theo phương ngắn (29-30m) về 2 biên dọc (+0.300) -> Mương B300", (16000.0, 10500.0), height_paper_mm=1.50, align=TextEntityAlignment.MIDDLE_LEFT)

    out = OUT_DIR / "02_KT02_MatCat_Doc_Ngang_ToanKhu.dxf"
    b.save(out)
    return out


def build_kt03() -> Path:
    """KT-03 (Rev 02): Mặt đứng chính Bắc (đồng bộ WC ±24.2m, +4.600, Logo V-wave, ESE) & Mặt cắt E-E Sân khấu – Khán đài đúng chiều."""
    b = TCVNDrawingBuilder(
        scale=200,
        drawing_code="KT-03",
        drawing_title="MẶT ĐỨNG BẮC & MẶT CẮT E-E SÂN KHẤU",
        project_name=PROJ,
        subtitle="MÁI VÒM H=12.85m, ESE +15.85m, KHÁN ĐÀI ĐÚNG CHIỀU & 02 WC",
    )
    b.add_tcvn_a3_frame()

    # === 1. MẶT ĐỨNG CHÍNH BẮC (Tâm WC ±24,200mm -> Phủ bì 59,000mm KHỚP 100% KT-01!) ===
    cx, y0 = 43500.0, 35200.0
    b.add_text("MẶT ĐỨNG CHÍNH CỤM SÂN KHẤU - 02 BIỂU TƯỢNG KTX&ĐTĐH - 02 NHÀ WC (1:200)", (cx, 54500.0), height_paper_mm=2.2, layer="0_KHUNG")
    b.add_line((cx - 35000.0, y0), (cx + 35000.0, y0), layer="2_TUONG")

    # Sân khấu chính (23,500mm, sàn +1.650) + bậc thang giữa
    b.add_rect(cx - 11750.0, y0 + 250.0, 23500.0, 1400.0, layer="2_TUONG")
    for s in range(1, 8):
        b.add_line((cx - 4100.0, y0 + 250.0 + s * 175.0), (cx + 4100.0, y0 + 250.0 + s * 175.0), layer="3_THAY")
    # 02 Tháp giàn thép 1200×1200 + Loa treo Line-Array
    for sx in (-10600.0, 10600.0):
        b.add_rect(cx + sx - 600.0, y0 + 1650.0, 1200.0, 7500.0, layer="2_TUONG")
        for k in range(5):
            yy = y0 + 1650.0 + k * 1500.0
            b.add_line((cx + sx - 600.0, yy), (cx + sx + 600.0, yy + 1500.0), layer="3_THAY")
            b.add_line((cx + sx + 600.0, yy), (cx + sx - 600.0, yy + 1500.0), layer="3_THAY")
    for sx in (-9200.0, 9200.0):
        b.add_rect(cx + sx - 350.0, y0 + 5800.0, 700.0, 2300.0, layer="3_THAY")  # Loa line-array

    # Mái vòm giàn không gian cong parabol (cao giàn chuẩn H=1,200mm, đỉnh +12.850) + Kim thu sét ESE (+15.850)
    arch_top, arch_bot = [], []
    for i in range(25):
        x = -12200.0 + 24400.0 * (i / 24.0)
        z = 9150.0 + 3700.0 * math.cos((x / 12200.0) * (math.pi / 2))
        arch_top.append((cx + x, y0 + z))
        arch_bot.append((cx + x, y0 + z - 1200.0))
    b.add_closed_poly(arch_top + list(reversed(arch_bot)), layer="2_TUONG")
    for i in range(1, 24, 2):
        b.add_line(arch_bot[i], arch_top[i + 1], layer="3_THAY")
        b.add_line(arch_top[i], arch_bot[i + 1], layer="3_THAY")
    # Cột kim thu sét ESE (+15.850)
    b.add_line((cx, y0 + 12850.0), (cx, y0 + 15850.0), layer="1_TRUC", linetype="CONTINUOUS")
    b.add_circle((cx, y0 + 15850.0), 260.0, layer="1_TRUC")

    # Màn hình LED ĐHQG-HCM (15.4×6.4m) + Logo V-wave vector chuẩn + 04 cột thép đỡ LED
    b.add_rect(cx - 7700.0, y0 + 2350.0, 15400.0, 6400.0, layer="3_THAY")
    b.add_v_logo_vector(cx, y0 + 6350.0, 4800.0, 2900.0)
    b.add_text("ĐHQG-HCM", (cx, y0 + 3650.0), height_paper_mm=2.2, layer="0_KHUNG")
    for lx in (-6200.0, -2100.0, 2100.0, 6200.0):
        b.add_line((cx + lx, y0 + 1650.0), (cx + lx, y0 + 2350.0), layer="2_TUONG")

    # 02 Cụm biểu tượng KTX&ĐTĐH (±16,200mm — ĐỒNG BỘ 100% VỚI KT-05: bồn hoa +0.45, bảng +4.35, vòm +5.50!)
    for sgn in (-1, 1):
        mx = cx + sgn * 16200.0
        b.add_rect(mx - 3300.0, y0 + 250.0, 6600.0, 450.0, layer="2_TUONG")
        b.add_rect(mx - 2500.0, y0 + 700.0, 5000.0, 3900.0, layer="2_TUONG")
        b.add_arc((mx, y0 + 1650.0), 3850.0, 0.0, 180.0, layer="3_THAY")
        b.add_v_logo_vector(mx, y0 + 3150.0, 3200.0, 1800.0)
        b.add_text("KTX&ĐTĐH", (mx, y0 + 1550.0), height_paper_mm=1.45, color=1)

    # 02 Khối nhà WC (±24,200mm — ĐỒNG BỘ KT-01 & KT-04: rộng 10,600, sê-nô +4.600, có 2 cửa vào & lam gỗ!)
    for sgn in (-1, 1):
        wx = cx + sgn * 24200.0
        b.add_rect(wx - 5300.0, y0 + 250.0, 10600.0, 3950.0, layer="2_TUONG")
        b.add_rect(wx - 5800.0, y0 + 4200.0, 11600.0, 400.0, layer="2_TUONG")
        b.add_rect(wx - 2100.0, y0 + 1450.0, 4200.0, 2200.0, layer="3_THAY")
        b.add_text("WC", (wx, y0 + 2550.0), height_paper_mm=1.8, layer="0_KHUNG")
        # 02 cửa đi vào WC Nam & Nữ (rộng 1000 × cao 2200)
        b.add_rect(wx - 3400.0, y0 + 250.0, 1000.0, 2200.0, layer="3_THAY")
        b.add_rect(wx + 2400.0, y0 + 250.0, 1000.0, 2200.0, layer="3_THAY")
        for dx in (-4800, -4300, -3800, 3800, 4300, 4800):
            b.add_line((wx + dx, y0 + 250.0), (wx + dx, y0 + 4200.0), layer="3_THAY", color=30)
    # Cây xanh 2 bên mặt đứng
    b.add_tree_elev(cx - 32500.0, y0, 6600.0)
    b.add_tree_elev(cx + 32500.0, y0, 6600.0)

    b.add_dim_chain_h([cx - 29500.0, cx - 18900.0, cx - 11750.0, cx + 11750.0, cx + 18900.0, cx + 29500.0], y0, y0 - 2800.0)
    b.add_dim_h(cx - 29500.0, cx + 29500.0, y0, y0 - 5200.0)
    b.add_elevation_mark(cx - 31000.0, y0, "±0.000", direction="left")
    b.add_elevation_mark(cx - 31000.0, y0 + 4600.0, "+4.600", direction="left")
    b.add_elevation_mark(cx + 12800.0, y0 + 9150.0, "+9.150", direction="right")
    b.add_elevation_mark(cx + 12800.0, y0 + 12850.0, "+12.850", direction="right")
    b.add_elevation_mark(cx + 1500.0, y0 + 15850.0, "+15.850 (KIM ESE)", direction="right")

    # === 2. MẶT CẮT E-E (KHỚP 100% VẾT CẮT E-E TRÊN KT-01) — KHÁN ĐÀI ĐÚNG CHIỀU + 8 BẬC THANG + CỔ CỘT M-SK1 ===
    dx0, dy0 = 11500.0, 9200.0
    b.add_text("MẶT CẮT E-E - KHÁN ĐÀI 7 CẤP HƯỚNG SÂN KHẤU & MÁI VÒM (1:200)", (dx0 + 18500.0, 27200.0), height_paper_mm=2.1, layer="0_KHUNG")
    b.add_rect(dx0 - 2000.0, dy0 - 1800.0, 41000.0, 1800.0, layer="2_TUONG")
    b.add_hatch_rect(dx0 - 2000.0, dy0 - 1800.0, 41000.0, 1800.0, pattern="EARTH", scale=260.0)

    # Khán đài 7 cấp ĐÚNG CHIỀU (+1.850 cao ở sau dx0 -> dốc xuống +0.250 phía sân khấu dx0+12250!) + lan can H=1.1m
    kd_pts = [(dx0, dy0 + 250.0), (dx0, dy0 + 1850.0)]
    for t in range(7):
        x_l = dx0 + t * 1750.0
        z_t = dy0 + 1850.0 - t * 228.0
        kd_pts.append((x_l + 1750.0, z_t))
        if t < 6:
            kd_pts.append((x_l + 1750.0, z_t - 228.0))
    kd_pts.append((dx0 + 12250.0, dy0 + 250.0))
    b.add_closed_poly(kd_pts, layer="2_TUONG")
    b.add_hatch_poly(kd_pts, pattern="AR-CONC", scale=220.0)
    b.add_rect(dx0 - 80.0, dy0 + 1850.0, 80.0, 1100.0, layer="3_THAY")  # Lan can an toàn H=1,100mm

    # Sân đệm + 8 bậc lên sân khấu CHUẨN CÔNG THÁI HỌC (8 × 175×300mm = 1,400mm!)
    b.add_rect(dx0 + 12260.0, dy0, 7930.0, 250.0, layer="2_TUONG")
    st_pts = [(dx0 + 17790.0, dy0 + 250.0)]
    for s in range(8):
        sx = dx0 + 17790.0 + s * 300.0
        sh = dy0 + 250.0 + (s + 1) * 175.0
        st_pts.append((sx, sh))
        st_pts.append((sx + 300.0, sh))
    st_pts.append((dx0 + 20190.0, dy0 + 250.0))
    b.add_closed_poly(st_pts, layer="2_TUONG")

    # Sân khấu chính + Móng M-SK1 (-1.800) + Cổ cột 1500x1500 lên tận +1.650 + Giằng móng 300x600!
    b.add_rect(dx0 + 20200.0, dy0 + 250.0, 12500.0, 1400.0, layer="2_TUONG")
    b.add_rect(dx0 + 20450.0, dy0 - 1800.0, 2600.0, 500.0, layer="2_TUONG")   # Đế móng M-SK1 trái
    b.add_rect(dx0 + 21000.0, dy0 - 1295.0, 1500.0, 1540.0, layer="2_TUONG")  # Cổ cột BTCT 1500x1500
    b.add_rect(dx0 + 29750.0, dy0 - 1800.0, 2600.0, 500.0, layer="2_TUONG")   # Đế móng M-SK1 phải
    b.add_rect(dx0 + 30300.0, dy0 - 1295.0, 1500.0, 1540.0, layer="2_TUONG")
    b.add_rect(dx0 + 22510.0, dy0 - 1100.0, 7780.0, 600.0, layer="2_TUONG")   # Dầm giằng móng 300x600
    b.add_text("HỘP KỸ THUẬT ÂM THANH", (dx0 + 26450.0, dy0 + 920.0), height_paper_mm=1.35)

    # Tháp thép 1200 nối liền lên tận đáy giàn vòm +11.650 + Khung giàn vòm H=1,200mm + Khung thép đỡ LED H200x200x6!
    b.add_rect(dx0 + 21150.0, dy0 + 1650.0, 1200.0, 10000.0, layer="2_TUONG")
    b.add_rect(dx0 + 30450.0, dy0 + 1650.0, 1200.0, 10000.0, layer="2_TUONG")
    for k in range(5):
        yy_t = dy0 + 1650.0 + k * 2000.0
        b.add_line((dx0 + 21150.0, yy_t), (dx0 + 22350.0, yy_t + 2000.0), layer="3_THAY")
        b.add_line((dx0 + 30450.0, yy_t), (dx0 + 31650.0, yy_t + 2000.0), layer="3_THAY")
    b.add_rect(dx0 + 20200.0, dy0 + 11650.0, 12500.0, 1200.0, layer="2_TUONG")  # Dàn mái vòm H=1,200mm (đồng bộ KC-02!)
    for k in range(5):
        kx = dx0 + 20200.0 + k * 2500.0
        b.add_line((kx, dy0 + 11650.0), (kx + 2500.0, dy0 + 12850.0), layer="3_THAY")
        b.add_line((kx + 2500.0, dy0 + 11650.0), (kx, dy0 + 12850.0), layer="3_THAY")
    # Khung đỡ LED (H200x200x6 + giằng chéo sau lưng)
    b.add_rect(dx0 + 29200.0, dy0 + 2350.0, 500.0, 6400.0, layer="2_TUONG")
    b.add_line((dx0 + 29450.0, dy0 + 1650.0), (dx0 + 29450.0, dy0 + 2350.0), layer="2_TUONG")
    b.add_line((dx0 + 29700.0, dy0 + 8200.0), (dx0 + 30450.0, dy0 + 8200.0), layer="3_THAY")
    b.add_line((dx0 + 29700.0, dy0 + 5000.0), (dx0 + 30450.0, dy0 + 5000.0), layer="3_THAY")
    b.add_line((dx0 + 26450.0, dy0 + 12850.0), (dx0 + 26450.0, dy0 + 15850.0), layer="1_TRUC", linetype="CONTINUOUS")

    b.add_dim_chain_h([dx0, dx0 + 12250.0, dx0 + 20200.0, dx0 + 32700.0], dy0 - 1800.0, dy0 - 4000.0)
    b.add_dim_h(dx0, dx0 + 32700.0, dy0 - 1800.0, dy0 - 6200.0)
    b.add_dim_v(dy0, dy0 + 1650.0, dx0 + 32700.0, dx0 + 35600.0)
    b.add_dim_v(dy0 + 1650.0, dy0 + 11650.0, dx0 + 32700.0, dx0 + 35600.0)
    b.add_dim_v(dy0 + 11650.0, dy0 + 12850.0, dx0 + 32700.0, dx0 + 35600.0)
    b.add_dim_v(dy0, dy0 + 12850.0, dx0 + 32700.0, dx0 + 38200.0)

    b.add_leader((dx0 + 26450.0, dy0 + 12850.0), (dx0 + 27500.0, dy0 + 14800.0), (dx0 + 38000.0, dy0 + 14800.0),
                 "GIÀN VÒM Q345B H=1200 + BẠT PVDF + KIM ESE", text_height_paper=1.45)
    b.add_leader((dx0 + 5000.0, dy0 + 1200.0), (dx0 + 5000.0, dy0 + 5200.0), (dx0 + 16800.0, dy0 + 5200.0),
                 "KHÁN ĐÀI 7 CẤP DỐC VỀ SÂN KHẤU + LAN CAN H=1.1m", text_height_paper=1.45)

    out = OUT_DIR / "03_KT03_MatDung_MatCat_SanKhau.dxf"
    b.save(out)
    return out


def build_kt04() -> Path:
    """KT-04 (Rev 02): Shop Drawing WC chuẩn QCVN 10 (có cửa WC NKT + ram dốc 1:12 + cửa KHO MEP + bồn tiểu + khung cột dầm BTCT B20 + bồn nước 2000L & thông hơi)."""
    b = TCVNDrawingBuilder(
        scale=100,
        drawing_code="KT-04",
        drawing_title="SHOP DRAWING NHÀ VỆ SINH (WC)",
        project_name=PROJ,
        subtitle="MB, MĐ, MC 1-1 & 2-2 - KHUNG BTCT B20 & CHUẨN NKT",
    )
    b.add_tcvn_a3_frame()

    # === 1. MẶT BẰNG NHÀ WC (10,600 × 6,600 mm) ===
    ox, oy = 7800.0, 17800.0
    W, D = 10600.0, 6600.0
    t_ext, t_int = 200.0, 100.0
    b.add_text("MẶT BẰNG BỐ TRÍ NHÀ VỆ SINH WC (1:100)", (ox + W / 2, oy + D + 3500.0), height_paper_mm=2.1, layer="0_KHUNG")

    xs = [ox, ox + 4200.0, ox + 6400.0, ox + W]
    ys = [oy, oy + 3000.0, oy + D]
    for idx, xg in enumerate(xs, 1):
        b.add_line((xg, oy - 1600.0), (xg, oy + D + 1500.0), layer="1_TRUC", linetype="CENTER")
        b.add_grid_bubble((xg, oy + D + 2200.0), str(idx), radius_paper=2.8)
    for idx, yg in enumerate(ys):
        b.add_line((ox - 3000.0, yg), (ox + W + 1500.0, yg), layer="1_TRUC", linetype="CENTER")
        b.add_grid_bubble((ox - 3700.0, yg), chr(65 + idx), radius_paper=2.8)

    # 08 Cột BTCT B20 200×200 tại giao trục 1,2,3,4 × A,C (tô đặc đen)
    for cx_c in (ox, ox + 4100.0, ox + 6300.0, ox + W - 200.0):
        for cy_c in (oy, oy + D - 200.0):
            b.add_rect(cx_c, cy_c, 200.0, 200.0, layer="2_TUONG")
            b.add_hatch_rect(cx_c, cy_c, 200.0, 200.0, layer="2_TUONG", solid=True, color=7)

    # Tường gạch bao 200mm (chừa cửa đi WC Nam, cửa WC NKT 1000mm, cửa WC Nữ, cửa KHO MEP 900mm tường Bắc!)
    walls_ext = [
        (ox + 205.0, oy + D - t_ext, 3890.0, t_ext),        # Tường Bắc (trái)
        (ox + 4305.0, oy + D - t_ext, 550.0, t_ext),        # Tường Bắc (trái cửa Kho MEP)
        (ox + 5755.0, oy + D - t_ext, 540.0, t_ext),        # Tường Bắc (phải cửa Kho MEP)
        (ox + 6505.0, oy + D - t_ext, 3890.0, t_ext),       # Tường Bắc (phải)
        (ox, oy + 205.0, t_ext, D - 410.0),                 # Tường Tây (chống cháy EI150 hướng trạm sạc!)
        (ox + W - t_ext, oy + 205.0, t_ext, D - 410.0),     # Tường Đông
        (ox + 205.0, oy, 2000.0, t_ext),                    # Tường Nam (trái cửa WC Nam)
        (ox + 3205.0, oy, 890.0, t_ext),                    # Tường Nam (giữa WC Nam & NKT)
        (ox + 4305.0, oy, 495.0, t_ext),                    # Tường Nam (trái cửa WC NKT)
        (ox + 5805.0, oy, 490.0, t_ext),                    # Tường Nam (phải cửa WC NKT)
        (ox + 6505.0, oy, 890.0, t_ext),                    # Tường Nam (giữa NKT & WC Nữ)
        (ox + 8395.0, oy, 2000.0, t_ext),                   # Tường Nam (phải cửa WC Nữ)
    ]
    for wx, wy, ww, wh in walls_ext:
        b.add_rect(wx, wy, ww, wh, layer="2_TUONG")
        b.add_hatch_rect(wx, wy, ww, wh, pattern="ANSI31", scale=105.0)

    # Tường ngăn 100mm (không chịu lực mái!)
    for xw in (ox + 4150.0, ox + 6350.0):
        b.add_rect(xw, oy + 205.0, t_int, D - 410.0, layer="2_TUONG")
        b.add_hatch_rect(xw, oy + 205.0, t_int, D - 410.0, pattern="ANSI31", scale=95.0)
    b.add_rect(ox + 4255.0, oy + 3000.0, 2090.0, t_int, layer="2_TUONG")

    # Thiết bị WC chuẩn CAD: 3 buồng xí + cửa mở 700mm (Nam & Nữ), 3 bồn tiểu Nam, bàn lavabo + chậu oval
    for k in range(3):
        for bx_s in (ox + 250.0 + k * 1280.0, ox + 6500.0 + k * 1280.0):
            b.add_rect(bx_s, oy + 4600.0, 1220.0, 1780.0, layer="3_THAY")
            # Bồn cầu + két nước
            b.add_rect(bx_s + 360.0, oy + 6100.0, 500.0, 220.0, layer="3_THAY")
            b.add_circle((bx_s + 610.0, oy + 5820.0), 210.0, layer="3_THAY")
            # Cửa buồng xí 700mm
            b.add_arc((bx_s + 120.0, oy + 4600.0), 650.0, 0.0, 90.0, layer="3_THAY")
    # 03 Bồn tiểu nam treo tường dọc trục 2 (WC Nam)
    for u in range(3):
        uy = oy + 1450.0 + u * 880.0
        b.add_rect(ox + 3780.0, uy, 340.0, 420.0, layer="3_THAY")
        if u < 2:
            b.add_line((ox + 3600.0, uy + 650.0), (ox + 4120.0, uy + 650.0), layer="3_THAY")
    # Bàn lavabo + 3 chậu oval (Nam & Nữ)
    for lx_s in (ox + 260.0, ox + W - 820.0):
        b.add_rect(lx_s, oy + 1350.0, 560.0, 2700.0, layer="3_THAY")
        for s in range(3):
            b.add_circle((lx_s + 280.0, oy + 1800.0 + s * 900.0), 190.0, layer="3_THAY")

    # Thiết bị WC NKT chuẩn QCVN 10:2014/BXD (vòng quay xe lăn D=1500, bồn cầu + thanh vịn, lavabo, cửa mở ngoài 1000 + ram dốc 1:12!)
    b.add_circle((ox + 5300.0, oy + 1500.0), 750.0, layer="3_THAY", linetype="DASHED")  # Vòng quay xe lăn D=1,500
    b.add_rect(ox + 4400.0, oy + 2300.0, 480.0, 620.0, layer="3_THAY")  # Bồn cầu NKT
    b.add_rect(ox + 5750.0, oy + 2350.0, 520.0, 480.0, layer="3_THAY")  # Lavabo NKT
    # Cửa mở ra ngoài WC NKT (1000mm) + Ram dốc 1:12 (rộng 1200 × dài 1000)
    b.add_arc((ox + 4800.0, oy), 1000.0, 270.0, 360.0, layer="3_THAY")
    b.add_line((ox + 4800.0, oy), (ox + 4800.0, oy - 1000.0), layer="3_THAY")
    b.add_rect(ox + 4700.0, oy - 1050.0, 1200.0, 1000.0, layer="3_THAY", linetype="DASHED")
    # Cửa KHO MEP tường Bắc (900mm mở ra ngoài)
    b.add_arc((ox + 4855.0, oy + D), 900.0, 0.0, 90.0, layer="3_THAY")
    b.add_line((ox + 4855.0, oy + D), (ox + 4855.0, oy + D + 900.0), layer="3_THAY")
    # Cửa đi WC Nam & Nữ (1000mm)
    b.add_arc((ox + 2205.0, oy + 200.0), 1000.0, 0.0, 90.0, layer="3_THAY")
    b.add_arc((ox + 8395.0, oy + 200.0), 1000.0, 90.0, 180.0, layer="3_THAY")

    b.add_text("WC NAM", (ox + 2150.0, oy + 3200.0), height_paper_mm=1.7)
    b.add_text("WC NKT (D1500)", (ox + 5300.0, oy + 780.0), height_paper_mm=1.35)
    b.add_text("KHO MEP", (ox + 5300.0, oy + 4900.0), height_paper_mm=1.4)
    b.add_text("WC NỮ", (ox + 8500.0, oy + 3200.0), height_paper_mm=1.7)

    # Đường cắt 1-1 & 2-2 (đặt thoáng, không đè số dim hay chữ!)
    b.add_section_marker((ox - 800.0, oy + 3800.0), (ox + W + 800.0, oy + 3800.0), "1", arrow_dir="left")
    b.add_section_marker((ox + 5850.0, oy - 750.0), (ox + 5850.0, oy + D + 1100.0), "2", arrow_dir="right")

    b.add_dim_chain_h(xs, oy, oy - 1650.0)
    b.add_dim_h(ox, ox + W, oy, oy - 2750.0)
    b.add_dim_chain_v(ys, ox, ox - 1250.0)
    b.add_dim_v(oy, oy + D, ox, ox - 2350.0)

    # === 2. MẶT ĐỨNG CHÍNH NAM WC (CÓ ĐỦ 3 CỬA ĐI + RAM DỐC NKT + Ô LAM THÔNG GIÓ + BỒN NƯỚC MÁI 2000L!) ===
    ex, ey = 25000.0, 18200.0
    b.add_text("MẶT ĐỨNG CHÍNH NAM NHÀ WC (1:100)", (ex + W / 2, ey + 7000.0), height_paper_mm=2.0, layer="0_KHUNG")
    b.add_line((ex - 1400.0, ey), (ex + W + 1400.0, ey), layer="2_TUONG")
    b.add_rect(ex, ey + 250.0, W, 3950.0, layer="2_TUONG")
    b.add_rect(ex - 500.0, ey + 4200.0, W + 1000.0, 400.0, layer="2_TUONG")
    # 03 Cửa đi thực tế (WC Nam, WC NKT + Ram dốc, WC Nữ)
    b.add_rect(ex + 2200.0, ey + 250.0, 1000.0, 2200.0, layer="3_THAY")
    b.add_rect(ex + 4800.0, ey + 250.0, 1000.0, 2200.0, layer="3_THAY")
    b.add_rect(ex + 7400.0, ey + 250.0, 1000.0, 2200.0, layer="3_THAY")
    # Biển hiệu WC chiếu sáng trên cửa giữa + ô lam thông gió cao (+2.50..+3.10)
    b.add_rect(ex + 3400.0, ey + 2650.0, 3800.0, 1250.0, layer="3_THAY")
    b.add_text("WC NAM - NKT - NỮ", (ex + W / 2, ey + 3280.0), height_paper_mm=1.45)
    for lx in (ex + 350.0, ex + W - 1950.0):
        for k in range(5):
            b.add_line((lx + k * 360.0, ey + 250.0), (lx + k * 360.0, ey + 4200.0), layer="3_THAY", color=30)
    # Bồn nước Inox 2000L trên sàn mái + ống thông hơi D60 vươn cao +0.7m
    b.add_rect(ex + 4300.0, ey + 4605.0, 2000.0, 1200.0, layer="3_THAY")
    b.add_text("BỒN INOX 2000L", (ex + 5300.0, ey + 5200.0), height_paper_mm=1.2)
    b.add_line((ex + 6600.0, ey + 4600.0), (ex + 6600.0, ey + 5300.0), layer="3_THAY")
    b.add_elevation_mark(ex - 800.0, ey, "±0.000", direction="left")
    b.add_elevation_mark(ex + W + 800.0, ey + 4200.0, "+4.200", direction="right")
    b.add_elevation_mark(ex + W + 800.0, ey + 4600.0, "+4.600", direction="right")
    b.add_dim_h(ex - 500.0, ex + W + 500.0, ey + 4600.0, ey + 6200.0)

    # === 3. MẶT CẮT 1-1 (KHUNG CỘT DẦM BTCT B20 + ĐÀ KIỀNG + SÀN MÁI 120mm + SÊ-NÔ +4.600) ===
    s1x, s1y = 6800.0, 6200.0
    b.add_text("MẶT CẮT 1-1 - KHUNG BTCT B20 (1:100)", (s1x + W / 2, s1y + 6200.0), height_paper_mm=2.0, layer="0_KHUNG")
    b.add_line((s1x - 1300.0, s1y), (s1x + W + 1300.0, s1y), layer="2_TUONG")
    # Móng băng BTCT B20 + BT lót B7.5 (100mm) + Cột 200x200 + Tường ngăn 100 chỉ xây trên đà kiềng!
    for fx in (s1x, s1x + 4100.0, s1x + 6300.0, s1x + W - 200.0):
        b.add_rect(fx - 400.0, s1y - 1305.0, 1000.0, 100.0, layer="2_TUONG")   # BT lót B7.5
        b.add_rect(fx - 350.0, s1y - 1200.0, 900.0, 400.0, layer="2_TUONG")    # Móng BTCT B20
        b.add_hatch_rect(fx - 350.0, s1y - 1200.0, 900.0, 400.0, pattern="AR-CONC", scale=85.0)
        b.add_rect(fx, s1y - 795.0, 200.0, 4990.0, layer="2_TUONG")            # Cột BTCT 200x200
    # Đà kiềng 200x350 + Nền sàn +0.250
    for ax, aw in ((s1x + 205.0, 3890.0), (s1x + 4305.0, 1990.0), (s1x + 6505.0, 3890.0)):
        b.add_rect(ax, s1y - 100.0, aw, 350.0, layer="2_TUONG")
    # Dầm mái 200x400 + Sàn mái BTCT 120mm liền sê-nô +4.600
    roof_u = [
        (s1x - 500.0, s1y + 4200.0), (s1x + W + 500.0, s1y + 4200.0),
        (s1x + W + 500.0, s1y + 4600.0), (s1x + W + 300.0, s1y + 4600.0),
        (s1x + W + 300.0, s1y + 4320.0), (s1x - 300.0, s1y + 4320.0),
        (s1x - 300.0, s1y + 4600.0), (s1x - 500.0, s1y + 4600.0),
    ]
    b.add_closed_poly(roof_u, layer="2_TUONG")
    b.add_hatch_poly(roof_u, pattern="AR-CONC", scale=85.0)
    b.add_line((s1x + 205.0, s1y + 3800.0), (s1x + W - 205.0, s1y + 3800.0), layer="3_THAY")  # Đáy dầm mái 200x400
    b.add_line((s1x + 205.0, s1y + 3000.0), (s1x + W - 205.0, s1y + 3000.0), layer="3_THAY", linetype="DASHED")
    b.add_dim_v(s1y - 1200.0, s1y, s1x, s1x - 1450.0)
    b.add_dim_v(s1y, s1y + 3000.0, s1x, s1x - 1450.0)
    b.add_dim_v(s1y + 3000.0, s1y + 4600.0, s1x, s1x - 1450.0)
    b.add_dim_chain_h([s1x, s1x + 4200.0, s1x + 6400.0, s1x + W], s1y - 1305.0, s1y - 2500.0)

    # === 4. MẶT CẮT 2-2 (CẮT NGANG 6.6m — CÓ ĐỦ SÊ-NÔ +4.600, TƯỜNG NGĂN GIỮA, MÁI DỐC 2%, Ô THÔNG GIÓ & ỐNG THÔNG HƠI) ===
    s2x, s2y = 20000.0, 6200.0
    b.add_text("MẶT CẮT 2-2 (1:100)", (s2x + D / 2, s2y + 6200.0), height_paper_mm=2.0, layer="0_KHUNG")
    b.add_line((s2x - 1100.0, s2y), (s2x + D + 1100.0, s2y), layer="2_TUONG")
    for fx in (s2x, s2x + D - 200.0):
        b.add_rect(fx - 400.0, s2y - 1305.0, 1000.0, 100.0, layer="2_TUONG")
        b.add_rect(fx - 350.0, s2y - 1200.0, 900.0, 400.0, layer="2_TUONG")
        b.add_rect(fx, s2y - 795.0, 200.0, 4990.0, layer="2_TUONG")
    b.add_rect(s2x + 3000.0, s2y + 255.0, 100.0, 2740.0, layer="2_TUONG")  # Tường ngăn WC NKT / Kho MEP
    b.add_rect(s2x + 205.0, s2y - 100.0, D - 410.0, 350.0, layer="2_TUONG")
    # Sàn mái + sê-nô +4.600 đồng bộ MC 1-1 + lớp tạo dốc 2% + ống thông hơi D60!
    roof2 = [
        (s2x - 500.0, s2y + 4200.0), (s2x + D + 500.0, s2y + 4200.0),
        (s2x + D + 500.0, s2y + 4600.0), (s2x + D + 300.0, s2y + 4600.0),
        (s2x + D + 300.0, s2y + 4320.0), (s2x - 300.0, s2y + 4320.0),
        (s2x - 300.0, s2y + 4600.0), (s2x - 500.0, s2y + 4600.0),
    ]
    b.add_closed_poly(roof2, layer="2_TUONG")
    b.add_hatch_poly(roof2, pattern="AR-CONC", scale=85.0)
    b.add_line((s2x - 280.0, s2y + 4460.0), (s2x + D + 280.0, s2y + 4330.0), layer="3_THAY")  # Lớp tạo dốc mái 2%
    b.add_line((s2x + 4200.0, s2y + 250.0), (s2x + 4200.0, s2y + 5300.0), layer="3_THAY")     # Ống thông hơi uPVC D60 (+0.7m trên mái)
    b.add_line((s2x + 205.0, s2y + 3000.0), (s2x + D - 205.0, s2y + 3000.0), layer="3_THAY", linetype="DASHED")
    b.add_text("DỐC MÁI 2% | THÔNG HƠI D60", (s2x + D / 2, s2y + 5550.0), height_paper_mm=1.35)
    b.add_text("TRẦN CHỐNG ẨM +3.000", (s2x + D / 2, s2y + 2500.0), height_paper_mm=1.35)
    b.add_dim_h(s2x, s2x + D, s2y - 1305.0, s2y - 2500.0)

    out = OUT_DIR / "04_KT04_Shop_NhaVeSinh_WC.dxf"
    b.save(out)
    return out


def build_kt05() -> Path:
    """KT-05 (Rev 02): Shop Trạm sạc EV (Khung công-xôn 1 hàng cột sau tránh đâm ô xe & mương cáp, có EPO & PCCC Lithium, MC ngang E1-E1, Biển LED cao 2.2m + móng chống lật) & Biểu tượng M2 chống lật."""
    b = TCVNDrawingBuilder(
        scale=100,
        drawing_code="KT-05",
        drawing_title="SHOP TRẠM SẠC EV & BIỂU TƯỢNG KTX",
        project_name=PROJ,
        subtitle="MÁI CÔNG-XÔN KHÔNG CỘT CHẮN, PCCC LITHIUM, EPO & MÓNG CHỐNG LẬT",
    )
    b.add_tcvn_a3_frame()

    # === 1. MẶT BẰNG TRẠM SẠC EV (11,400 × 4,400 mm — CỘT CÔNG-XÔN SAU Y=4,150 KHÔNG ĐÂM Ô XE & MƯƠNG CÁP!) ===
    ox, oy = 5200.0, 20000.0
    W, D = 11400.0, 4400.0
    b.add_text("MẶT BẰNG TRẠM SẠC EV (8 Ô XE - MÁI CÔNG-XÔN CHỐNG CHÁY A1)", (ox + W / 2, oy + D + 2700.0), height_paper_mm=1.85, layer="0_KHUNG")
    b.add_rect(ox, oy, W, D, layer="2_TUONG")
    # Đường mái đua 300mm 2 đầu (tổng mái 12,000mm đồng bộ mặt đứng!)
    b.add_rect(ox - 300.0, oy - 200.0, W + 600.0, D + 400.0, layer="3_THAY", linetype="DASHED")
    # 04 Cột thép công-xôn H200x100 đặt ở mép sau Y=4,150 (sạch phía sau mương cáp Y=3,400..3,750!)
    for cx_c in (ox + 650.0, ox + 4050.0, ox + 7350.0, ox + W - 650.0):
        b.add_rect(cx_c - 100.0, oy + 4050.0, 200.0, 200.0, layer="2_TUONG")
        b.add_hatch_rect(cx_c - 100.0, oy + 4050.0, 200.0, 200.0, layer="2_TUONG", solid=True, color=7)
    # Mương cáp điện Y=3,400..3,750 + Gờ chặn bánh xe H=150 (Y=3,050) + Vách ngăn cháy giữa chia 2 cụm x 4 xe!
    b.add_rect(ox + 600.0, oy + 3400.0, W - 1200.0, 350.0, layer="3_THAY")
    b.add_line((ox + 700.0, oy + 3050.0), (ox + W - 700.0, oy + 3050.0), layer="2_TUONG")  # Gờ chặn bánh xe
    b.add_rect(ox + W / 2 - 50.0, oy + 400.0, 100.0, 3200.0, layer="2_TUONG", color=1)      # Vách ngăn cháy chia 2 cụm 4 xe
    # 08 Ô xe + Hình chiếu xe máy điện + 08 trụ sạc
    for m in range(8):
        mx = ox + 700.0 + m * 1250.0
        b.add_rect(mx, oy + 400.0, 1150.0, 2550.0, layer="3_THAY", linetype="DASHED")
        b.add_rect(mx + 440.0, oy + 3120.0, 260.0, 240.0, layer="2_TUONG")  # Trụ sạc RCBO Type A
        # Hình chiếu xe máy điện đơn giản trong ô
        b.add_rect(mx + 390.0, oy + 850.0, 360.0, 1650.0, layer="3_THAY")
    # Tủ DB-EV (IP65) + Tủ PCCC Pin Lithium + Nút EPO (cách trạm 3.2m!)
    b.add_rect(ox + W + 450.0, oy + 3200.0, 500.0, 750.0, layer="2_TUONG", color=1)
    b.add_text("DB-EV + PCCC", (ox + W + 1900.0, oy + 3550.0), height_paper_mm=1.3, color=1)
    b.add_circle((ox + W + 2600.0, oy + 1200.0), 320.0, layer="2_TUONG", color=1)
    b.add_text("NÚT EPO", (ox + W + 2600.0, oy + 550.0), height_paper_mm=1.3, color=1)
    b.add_section_marker((ox + 2600.0, oy - 700.0), (ox + 2600.0, oy + D + 800.0), "E1", arrow_dir="right")
    b.add_dim_chain_h([ox, ox + 650.0, ox + 4050.0, ox + 7350.0, ox + W - 650.0, ox + W], oy, oy - 1250.0)
    b.add_dim_h(ox, ox + W, oy, oy - 2350.0)
    b.add_dim_v(oy, oy + D, ox, ox - 1400.0)

    # === 2. MẶT CẮT NGANG E1-E1 TRẠM SẠC (4,400mm — MÁI CÔNG-XÔN CONG TÔN ROCKWOOL A1 + MÓNG M1 1200x1200) ===
    c1x, c1y = 5200.0, 7800.0
    b.add_text("MẶT CẮT NGANG E1-E1 (1:100)", (c1x + 2200.0, c1y + 5200.0), height_paper_mm=1.8, layer="0_KHUNG")
    b.add_line((c1x - 1000.0, c1y), (c1x + 5600.0, c1y), layer="2_TUONG")
    # Móng M1 chống lật công-xôn (1,400×1,400×400 + cổ cột 400×400, sâu -1.200 + BT lót)
    b.add_rect(c1x + 3400.0, c1y - 1305.0, 1600.0, 100.0, layer="2_TUONG")
    b.add_rect(c1x + 3500.0, c1y - 1200.0, 1400.0, 400.0, layer="2_TUONG")
    b.add_hatch_rect(c1x + 3500.0, c1y - 1200.0, 1400.0, 400.0, pattern="AR-CONC", scale=90.0)
    b.add_rect(c1x + 4000.0, c1y - 795.0, 400.0, 795.0, layer="2_TUONG")
    # Cột thép sau H200x100 + Kèo cong công-xôn vươn 4,600mm (dốc thoát nước về sau)
    b.add_rect(c1x + 4100.0, c1y, 200.0, 3150.0, layer="2_TUONG")
    k_pts = [(c1x - 200.0, c1y + 3450.0), (c1x + 4600.0, c1y + 3100.0), (c1x + 4600.0, c1y + 3280.0), (c1x - 200.0, c1y + 3650.0)]
    b.add_closed_poly(k_pts, layer="2_TUONG")
    b.add_line((c1x + 2400.0, c1y + 3280.0), (c1x + 4100.0, c1y + 2400.0), layer="2_TUONG")  # Thanh chống chéo công-xôn
    # Trụ sạc + Gờ chặn bánh xe + Mương cáp
    b.add_rect(c1x + 3120.0, c1y, 240.0, 1150.0, layer="3_THAY")
    b.add_rect(c1x + 2920.0, c1y, 150.0, 150.0, layer="2_TUONG")
    b.add_rect(c1x + 3450.0, c1y - 400.0, 350.0, 400.0, layer="3_THAY")
    b.add_dim_h(c1x, c1x + 4400.0, c1y - 1305.0, c1y - 2500.0)
    b.add_dim_v(c1y, c1y + 3650.0, c1x - 200.0, c1x - 1350.0)
    b.add_elevation_mark(c1x + 4800.0, c1y + 3650.0, "+3.830", direction="right")

    # === 3. BIỂN HIỆU LED TRẠM SẠC (THÔNG THỦY >= 2,200mm + MÓNG BĂNG CHỐNG LẬT 1400×4200×350, -1.200!) ===
    bx, by = 14800.0, 7800.0
    b.add_text("BIỂN HIỆU LED & MÓNG CHỐNG LẬT (1:100)", (bx + 2700.0, by + 5600.0), height_paper_mm=1.8, layer="0_KHUNG")
    b.add_line((bx - 600.0, by), (bx + 6000.0, by), layer="2_TUONG")
    b.add_rect(bx + 500.0, by - 1305.0, 4400.0, 100.0, layer="2_TUONG")  # BT lót B7.5
    b.add_rect(bx + 600.0, by - 1200.0, 4200.0, 350.0, layer="2_TUONG")  # Móng băng chống lật 1400×4200
    b.add_hatch_rect(bx + 600.0, by - 1200.0, 4200.0, 350.0, pattern="AR-CONC", scale=90.0)
    b.add_rect(bx + 900.0, by - 845.0, 350.0, 845.0, layer="2_TUONG")
    b.add_rect(bx + 4150.0, by - 845.0, 350.0, 845.0, layer="2_TUONG")
    b.add_rect(bx + 990.0, by, 170.0, 2200.0, layer="2_TUONG")  # Cột D168x5 thông thủy 2,200mm!
    b.add_rect(bx + 4240.0, by, 170.0, 2200.0, layer="2_TUONG")
    b.add_rect(bx, by + 2200.0, 5400.0, 2600.0, layer="2_TUONG")
    b.add_text("TRẠM SẠC XE MÁY ĐIỆN", (bx + 2700.0, by + 3500.0), height_paper_mm=1.55)
    b.add_dim_h(bx, bx + 5400.0, by - 1305.0, by - 2500.0)
    b.add_dim_v(by, by + 2200.0, bx + 5400.0, bx + 6500.0)
    b.add_dim_v(by + 2200.0, by + 4800.0, bx + 5400.0, bx + 6500.0)

    # === 4. MẶT ĐỨNG & MẶT CẮT F-F CỤM BIỂU TƯỢNG KTX&ĐTĐH (ĐỒNG BỘ KT-03, KHÔNG HỞ 200mm, MÓNG M2 2400×3600 CHỐNG LẬT!) ===
    mx, my = 26200.0, 18000.0
    b.add_text("MẶT ĐỨNG & MC F-F BIỂU TƯỢNG KTX&ĐTĐH (MÓNG M2 CHỐNG LẬT)", (mx + 5600.0, my + 7800.0), height_paper_mm=1.75, layer="0_KHUNG")
    b.add_line((mx - 800.0, my), (mx + 12800.0, my), layer="2_TUONG")
    mcx = mx + 3300.0
    b.add_rect(mcx - 3300.0, my, 6600.0, 450.0, layer="2_TUONG")         # Bồn hoa tròn D=6.6m
    b.add_rect(mcx - 2500.0, my + 455.0, 5000.0, 3900.0, layer="2_TUONG")  # Đặt trực tiếp lên bệ (hết hở!)
    b.add_arc((mcx, my + 1400.0), 3850.0, 0.0, 180.0, layer="3_THAY")
    b.add_arc((mcx, my + 1400.0), 3450.0, 0.0, 180.0, layer="3_THAY")
    b.add_v_logo_vector(mcx, my + 2900.0, 3200.0, 1850.0)
    b.add_text("KTX&ĐTĐH", (mcx, my + 1350.0), height_paper_mm=1.6, color=1)
    # Móng chống lật M2 (3,600×2,400×450, sâu -1.400 + BT lót + 2 cổ cột 400x400)
    b.add_rect(mcx - 1900.0, my - 1505.0, 3800.0, 100.0, layer="2_TUONG")
    b.add_rect(mcx - 1800.0, my - 1400.0, 3600.0, 450.0, layer="2_TUONG")
    b.add_hatch_rect(mcx - 1800.0, my - 1400.0, 3600.0, 450.0, pattern="AR-CONC", scale=95.0)
    b.add_rect(mcx - 1300.0, my - 945.0, 400.0, 945.0, layer="2_TUONG")
    b.add_rect(mcx + 900.0, my - 945.0, 400.0, 945.0, layer="2_TUONG")
    b.add_dim_h(mcx - 3300.0, mcx + 3300.0, my - 1505.0, my - 2800.0)
    # Mặt cắt F-F (cạnh chống lật B = 2,400mm vuông góc mặt bảng!)
    scx = mx + 10200.0
    b.add_rect(scx - 1300.0, my - 1505.0, 2600.0, 100.0, layer="2_TUONG")
    b.add_rect(scx - 1200.0, my - 1400.0, 2400.0, 450.0, layer="2_TUONG")
    b.add_hatch_rect(scx - 1200.0, my - 1400.0, 2400.0, 450.0, pattern="AR-CONC", scale=95.0)
    b.add_rect(scx - 250.0, my - 945.0, 500.0, 5300.0, layer="2_TUONG")
    b.add_dim_h(scx - 1200.0, scx + 1200.0, my - 1505.0, my - 2800.0)
    b.add_dim_v(my - 1400.0, my + 4355.0, scx + 1200.0, scx + 2150.0)
    b.add_text("MC F-F (M2: 2.4x3.6m)", (scx, my - 3900.0), height_paper_mm=1.4)

    out = OUT_DIR / "05_KT05_Shop_TramSacEV_BieuTuong.dxf"
    b.save(out)
    return out


def build_kc01() -> Path:
    """KC-01 (Rev 02): 04 Mặt cắt cấu tạo thi công 1:20 chuẩn TCVN — Sửa sạch chiều dày thực, khe co giãn 4x4m, Prime/Tack Coat CSS-1/CRS-1, bọc vải địa rãnh D90, khung thép L50 mương B300."""
    b = TCVNDrawingBuilder(
        scale=20,
        drawing_code="KC-01",
        drawing_title="CHI TIẾT CẤU TẠO NỀN SÂN & MƯƠNG",
        project_name=PROJ,
        subtitle="04 MẶT CẮT CẤU TẠO THI CÔNG 1:20 - ĐẠT TCVN 8859, 8819 & 7957",
    )
    b.add_tcvn_a3_frame()

    def draw_detail_stack(x0, y_top, w, layers_spec, title, right_x_end):
        """Chỉ Dim các lớp dày >= 30mm (lớp mỏng biểu trưng bằng nét biên -> tuyệt đối không chồng chữ Dim và đúng tổng dày thực!)."""
        b.add_text(title, (x0 + w / 2 + 800.0, y_top + 380.0), height_paper_mm=1.9, layer="0_KHUNG")
        tot_h = sum(t for t, _, _, _, _ in layers_spec)
        b.add_rect(x0, y_top - tot_h, w, tot_h, layer="2_TUONG")
        y_cur = y_top
        ys_dim = [y_top]
        label_y_top = y_top + 110.0
        label_step = 200.0
        for idx, (thick, pat, psc, desc, dim_it) in enumerate(layers_spec):
            y_bot = y_cur - thick
            if idx < len(layers_spec) - 1 and thick > 0.1:
                b.add_line((x0, y_bot), (x0 + w, y_bot), layer="2_TUONG")
            if thick >= 10.0 and pat:
                b.add_hatch_rect(x0, y_bot, w, thick, pattern=pat, scale=psc)
            if dim_it and thick >= 30.0:
                ys_dim.append(y_bot)
            ymid = (y_cur + y_bot) / 2.0
            ylbl = label_y_top - idx * label_step
            b.add_leader((x0 + w - 70.0, ymid), (x0 + w + 210.0, ylbl), (right_x_end, ylbl), desc, text_height_paper=1.45)
            y_cur = y_bot
        if ys_dim[-1] != y_cur:
            ys_dim.append(y_cur)
        b.add_dim_chain_v(list(reversed(ys_dim)), x0, x0 - 230.0)
        b.add_dim_v(y_cur, y_top, x0, x0 - 460.0)
        return y_cur

    # 1. MC-C1: Nền Sân Bóng Đá Cỏ Nhân Tạo (Tổng dày thực = 50 + 30 + 150 + 300 = 530mm + rãnh 300x300 bọc vải địa ART12!)
    y_bot1 = draw_detail_stack(
        1150.0, 5050.0, 1100.0,
        [
            (50.0, "NET", 14.0, "1. Cỏ nhân tạo 50mm + Cát 22kg/m² & EPDM 7kg/m²", True),
            (30.0, "DOTS", 16.0, "2. Đá mi bụi tạo phẳng dày 30mm lu lèn chặt", True),
            (150.0, "ANSI31", 22.0, "3. Cấp phối đá dăm loại 1 (0x4) dày 150mm K>=98", True),
            (0.0, None, 1.0, "4. Vải địa kỹ thuật ART12 ngăn bùn đất nền", False),
            (300.0, "EARTH", 36.0, "5. Đất nền đầm chặt K>=95 dày 300mm (dốc 0.5%)", True),
        ],
        "MC-C1: CẤU TẠO NỀN SÂN BÓNG ĐÁ CỎ NHÂN TẠO (1:20)",
        4300.0,
    )
    # Rãnh xương cá 300×300 bọc kín 4 mặt vải địa ART12 + đá 1x2 + ống HDPE D90
    b.add_rect(1550.0, y_bot1 + 10.0, 300.0, 290.0, layer="3_THAY")
    b.add_rect(1565.0, y_bot1 + 25.0, 270.0, 260.0, layer="1_TRUC", linetype="DASHED")  # Vải địa ART12 bọc 4 mặt!
    b.add_circle((1700.0, y_bot1 + 125.0), 45.0, layer="2_TUONG")
    b.add_text("Rãnh đá 1x2 300x300 bọc ART12 + HDPE D90 (a=6-8m)", (1680.0, y_bot1 - 190.0), height_paper_mm=1.30)

    # 2. MC-C2: Nền Sân Đa Năng Acrylic (120mm B20 + 150mm CPĐD + 300mm K95 = 570mm thực + Khe co giãn cắt 5x40 mặt trên!)
    y_bot2 = draw_detail_stack(
        4950.0, 5050.0, 1100.0,
        [
            (0.0, None, 1.0, "1. Sơn Acrylic 6 lớp (2-3mm) + Khe cắt 5x40 (4x4m) Sikaflex", False),
            (120.0, "AR-CONC", 18.0, "2. Bê tông B20 (M250) dày 120mm + lưới Φ8a200 (CB240-T)", True),
            (0.0, None, 1.0, "3. Màng nilon PE 0.2mm chống mất nước xi măng", False),
            (150.0, "ANSI31", 22.0, "4. Cấp phối đá dăm 0x4 dày 150mm K>=98 + Vải ART12", True),
            (300.0, "EARTH", 36.0, "5. Đất nền đầm chặt K>=95 dày 300mm (dốc 0.5%)", True),
        ],
        "MC-C2: CẤU TẠO NỀN SÂN ĐA NĂNG ACRYLIC (1:20)",
        8120.0,
    )
    # Vẽ rõ khe co ngót cắt mặt trên bản BT 120mm (rộng 10mm biểu trưng x sâu 40mm) + các chấm thép Φ8a200!
    b.add_rect(5490.0, 5050.0 - 40.0, 20.0, 40.0, layer="2_TUONG", color=1)
    for rx in range(5050, 6000, 180):
        b.add_rebar_dot(rx, 5050.0 - 60.0, 9.0)

    # 3. MC-C3: Đường Chạy Tartan 4 Làn (13mm + 40mm + 50mm + 150mm + 260mm = 513mm thực) + Bó vỉa 150x260 đặt bên TRÁI có BT lót & bệ tựa!
    draw_detail_stack(
        1300.0, 2550.0, 1050.0,
        [
            (13.0, "NET", 10.0, "1. Mặt chạy Tartan/EPDM đỏ 13mm (3+10mm) + PU Primer", False),
            (40.0, "DOTS", 16.0, "2. BTN mịn C12.5 dày 40mm + Dính bám CRS-1 (0.4kg/m²)", True),
            (50.0, "ANSI31", 18.0, "3. BTN thô C19 dày 50mm + Thấm bám CSS-1 (1.1kg/m²)", True),
            (150.0, "AR-CONC", 22.0, "4. Cấp phối đá dăm loại 1 (0x4) dày 150mm K>=98", True),
            (260.0, "EARTH", 36.0, "5. Đất nền đầm chặt K>=95 + Bó vỉa 150x260 tựa BT B15", True),
        ],
        "MC-C3: ĐƯỜNG CHẠY TARTAN ĐỎ 4 LÀN & BÓ VỈA (1:20)",
        4380.0,
    )
    # Bó vỉa 150x260 bên TRÁI (tách hẳn khỏi các đường leader bên phải!) + BT lót 100mm + bệ tựa lưng
    b.add_rect(1125.0, 2290.0, 150.0, 260.0, layer="2_TUONG")
    b.add_hatch_rect(1125.0, 2290.0, 150.0, 260.0, pattern="AR-CONC", scale=15.0)
    b.add_rect(1000.0, 2185.0, 285.0, 100.0, layer="2_TUONG")  # BT lót B7.5

    # 4. MC-C4: Mương B300 (khung thép góc L50x50x5 + vữa dốc 20mm + thép Φ10a150 + BT lót 740mm) & Vỉa hè Terrazzo (có nền cát/K95)
    mx, my = 4950.0, 2450.0
    b.add_text("MC-C4: MƯƠNG B300 (L50x50x5) & VỈA HÈ TERRAZZO (1:20)", (mx + 1450.0, my + 440.0), height_paper_mm=1.85, layer="0_KHUNG")
    u_trench = [
        (mx, my), (mx + 120.0, my), (mx + 120.0, my - 450.0), (mx + 420.0, my - 450.0),
        (mx + 420.0, my), (mx + 540.0, my), (mx + 540.0, my - 570.0), (mx, my - 570.0),
    ]
    b.add_closed_poly(u_trench, layer="2_TUONG")
    b.add_hatch_poly(u_trench, pattern="AR-CONC", scale=16.0)
    # Khung thép góc L50x50x5 + Song chắn rác gang cầu B125/C250 + vữa láng đáy 20mm + thép thành Φ10a150
    b.add_rect(mx + 125.0, my - 40.0, 290.0, 40.0, layer="3_THAY")
    b.add_line((mx + 60.0, my - 40.0), (mx + 60.0, my - 510.0), layer="2_TUONG", color=1)
    b.add_line((mx + 480.0, my - 40.0), (mx + 480.0, my - 510.0), layer="2_TUONG", color=1)
    b.add_line((mx + 60.0, my - 510.0), (mx + 480.0, my - 510.0), layer="2_TUONG", color=1)
    b.add_line((mx + 125.0, my - 430.0), (mx + 415.0, my - 430.0), layer="3_THAY")  # Vữa láng đáy dốc 0.5%
    b.add_rect(mx - 100.0, my - 675.0, 740.0, 100.0, layer="2_TUONG")  # BT lót rộng 740mm (dư 100mm/bên)

    # Vỉa hè Terrazzo (30 + 25 + 100 + đệm cát 100 + nền K95 200 = 455mm — không còn treo lơ lửng!)
    b.add_rect(mx + 560.0, my - 455.0, 680.0, 455.0, layer="2_TUONG")
    for yy_l in (my - 30.0, my - 55.0, my - 155.0, my - 255.0):
        b.add_line((mx + 560.0, yy_l), (mx + 1240.0, yy_l), layer="2_TUONG")
    b.add_hatch_rect(mx + 560.0, my - 155.0, 680.0, 100.0, pattern="AR-CONC", scale=18.0)
    b.add_hatch_rect(mx + 560.0, my - 255.0, 680.0, 100.0, pattern="DOTS", scale=18.0)
    b.add_hatch_rect(mx + 560.0, my - 455.0, 680.0, 200.0, pattern="EARTH", scale=34.0)

    b.add_dim_chain_h([mx, mx + 120.0, mx + 420.0, mx + 540.0], my - 675.0, my - 920.0)
    b.add_dim_v(my - 570.0, my, mx, mx - 240.0)
    b.add_leader((mx + 270.0, my - 20.0), (mx + 1380.0, my + 120.0), (8120.0, my + 120.0),
                 "1. Song chắn rác gang cầu B125/C250 + khung L50x50x5", text_height_paper=1.45)
    b.add_leader((mx + 900.0, my - 15.0), (mx + 1380.0, my - 90.0), (8120.0, my - 90.0),
                 "2. Gạch Terrazzo 400x400x30 + Vữa XM M75 (25mm)", text_height_paper=1.45)
    b.add_leader((mx + 900.0, my - 105.0), (mx + 1380.0, my - 300.0), (8120.0, my - 300.0),
                 "3. BT lót B12.5 (100) + Đệm cát (100) + Đất nền K95", text_height_paper=1.45)
    b.add_leader((mx + 480.0, my - 360.0), (mx + 1380.0, my - 510.0), (8120.0, my - 510.0),
                 "4. Mương BTCT B20 (Φ10a150) + Vữa dốc 0.5% + BT lót B7.5", text_height_paper=1.45)

    out = OUT_DIR / "06_KC01_ChiTiet_CauTao_NenSan_Muong.dxf"
    b.save(out)
    return out


def build_kc02() -> Path:
    """KC-02 (Rev 02): Shop Kết cấu 1:25 chuẩn TCVN 5574:2018 & 5575:2012 — Sửa toàn bộ góp ý KS2 & KS4 (M-SK1 2 lớp thép chống nhổ + cổ 1500 + Mặt bằng móng, Giàn vòm H=1200 Q345B, Khán đài bẻ thép góc lõm, M-CD1 900x900x1400 + cọc tiếp địa chôn sâu -700mm)."""
    b = TCVNDrawingBuilder(
        scale=25,
        drawing_code="KC-02",
        drawing_title="KẾT CẤU MÓNG SÂN KHẤU, VÒM & KHÁN ĐÀI",
        project_name=PROJ,
        subtitle="B20/B25, CB300-V, Q345B - MÓNG M-SK1 CHỐNG NHỔ & M-CD1",
    )
    b.add_tcvn_a3_frame()

    # === 1. TOP-LEFT: MÓNG TRỤ THÁP SÂN KHẤU M-SK1 (2,600×2,600×500, SÂU -1.800, CỔ 1500×1500, 2 LỚP THÉP CHỐNG NHỔ + MẶT BẰNG MÓNG!) ===
    mx, my = 1250.0, 4550.0
    b.add_text("MÓNG SÂN KHẤU M-SK1 (BT B25, CHỐNG NHỔ) - MC & MB (1:25)", (mx + 2200.0, my + 2300.0), height_paper_mm=1.85, layer="0_KHUNG")
    b.add_rect(mx - 100.0, my - 105.0, 2800.0, 100.0, layer="2_TUONG")  # BT lót B7.5
    b.add_rect(mx, my, 2600.0, 500.0, layer="2_TUONG")                  # Đế móng 2600x500
    b.add_hatch_rect(mx, my, 2600.0, 500.0, pattern="AR-CONC", scale=24.0)
    b.add_rect(mx + 550.0, my + 505.0, 1500.0, 1295.0, layer="2_TUONG") # Cổ cột 1500x1500 đỡ trọn tháp 1200x1200!
    b.add_hatch_rect(mx + 550.0, my + 505.0, 1500.0, 1295.0, pattern="AR-CONC", scale=24.0)
    # 02 Bản mã chân tháp 400x400x20 (mặt cắt thấy 2 chân, tổng 4 chân = 16M24 cấp 8.8!)
    b.add_rect(mx + 680.0, my + 1805.0, 400.0, 24.0, layer="2_TUONG")
    b.add_rect(mx + 1520.0, my + 1805.0, 400.0, 24.0, layer="2_TUONG")
    # Cốt thép nét liền ĐỎ (lớp đáy Φ16a150 + LỚP TRÊN CHỐNG NHỔ Φ14a150 + 20Φ20 cổ cột + chấm thép!)
    b.add_line((mx + 60.0, my + 50.0), (mx + 2540.0, my + 50.0), layer="2_TUONG", color=1)
    b.add_line((mx + 60.0, my + 440.0), (mx + 2540.0, my + 440.0), layer="2_TUONG", color=1)  # Thép lớp trên chống gió nhổ!
    b.add_line((mx + 60.0, my + 50.0), (mx + 60.0, my + 440.0), layer="2_TUONG", color=1)
    b.add_line((mx + 2540.0, my + 50.0), (mx + 2540.0, my + 440.0), layer="2_TUONG", color=1)
    for rx in range(int(mx + 180), int(mx + 2500), 260):
        b.add_rebar_dot(rx, my + 75.0, 14.0)
        b.add_rebar_dot(rx, my + 415.0, 12.0)
    for cx_r in (mx + 620.0, mx + 1000.0, mx + 1600.0, mx + 1980.0):
        b.add_line((cx_r, my + 60.0), (cx_r, my + 1780.0), layer="2_TUONG", color=1)
    for dy_s in range(int(my + 650), int(my + 1750), 180):
        b.add_line((mx + 610.0, dy_s), (mx + 1990.0, dy_s), layer="3_THAY", color=1)  # Đai cổ cột Φ10a100
    b.add_dim_h(mx, mx + 2600.0, my - 105.0, my - 420.0)
    b.add_dim_v(my, my + 500.0, mx, mx - 350.0)
    b.add_dim_v(my + 500.0, my + 1800.0, mx, mx - 350.0)

    # Ghi chú M-SK1 rõ ràng bên phải
    b.add_leader((mx + 1920.0, my + 1815.0), (mx + 2750.0, my + 1880.0), (5450.0, my + 1880.0),
                 "4 Bản mã 400x400x20 + 16M24 (8.8) L=900", text_height_paper=1.35)
    b.add_leader((mx + 2050.0, my + 1250.0), (mx + 2750.0, my + 1350.0), (5450.0, my + 1350.0),
                 "Cổ cột 1500x1500 B25: 20Φ20, đai Φ10a100", text_height_paper=1.35)
    b.add_leader((mx + 2400.0, my + 440.0), (mx + 2750.0, my + 820.0), (5450.0, my + 820.0),
                 "Thép trên chống nhổ Φ14a150 + Dưới Φ16a150", text_height_paper=1.35)
    b.add_leader((mx + 2650.0, my - 50.0), (mx + 2750.0, my + 290.0), (5450.0, my + 290.0),
                 "BT lót B7.5 dày 100 | Giằng móng 300x600 (6Φ20)", text_height_paper=1.35)

    # === 2. TOP-RIGHT: CHI TIẾT GIÀN KHÔNG GIAN MÁI VÒM H=1,200mm (Q345B) + MẶT CẮT NGANG GIÀN HỘP ===
    gx, gy = 6050.0, 4450.0
    b.add_text("GIÀN KHÔNG GIAN VÒM H=1200 (Q345B) & MC NGANG (1:25)", (gx + 1950.0, gy + 2300.0), height_paper_mm=1.8, layer="0_KHUNG")
    b.add_rect(gx, gy, 2400.0, 114.0, layer="2_TUONG")
    b.add_rect(gx, gy + 1086.0, 2400.0, 114.0, layer="2_TUONG")
    for k in range(3):
        kx = gx + k * 800.0
        b.add_line((kx, gy + 114.0), (kx + 400.0, gy + 1086.0), layer="2_TUONG")
        b.add_line((kx + 400.0, gy + 1086.0), (kx + 800.0, gy + 114.0), layer="2_TUONG")
    b.add_line((gx - 120.0, gy + 1300.0), (gx + 2520.0, gy + 1300.0), layer="3_THAY")  # Bạt PVDF 950g/m²
    # Mặt cắt ngang giàn 4 cánh hộp (600×1200) bên phải
    bx_s = gx + 3100.0
    b.add_rect(bx_s, gy, 650.0, 1200.0, layer="3_THAY")
    b.add_line((bx_s, gy), (bx_s + 650.0, gy + 1200.0), layer="3_THAY")
    b.add_line((bx_s + 650.0, gy), (bx_s, gy + 1200.0), layer="3_THAY")
    for cx_p in (bx_s, bx_s + 650.0):
        for cy_p in (gy + 57.0, gy + 1143.0):
            b.add_circle((cx_p, cy_p), 57.0, layer="2_TUONG")
    b.add_text("MC GIÀN 4 CÁNH", (bx_s + 325.0, gy - 320.0), height_paper_mm=1.3)
    b.add_dim_v(gy, gy + 1200.0, gx, gx - 350.0)
    b.add_dim_chain_h([gx, gx + 800.0, gx + 1600.0, gx + 2400.0], gy, gy - 350.0)
    b.add_leader((gx + 1000.0, gy + 1300.0), (gx + 1200.0, gy + 1850.0), (9950.0, gy + 1850.0),
                 "Bạt PVDF 950g/m² + Cáp biên D16 Inox 316", text_height_paper=1.35)
    b.add_leader((gx + 2200.0, gy + 1140.0), (gx + 2500.0, gy + 1500.0), (9950.0, gy + 1500.0),
                 "4 cánh D114x6.0 (Q345B), bụng D60x3.5, giằng X D18", text_height_paper=1.35)

    # === 3. BOTTOM-LEFT: MẶT CẮT KẾT CẤU KHÁN ĐÀI BTCT (ĐỒNG BỘ BƯỚC TƯỜNG 1,750mm, MÓNG SÂU -0.800 + BT LÓT + BẺ THÉP GÓC LÕM!) ===
    kx, ky = 1250.0, 1750.0
    b.add_text("MẶT CẮT KẾT CẤU KHÁN ĐÀI BTCT B20 (BƯỚC TƯỜNG 1750mm) (1:25)", (kx + 2050.0, ky + 1900.0), height_paper_mm=1.8, layer="0_KHUNG")
    # 02 tường đỡ bước đúng 1,750mm + móng băng 1,000×400 sâu -0.800 + BT lót B7.5 + giằng đỉnh tường 220x200!
    for tx_w, h_w in ((kx, 680.0), (kx + 1750.0, 908.0)):
        b.add_rect(tx_w - 80.0, ky - 505.0, 1160.0, 100.0, layer="2_TUONG")  # BT lót B7.5
        b.add_rect(tx_w, ky - 400.0, 1000.0, 400.0, layer="2_TUONG")
        b.add_hatch_rect(tx_w, ky - 400.0, 1000.0, 400.0, pattern="AR-CONC", scale=22.0)
        b.add_rect(tx_w + 390.0, ky + 5.0, 220.0, h_w - 205.0, layer="2_TUONG")
        b.add_hatch_rect(tx_w + 390.0, ky + 5.0, 220.0, h_w - 205.0, pattern="ANSI31", scale=22.0)
        b.add_rect(tx_w + 390.0, ky + h_w - 195.0, 220.0, 195.0, layer="2_TUONG")  # Dầm giằng đỉnh tường 220x200!
    # Bản bậc thang BTCT B20 dày 150mm (1 đa giác kín + thép bẻ góc lõm 2 lớp!)
    step_poly = [
        (kx + 200.0, ky + 680.0), (kx + 1950.0, ky + 680.0), (kx + 1950.0, ky + 908.0),
        (kx + 3700.0, ky + 908.0), (kx + 3700.0, ky + 1058.0), (kx + 1800.0, ky + 1058.0),
        (kx + 1800.0, ky + 830.0), (kx + 200.0, ky + 830.0),
    ]
    b.add_closed_poly(step_poly, layer="2_TUONG")
    # Thép 2 lớp bẻ chéo neo qua cổ bậc (không bung bê tông bảo vệ!)
    b.add_line((kx + 240.0, ky + 715.0), (kx + 2150.0, ky + 715.0), layer="2_TUONG", color=1)
    b.add_line((kx + 240.0, ky + 795.0), (kx + 1840.0, ky + 795.0), layer="2_TUONG", color=1)
    b.add_line((kx + 1840.0, ky + 795.0), (kx + 1840.0, ky + 1020.0), layer="2_TUONG", color=1)
    b.add_line((kx + 1840.0, ky + 1020.0), (kx + 3650.0, ky + 1020.0), layer="2_TUONG", color=1)
    b.add_dim_chain_h([kx + 200.0, kx + 1950.0, kx + 3700.0], ky + 1058.0, ky + 1420.0)
    b.add_dim_v(ky - 400.0, ky, kx, kx - 320.0)
    b.add_dim_v(ky, ky + 830.0, kx, kx - 320.0)
    b.add_text("Bản BTCT B20 dày 150 (Φ12a150 2 lớp bẻ neo góc lõm) | Giằng 220x200 | Khe co giãn 20mm giữa khán đài", (kx + 2150.0, ky - 820.0), height_paper_mm=1.3)

    # === 4. BOTTOM-RIGHT: MÓNG CỘT ĐÈN M-CD1 (900×900×1,400 B20 + LỒNG THÉP 8Φ12 + CỌC TIẾP ĐỊA CHÔN SÂU -700 NỐI BẢN MÃ!) ===
    dx, dy = 6350.0, 1750.0
    b.add_text("MÓNG CỘT ĐÈN M-CD1 (900x900x1400) & TIẾP ĐỊA (1:25)", (dx + 1450.0, dy + 1900.0), height_paper_mm=1.8, layer="0_KHUNG")
    b.add_rect(dx - 80.0, dy - 105.0, 1060.0, 100.0, layer="2_TUONG")  # BT lót B7.5
    b.add_rect(dx, dy, 900.0, 1400.0, layer="2_TUONG")
    b.add_hatch_rect(dx, dy, 900.0, 1400.0, pattern="AR-CONC", scale=22.0)
    # Lồng thép móng 8Φ12 + đai Φ8a150
    b.add_line((dx + 60.0, dy + 50.0), (dx + 60.0, dy + 1350.0), layer="2_TUONG", color=1)
    b.add_line((dx + 840.0, dy + 50.0), (dx + 840.0, dy + 1350.0), layer="2_TUONG", color=1)
    for sy_d in range(int(dy + 150), int(dy + 1300), 220):
        b.add_line((dx + 60.0, sy_d), (dx + 840.0, sy_d), layer="3_THAY", color=1)
    b.add_rect(dx + 300.0, dy + 1405.0, 300.0, 20.0, layer="2_TUONG")  # Bản mã 300x300x14 + 4M20
    b.add_rect(dx + 360.0, dy + 1430.0, 180.0, 380.0, layer="2_TUONG")
    # Cọc tiếp địa lặp lại D16 L=2.4m đầu chôn sâu -700mm dưới cốt vỉa hè, nối dây đồng lên bulông bản mã!
    b.add_line((dx + 1250.0, dy - 200.0), (dx + 1250.0, dy + 700.0), layer="2_TUONG", color=1)
    b.add_line((dx + 600.0, dy + 1415.0), (dx + 1250.0, dy + 700.0), layer="3_THAY", color=1)
    b.add_dim_h(dx, dx + 900.0, dy - 105.0, dy - 420.0)
    b.add_dim_v(dy, dy + 1400.0, dx, dx - 320.0)
    b.add_leader((dx + 580.0, dy + 1420.0), (dx + 1400.0, dy + 1550.0), (9950.0, dy + 1550.0),
                 "4M20 L=700 (8.8), bản mã 300x300x14, HDPE D50", text_height_paper=1.3)
    b.add_leader((dx + 1250.0, dy + 400.0), (dx + 1400.0, dy + 920.0), (9950.0, dy + 920.0),
                 "Cọc tiếp địa lặp lại D16 L=2.4m (-0.7m) nối bãi MSB (R<=4Ω)", text_height_paper=1.3)

    # Ghi chú tiêu chuẩn kết cấu TCVN 5574:2018 & 5575:2012 dưới-trái
    b.add_text("GHI CHÚ KẾT CẤU (TCVN 5574:2018 & 5575:2012): BT lót B7.5 | Móng/WC/Khán đài/Đèn: B20 | Móng Sân khấu M-SK1: B25 | Thép CB240-T (Φ<=8), CB300-V (Φ>=10).",
               (800.0, 620.0), height_paper_mm=1.35, align=TextEntityAlignment.MIDDLE_LEFT)
    b.add_text("Lớp BT bảo vệ c0 = 40mm (móng/cổ cột), 30mm (khán đài/mái ngoài trời) | Kết cấu thép SS400/Q345B mạ kẽm nhúng nóng >=85um | Giả thiết R_đất >= 150kPa.",
               (800.0, 380.0), height_paper_mm=1.35, align=TextEntityAlignment.MIDDLE_LEFT)

    out = OUT_DIR / "07_KC02_KetCau_Mong_SanKhau_KhanDai.dxf"
    b.save(out)
    return out


def build_me01() -> Path:
    """ME-01 (Rev 02): Mặt bằng MEP, PCCC EV, Chống sét ESE, Mương B300 + Xương cá HDPE D90 + 12 Hố ga 800×800 + Cống D300/D400 có đấu nối + SLD + BOQ chuẩn 100%."""
    b = TCVNDrawingBuilder(
        scale=500,
        drawing_code="ME-01",
        drawing_title="MEP ĐIỆN, EV-PCCC, CHỐNG SÉT & THOÁT NƯỚC",
        project_name=PROJ,
        subtitle="TỦ MSB/DB, CÁP CÓ PE, ESE, MƯƠNG B300, 12 HỐ GA 800x800 & BOQ",
    )
    b.add_tcvn_a3_frame()

    ox, oy = 33500.0, 49500.0
    L, W = 130000.0, 76000.0
    cy = oy + W / 2.0
    draw_master_base_1_500(b, ox, oy, is_mep=True)

    # 1. Tủ điện MSB-KTX (250A) + DB-STAGE (160A) + DB-EV1/2 (63A IP65) + Tuyến cáp ĐI VUÔNG GÓC DỌC HÀNH LANG (hết cắt chéo móng!)
    b.add_rect(ox + 124200.0, cy - 1800.0, 2200.0, 3600.0, layer="2_TUONG", color=1)
    b.add_text("MSB-250A", (ox + 127200.0, cy + 5200.0), height_paper_mm=1.45, color=1)
    # Tuyến cáp vuông góc từ MSB dọc hành lang sau sân khấu -> DB-STAGE, DB-WC1/2, DB-EV1/2
    b.add_line((ox + 125300.0, cy - 27500.0), (ox + 125300.0, cy + 27500.0), layer="1_TRUC", linetype="CENTER")
    b.add_line((ox + 106200.0, cy + 27500.0), (ox + 125300.0, cy + 27500.0), layer="1_TRUC", linetype="CENTER")
    b.add_line((ox + 106200.0, cy - 27500.0), (ox + 125300.0, cy - 27500.0), layer="1_TRUC", linetype="CENTER")
    # Tủ DB-EV1/2 + Nút EPO + Tủ PCCC Lithium tại 2 trạm sạc
    for sy, lbl in ((1, "DB-EV1+EPO"), (-1, "DB-EV2+EPO")):
        b.add_rect(ox + 109000.0, cy + sy * 27500.0 - 900.0, 1800.0, 1800.0, layer="2_TUONG", color=1)
        b.add_text(lbl, (ox + 104000.0, cy + sy * 35600.0), height_paper_mm=1.35, color=1)

    # 12 Cột đèn pha LED H=7.8m (10 cột biên + 2 cột quảng trường có tuyến cáp nối đầy đủ!)
    lamp_xs = [ox + 17000.0, ox + 39000.0, ox + 55000.0, ox + 73000.0, ox + 89000.0]
    for lx in lamp_xs:
        for sy in (-1, 1):
            b.add_circle((lx, cy + sy * 26500.0), 1050.0, layer="2_TUONG", color=1)
    b.add_line((ox + 17000.0, cy + 26500.0), (ox + 125300.0, cy + 26500.0), layer="1_TRUC", linetype="CENTER")
    b.add_line((ox + 17000.0, cy - 26500.0), (ox + 125300.0, cy - 26500.0), layer="1_TRUC", linetype="CENTER")
    for sy in (-1, 1):
        b.add_circle((ox + 87000.0, cy + sy * 14500.0), 1050.0, layer="2_TUONG", color=1)
        b.add_line((ox + 87000.0, cy + sy * 14500.0), (ox + 87000.0, cy + sy * 26500.0), layer="1_TRUC", linetype="CENTER")

    # Hệ chống sét ESE sân khấu (vòng bảo vệ tâm sân khấu) + 02 Trụ chữa cháy ngoài nhà D100 dọc đường 8m!
    b.add_circle((ox + 116450.0, cy), 3800.0, layer="1_TRUC", linetype="DASHED")
    b.add_text("KIM ESE", (ox + 116450.0, cy), height_paper_mm=1.4, color=1)
    for tx_h in (ox + 28000.0, ox + 106000.0):
        b.add_circle((tx_h, oy - 2500.0), 1200.0, layer="2_TUONG", color=1)
        b.add_text("TC-D100", (tx_h, oy - 5200.0), height_paper_mm=1.25, color=1)

    # 2. Mương B300 bao sân + Mạng ống xương cá HDPE D90 dưới sân bóng + 12 Hố ga 800×800 (bước <= 23m!) + Cống D300->D400 đấu nối cống đường!
    b.add_rect(ox + 13200.0, cy - 25800.0, 63600.0, 51600.0, layer="3_THAY", linetype="DASHED")  # Mương B300 quanh 2 sân
    # Xương cá HDPE D90 (5 nhánh) dưới sân bóng đá
    for kx in (ox + 18500.0, ox + 23500.0, ox + 28500.0, ox + 33500.0, ox + 38500.0):
        b.add_line((kx, cy - 25000.0), (kx, cy + 25000.0), layer="3_THAY", linetype="DASHED", color=3)

    # 12 Hố ga 800×800 (6 hố/tuyến, bước ~22m <= 30m chuẩn TCVN 7957!) + đoạn nhánh nối từ mương B300 + đoạn đấu nối ra trục đường!
    hg_xs = [ox + 14000.0, ox + 36000.0, ox + 58000.0, ox + 80000.0, ox + 102000.0, ox + 123000.0]
    for gx in hg_xs:
        for sy in (-1, 1):
            gy = cy + sy * 35500.0
            b.add_rect(gx - 900.0, gy - 900.0, 1800.0, 1800.0, layer="2_TUONG")
            if gx <= ox + 80000.0:
                b.add_line((gx, cy + sy * 25800.0), (gx, gy), layer="3_THAY", linetype="DASHED")  # Ống nhánh D300 băng dưới đường chạy!
    b.add_line((ox + 14000.0, cy + 35500.0), (ox + 123000.0, cy + 35500.0), layer="3_THAY", linetype="DASHED")
    b.add_line((ox + 14000.0, cy - 35500.0), (ox + 123000.0, cy - 35500.0), layer="3_THAY", linetype="DASHED")
    # Đấu nối xả ra hố ga cống trục đường hiện hữu (2 góc Đông-Bắc & Đông-Nam)
    b.add_line((ox + 123000.0, cy + 35500.0), (ox + 134000.0, cy + 35500.0), layer="2_TUONG", linetype="DASHED")
    b.add_line((ox + 123000.0, cy - 35500.0), (ox + 134000.0, cy - 35500.0), layer="2_TUONG", linetype="DASHED")

    # 02 Bể tự hoại 3 ngăn chuẩn kích thước 4.0×1.8m (V=8m³) + tuyến thoát nước thải riêng uPVC D160 ra đường!
    for sy in (-1, 1):
        by_s = cy + sy * 24200.0
        b.add_rect(ox + 122600.0, by_s - 900.0, 4000.0, 1800.0, layer="2_TUONG")
        b.add_line((ox + 126600.0, by_s), (ox + 134000.0, by_s), layer="3_THAY", linetype="DASHED", color=30)

    b.add_text("MƯƠNG B300 & XƯƠNG CÁ HDPE D90", (ox + 28500.0, cy + 12000.0), height_paper_mm=1.45, color=3)
    b.add_text("CÁP NGẦM 4x25+E16 (EV) | 4x10+E10 (ĐÈN)", (ox + 61000.0, cy + 20500.0), height_paper_mm=1.45, color=1)
    b.add_text("CỐNG MƯA D300->D400 (i=0.5%, ĐÁY -0.95 -> -1.50m) -> ĐẤU NỐI ĐƯỜNG", (ox + 68000.0, oy + W + 10200.0), height_paper_mm=1.45)

    # Dim tổng (lọt hoàn toàn trong lề trái 25mm!)
    b.add_dim_h(ox, ox + L, oy - 7200.0, oy - 15500.0)
    b.add_dim_v(oy, oy + W, ox - 7200.0, ox - 15500.0)

    # Cột Bảng BOQ chuẩn xác 100% khớp bản vẽ + Sơ đồ tủ điện tóm tắt
    tx = 173000.0
    b.add_text("BẢNG KHỐI LƯỢNG CHUẨN QS (REV 02)", (tx + 15500.0, 136000.0), height_paper_mm=1.7, layer="0_KHUNG")
    boq = [
        ("1. Cỏ nhân tạo 50mm", "1,450 m²"),
        ("2. Sơn Acrylic 6 lớp", "1,500 m²"),
        ("3. Tartan 4 làn (thực)", "1,194 m²"),
        ("4. Quảng trường & hè", "3,875 m²"),
        ("5. Mương B300 nắp gang", "230 md"),
        ("6. Ống xương cá D90", "250 md"),
        ("7. Cống D300-400 + nhánh", "316 md"),
        ("8. Hố ga 800x800", "12 hố"),
        ("9. Sân khấu+LED+ESE", "01 cụm"),
        ("10. Khán đài + 02 Logo", "01 gói"),
        ("11. 02 WC + 02 BTH 8m³", "02 cụm"),
        ("12. 02 Trạm sạc (16 trụ)", "02 cụm"),
        ("13. Đèn pha LED 7.8m", "12 cột"),
        ("14. Trụ cứu hỏa D100", "02 trụ"),
    ]
    b.add_rect(tx, 58000.0, 31000.0, 75000.0, layer="0_KHUNG")
    for idx, (k, v) in enumerate(boq):
        yy = 130300.0 - idx * 5300.0
        if idx < len(boq) - 1:
            b.add_line((tx, yy - 2650.0), (tx + 31000.0, yy - 2650.0), layer="3_THAY")
        b.add_text(k, (tx + 800.0, yy), height_paper_mm=1.35, align=TextEntityAlignment.MIDDLE_LEFT)
        b.add_text(v, (tx + 30200.0, yy), height_paper_mm=1.35, align=TextEntityAlignment.MIDDLE_RIGHT)

    # Sơ đồ nguyên lý (SLD) & Quy cách MEP-PCCC dưới-trái
    b.add_text("SLD ĐIỆN: TBA KTX --(4x120+E70)--> MSB-KTX (250A+SPD T1+2) --> DB-STAGE (160A, 4x50+E25) | DB-EV1/2 (63A IP65, 4x25+E16, RCBO Type A 30mA + EPO)",
               (15000.0, 17500.0), height_paper_mm=1.35, align=TextEntityAlignment.MIDDLE_LEFT)
    b.add_text("CHIẾU SÁNG & PCCC: DB-LIGHT (3P cân pha, 4x10+E10, 12 cột 2x300W) | Bãi tiếp địa tổng R<=4Ω | Kim ESE R<=10Ω | Bình F-500 & Chăn cháy pin EV.",
               (15000.0, 12800.0), height_paper_mm=1.35, align=TextEntityAlignment.MIDDLE_LEFT)
    b.add_text("THOÁT NƯỚC: Tách riêng mưa (D300-D400, phủ đất >=0.7m, đấu nối trục đường) & thải WC (BTH 4.0x1.8m -> uPVC D160 i=1% ra cống thải KTX).",
               (15000.0, 8200.0), height_paper_mm=1.35, align=TextEntityAlignment.MIDDLE_LEFT)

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
    qa_lines = ["=" * 82, f"BÁO CÁO QA HỒ SƠ BẢN VẼ THI CÔNG TCVN (REV 02 - ĐÃ THẨM TRA 5 KS) — {PROJ}", "=" * 82]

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
    qa_lines.append("-" * 82)
    qa_lines.append(mline)
    (OUT_DIR / "00_BaoCao_QA_TCVN.txt").write_text("\n".join(qa_lines) + "\n", encoding="utf-8")

    png_paths = []
    for dxf_path, tab, _ in entries:
        png_path = OUT_DIR / "preview_png" / (dxf_path.stem + ".png")
        render_dxf_to_png(dxf_path, png_path, dpi=200)
        png_paths.append(png_path)
        print(f"[PNG] {png_path.name}")

    from PIL import Image
    imgs = [Image.open(p).convert("RGB") for p in png_paths]
    pdf_path = OUT_DIR / "HoSo_BanVeThiCong_KTX_130x76m_8To_A3.pdf"
    imgs[0].save(str(pdf_path), save_all=True, append_images=imgs[1:], resolution=200.0)
    print(f"[PDF] {pdf_path.name} ({len(imgs)} trang A3)")

    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
