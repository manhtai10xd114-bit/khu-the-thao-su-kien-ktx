#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tcvn_cad_core.py — Thư viện CAD chuẩn TCVN (Rev 02: Nâng cấp nét in kiến trúc CTB trắng, bóng trục nét liền, chống tràn khung tên)."""

import math
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

import ezdxf
from ezdxf.enums import TextEntityAlignment

TCVN_LAYERS = [
    ("0_KHUNG", 7, "CONTINUOUS", 50, "Khung bản vẽ & khung tên chuẩn TCVN"),
    ("1_TRUC", 1, "CENTER", 13, "Hệ trục định vị & ký hiệu trục"),
    ("2_TUONG", 2, "CONTINUOUS", 35, "Tường xây, bó vỉa, kết cấu cắt qua"),
    ("3_THAY", 4, "CONTINUOUS", 18, "Nét thấy, thiết bị, cửa, lan can, tuyến ống/dây"),
    ("4_DIM_TEXT", 141, "CONTINUOUS", 13, "Kích thước 3 lớp & ghi chú tiếng Việt Unicode"),
    ("5_HATCH", 8, "CONTINUOUS", 9, "Mặt cắt vật liệu gạch, bê tông, đá dăm, đất"),
]

A3_W, A3_H = 420.0, 297.0
MARGIN_LEFT, MARGIN_OTHER = 25.0, 10.0


class TCVNDrawingBuilder:
    def __init__(
        self,
        scale: int,
        drawing_code: str,
        drawing_title: str,
        project_name: str = "KHU THỂ THAO & QUẢNG TRƯỜNG SỰ KIỆN KTX ĐHQG-HCM (130×76m)",
        subtitle: str = "",
        roles: Optional[List[Tuple[str, str]]] = None,
    ):
        self.scale = scale
        self.drawing_code = drawing_code
        self.drawing_title = drawing_title
        self.project_name = project_name
        self.subtitle = subtitle
        self.roles = roles or [
            ("CHỦ TRÌ", "KTS. CHỦ TRÌ"),
            ("THIẾT KẾ", "KS. THIẾT KẾ"),
            ("THẨM TRA", "HỘI ĐỒNG 5 KS"),
        ]

        self.doc = ezdxf.new("R2010", setup=True)
        self.msp = self.doc.modelspace()
        self._segment_registry: Set[Tuple[str, Tuple[int, int], Tuple[int, int]]] = set()
        self._duplicates_prevented = 0

        self._configure_header()
        self._configure_linetypes()
        self._configure_layers()
        self._configure_styles()

    def _configure_header(self) -> None:
        h = self.doc.header
        h["$INSUNITS"] = 4
        h["$MEASUREMENT"] = 1
        h["$LWDISPLAY"] = 1
        h["$PSLTSCALE"] = 1
        h["$LTSCALE"] = float(self.scale) * 0.45
        h["$DIMSCALE"] = 1.0

    def _configure_linetypes(self) -> None:
        lt = self.doc.linetypes
        if "CENTER" in lt:
            lt.remove("CENTER")
        lt.add("CENTER", pattern=[30.0, 18.0, -4.0, 4.0, -4.0], description="Center ____ _ ____")
        if "DASHED" in lt:
            lt.remove("DASHED")
        lt.add("DASHED", pattern=[12.0, 8.0, -4.0], description="Dashed __ __ __")

    def _configure_layers(self) -> None:
        for name, color, linetype, lw, _ in TCVN_LAYERS:
            if name in self.doc.layers:
                ly = self.doc.layers.get(name)
                ly.dxf.color = color
                ly.dxf.linetype = linetype
                ly.dxf.lineweight = lw
            else:
                self.doc.layers.add(name=name, color=color, linetype=linetype, lineweight=lw)

    def _configure_styles(self) -> None:
        if "TCVN_ARIAL" not in self.doc.styles:
            self.doc.styles.add("TCVN_ARIAL", font="arial.ttf")

        s = float(self.scale)
        ds_name = f"TCVN_{self.scale}"
        if ds_name in self.doc.dimstyles:
            self.doc.dimstyles.remove(ds_name)
        self.dimstyle_name = ds_name

        dim_txt_mm = 1.65 if self.scale <= 25 else 2.05
        dim_tick_mm = 0.90 if self.scale <= 25 else 1.15
        self.doc.dimstyles.add(
            ds_name,
            dxfattribs={
                "dimtxsty": "TCVN_ARIAL",
                "dimtxt": dim_txt_mm * s,
                "dimasz": dim_tick_mm * s,
                "dimtsz": dim_tick_mm * s,
                "dimexe": 1.0 * s,
                "dimexo": 0.9 * s,
                "dimgap": 0.50 * s,
                "dimtad": 1,
                "dimtih": 0,
                "dimtoh": 0,
                "dimdec": 0,
                "dimzin": 8,
                "dimclrd": 141,
                "dimclre": 141,
                "dimclrt": 141,
                "dimlwd": 13,
                "dimlwe": 13,
                "dimlfac": 1.0,
                "dimtix": 1,
                "dimtmove": 2,
            },
        )

    @staticmethod
    def _seg_key(layer: str, p1: Tuple[float, float], p2: Tuple[float, float]):
        a = (round(p1[0] * 10), round(p1[1] * 10))
        b = (round(p2[0] * 10), round(p2[1] * 10))
        return (layer, a, b) if a <= b else (layer, b, a)

    def add_line(self, p1, p2, layer="3_THAY", linetype=None, color=None, lineweight=None):
        if math.hypot(p2[0] - p1[0], p2[1] - p1[1]) < 0.05:
            return None
        key = self._seg_key(layer, p1, p2)
        if key in self._segment_registry:
            self._duplicates_prevented += 1
            return None
        self._segment_registry.add(key)
        attribs = {"layer": layer}
        if linetype:
            attribs["linetype"] = linetype
        if color is not None:
            attribs["color"] = color
        if lineweight is not None:
            attribs["lineweight"] = lineweight
        return self.msp.add_line(p1, p2, dxfattribs=attribs)

    def add_closed_poly(self, pts, layer="2_TUONG", linetype=None, color=None, lineweight=None):
        clean_pts = [tuple(p) for p in pts]
        if len(clean_pts) < 3:
            return None
        n = len(clean_pts)
        all_dup = True
        for i in range(n):
            k = self._seg_key(layer, clean_pts[i], clean_pts[(i + 1) % n])
            if k not in self._segment_registry:
                all_dup = False
            self._segment_registry.add(k)
        if all_dup:
            self._duplicates_prevented += 1
            return None
        attribs = {"layer": layer}
        if linetype:
            attribs["linetype"] = linetype
        if color is not None:
            attribs["color"] = color
        if lineweight is not None:
            attribs["lineweight"] = lineweight
        return self.msp.add_lwpolyline(clean_pts, close=True, dxfattribs=attribs)

    def add_rect(self, x, y, w, h, layer="2_TUONG", linetype=None, color=None, lineweight=None):
        return self.add_closed_poly(
            [(x, y), (x + w, y), (x + w, y + h), (x, y + h)],
            layer=layer, linetype=linetype, color=color, lineweight=lineweight,
        )

    def add_open_poly(self, pts, layer="3_THAY", linetype=None, color=None, lineweight=None):
        pts_l = [tuple(p) for p in pts]
        if len(pts_l) < 2:
            return None
        out = []
        for i in range(len(pts_l) - 1):
            e = self.add_line(pts_l[i], pts_l[i + 1], layer=layer, linetype=linetype, color=color, lineweight=lineweight)
            if e is not None:
                out.append(e)
        return out

    def add_circle(self, center, radius, layer="3_THAY", linetype="CONTINUOUS", color=None, lineweight=None):
        attribs = {"layer": layer}
        if linetype:
            attribs["linetype"] = linetype
        if color is not None:
            attribs["color"] = color
        if lineweight is not None:
            attribs["lineweight"] = lineweight
        return self.msp.add_circle(center, radius, dxfattribs=attribs)

    def add_arc(self, center, radius, start_deg, end_deg, layer="3_THAY", linetype="CONTINUOUS", color=None):
        attribs = {"layer": layer}
        if linetype:
            attribs["linetype"] = linetype
        if color is not None:
            attribs["color"] = color
        return self.msp.add_arc(center, radius, start_deg, end_deg, dxfattribs=attribs)

    def add_hatch_poly(self, pts, pattern="ANSI31", scale=None, angle=0.0, holes=None, layer="5_HATCH", solid=False, color=None):
        attribs = {"layer": layer}
        if color is not None:
            attribs["color"] = color
        hatch = self.msp.add_hatch(dxfattribs=attribs)
        if solid:
            hatch.set_solid_fill(color=color if color is not None else 8)
        else:
            hatch.set_pattern_fill(pattern, scale=scale if scale is not None else float(self.scale), angle=angle)
        hatch.paths.add_polyline_path(list(pts), is_closed=True)
        if holes:
            for hole in holes:
                hatch.paths.add_polyline_path(list(hole), is_closed=True)
        return hatch

    def add_hatch_rect(self, x, y, w, h, pattern="ANSI31", scale=None, angle=0.0, layer="5_HATCH", solid=False, color=None):
        return self.add_hatch_poly(
            [(x, y), (x + w, y), (x + w, y + h), (x, y + h)],
            pattern=pattern, scale=scale, angle=angle, layer=layer, solid=solid, color=color,
        )

    def add_text(self, text, pos, height_paper_mm=2.2, layer="4_DIM_TEXT", align=TextEntityAlignment.MIDDLE_CENTER, rotation=0.0, color=None):
        attribs = {"layer": layer, "style": "TCVN_ARIAL", "height": height_paper_mm * self.scale, "rotation": rotation}
        if color is not None:
            attribs["color"] = color
        t = self.msp.add_text(text, dxfattribs=attribs)
        t.set_placement(pos, align=align)
        return t

    def add_dim_h(self, x1, x2, y_base, y_dim, override_text=None):
        if abs(x2 - x1) < 1.0:
            return None
        dim = self.msp.add_linear_dim(
            base=(min(x1, x2), y_dim), p1=(x1, y_base), p2=(x2, y_base),
            angle=0, dimstyle=self.dimstyle_name, dxfattribs={"layer": "4_DIM_TEXT"},
        )
        if override_text is not None:
            dim.dimension.dxf.text = override_text
        dim.render()
        return dim

    def add_dim_v(self, y1, y2, x_base, x_dim, override_text=None):
        if abs(y2 - y1) < 1.0:
            return None
        dim = self.msp.add_linear_dim(
            base=(x_dim, min(y1, y2)), p1=(x_base, y1), p2=(x_base, y2),
            angle=90, dimstyle=self.dimstyle_name, dxfattribs={"layer": "4_DIM_TEXT"},
        )
        if override_text is not None:
            dim.dimension.dxf.text = override_text
        dim.render()
        return dim

    def add_dim_chain_h(self, xs, y_base, y_dim):
        for i in range(len(xs) - 1):
            self.add_dim_h(xs[i], xs[i + 1], y_base, y_dim)

    def add_dim_chain_v(self, ys, x_base, x_dim):
        for i in range(len(ys) - 1):
            self.add_dim_v(ys[i], ys[i + 1], x_base, x_dim)

    def add_grid_bubble(self, center, label, radius_paper=3.1):
        """Bóng trục nét liền mảnh chuẩn TCVN."""
        self.add_circle(center, radius_paper * self.scale, layer="1_TRUC", linetype="CONTINUOUS")
        self.add_text(label, center, height_paper_mm=2.25, layer="1_TRUC")

    def add_tree_plan(self, cx, cy, r_mm=1800.0):
        """Block cây xanh kiến trúc trên mặt bằng (vòng tán + tán trong + tâm gốc)."""
        self.add_circle((cx, cy), r_mm, layer="3_THAY", color=3)
        self.add_circle((cx, cy), r_mm * 0.22, layer="3_THAY", color=3)
        for k in range(6):
            a0 = k * 60.0 + 10.0
            self.add_arc((cx, cy), r_mm * 0.68, a0, a0 + 36.0, layer="3_THAY", color=3)

    def add_tree_elev(self, cx, y0, h_mm=6200.0):
        """Cây xanh kiến trúc trên mặt đứng / mặt cắt."""
        self.add_line((cx, y0), (cx, y0 + h_mm * 0.55), layer="3_THAY", color=3)
        self.add_line((cx, y0 + h_mm * 0.36), (cx - h_mm * 0.16, y0 + h_mm * 0.50), layer="3_THAY", color=3)
        self.add_line((cx, y0 + h_mm * 0.42), (cx + h_mm * 0.15, y0 + h_mm * 0.55), layer="3_THAY", color=3)
        self.add_circle((cx, y0 + h_mm * 0.66), h_mm * 0.32, layer="3_THAY", color=3)
        self.add_circle((cx - h_mm * 0.22, y0 + h_mm * 0.56), h_mm * 0.20, layer="3_THAY", color=3)
        self.add_circle((cx + h_mm * 0.22, y0 + h_mm * 0.56), h_mm * 0.20, layer="3_THAY", color=3)

    def add_rebar_dot(self, cx, cy, r_mm=16.0):
        """Chấm cốt thép cắt ngang màu đỏ chuẩn kết cấu."""
        self.add_circle((cx, cy), r_mm, layer="2_TUONG", color=1, lineweight=35)
        self.add_circle((cx, cy), r_mm * 0.45, layer="2_TUONG", color=1, lineweight=35)

    def add_v_logo_vector(self, cx, cy, w, h, color_left=4, color_right=141):
        """Vẽ biểu tượng V-wave chuẩn KTX&ĐTĐH dạng vector sắc nét trên bản vẽ CAD."""
        # 5 dải chéo trái xanh dương
        for i in range(5):
            x_top = cx - w * 0.48 + i * (w * 0.12)
            x_bot = cx - w * 0.12 + i * (w * 0.085)
            y_top = cy + h * 0.44
            y_bot = cy - h * 0.44 + i * (h * 0.145)
            self.add_line((x_top, y_top), (x_bot, y_bot), layer="3_THAY", color=color_left, lineweight=30)
        # 5 dải sóng ngang phải xanh navy
        for i in range(5):
            yy = cy - h * 0.36 + i * (h * 0.165)
            xl = cx - w * 0.06 + i * (w * 0.07)
            xr = cx + w * 0.46
            self.add_line((xl, yy), (xr, yy), layer="3_THAY", color=color_right, lineweight=30)

    def add_elevation_mark(self, x_point, y_level, label, direction="right", tail_paper=13.0):
        s = float(self.scale)
        h_tri = w_tri = 2.0 * s
        tail = tail_paper * s
        p_tip = (x_point, y_level)
        p_l = (x_point - w_tri, y_level + h_tri)
        p_m = (x_point, y_level + h_tri)
        p_r = (x_point + w_tri, y_level + h_tri)
        if direction == "right":
            p_end = (x_point + tail, y_level + h_tri)
            t_pos = (x_point + w_tri + 0.8 * s, y_level + h_tri + 0.8 * s)
            align = TextEntityAlignment.BOTTOM_LEFT
            self.add_hatch_poly([p_tip, p_m, p_r], layer="4_DIM_TEXT", solid=True, color=141)
        else:
            p_end = (x_point - tail, y_level + h_tri)
            t_pos = (x_point - w_tri - 0.8 * s, y_level + h_tri + 0.8 * s)
            align = TextEntityAlignment.BOTTOM_RIGHT
            self.add_hatch_poly([p_tip, p_l, p_m], layer="4_DIM_TEXT", solid=True, color=141)
        self.add_line(p_l, p_tip, layer="4_DIM_TEXT")
        self.add_line(p_tip, p_r, layer="4_DIM_TEXT")
        self.add_line(p_l, p_r, layer="4_DIM_TEXT")
        self.add_line(p_r if direction == "right" else p_l, p_end, layer="4_DIM_TEXT")
        self.add_text(label, t_pos, height_paper_mm=1.75, layer="4_DIM_TEXT", align=align)

    def add_leader(self, p_target, p_elbow, p_end, text, text_height_paper=1.55, above=True):
        s = float(self.scale)
        self.add_circle(p_target, 0.42 * s, layer="4_DIM_TEXT")
        self.add_line(p_target, p_elbow, layer="4_DIM_TEXT")
        self.add_line(p_elbow, p_end, layer="4_DIM_TEXT")
        dy = (0.85 * s) if above else (-0.85 * s)
        if p_end[0] >= p_elbow[0]:
            pos = (p_elbow[0] + 0.7 * s, p_elbow[1] + dy)
            align = TextEntityAlignment.BOTTOM_LEFT if above else TextEntityAlignment.TOP_LEFT
        else:
            pos = (p_elbow[0] - 0.7 * s, p_elbow[1] + dy)
            align = TextEntityAlignment.BOTTOM_RIGHT if above else TextEntityAlignment.TOP_RIGHT
        self.add_text(text, pos, height_paper_mm=text_height_paper, layer="4_DIM_TEXT", align=align)

    def add_section_marker(self, p1, p2, label, arrow_dir="left"):
        s = float(self.scale)
        self.add_line(p1, p2, layer="1_TRUC", linetype="CENTER")
        dx, dy = p2[0] - p1[0], p2[1] - p1[1]
        L = math.hypot(dx, dy) or 1.0
        ux, uy = dx / L, dy / L
        nx, ny = (-uy, ux) if arrow_dir == "left" else (uy, -ux)
        bar = 4.2 * s
        arr = 3.0 * s
        for pt, sign in ((p1, 1), (p2, -1)):
            e = (pt[0] + sign * ux * bar, pt[1] + sign * uy * bar)
            self.add_line(pt, e, layer="2_TUONG", lineweight=50)
            a_tip = (pt[0] + nx * arr, pt[1] + ny * arr)
            self.add_line(pt, a_tip, layer="1_TRUC", linetype="CONTINUOUS")
            lbl_pos = (a_tip[0] + nx * 2.2 * s, a_tip[1] + ny * 2.2 * s)
            self.add_text(label, lbl_pos, height_paper_mm=2.3, layer="1_TRUC")

    def add_tcvn_a3_frame(self) -> None:
        s = float(self.scale)
        w, h, ml, mo = A3_W * s, A3_H * s, MARGIN_LEFT * s, MARGIN_OTHER * s
        self.add_rect(0, 0, w, h, layer="0_KHUNG", lineweight=13)
        self.add_rect(ml, mo, w - ml - mo, h - 2 * mo, layer="0_KHUNG", lineweight=50)

        # Khung tên TCVN 7285:2003 mở rộng ô tên bản vẽ thành 76mm để chữ tiếng Việt rộng rãi không bao giờ chạm vách
        tb_w, tb_h = 152.0 * s, 32.0 * s
        tb_x, tb_y = w - mo - tb_w, mo
        self.add_rect(tb_x, tb_y, tb_w, tb_h, layer="0_KHUNG", lineweight=50)

        y_row1 = tb_y + 25.0 * s
        x_col1 = tb_x + 42.0 * s
        x_col2 = tb_x + tb_w - 34.0 * s
        self.add_line((tb_x, y_row1), (tb_x + tb_w, y_row1), layer="0_KHUNG", lineweight=35)
        self.add_line((x_col1, tb_y), (x_col1, y_row1), layer="0_KHUNG", lineweight=35)
        self.add_line((x_col2, tb_y), (x_col2, y_row1), layer="0_KHUNG", lineweight=35)
        self.add_line((tb_x + 17.0 * s, tb_y), (tb_x + 17.0 * s, y_row1), layer="0_KHUNG", lineweight=18)
        for i in (1, 2):
            yy = tb_y + i * (25.0 / 3.0) * s
            self.add_line((tb_x, yy), (x_col1, yy), layer="0_KHUNG", lineweight=18)
        self.add_line((x_col2, tb_y + 16.5 * s), (tb_x + tb_w, tb_y + 16.5 * s), layer="0_KHUNG", lineweight=18)
        self.add_line((x_col2, tb_y + 8.2 * s), (tb_x + tb_w, tb_y + 8.2 * s), layer="0_KHUNG", lineweight=18)

        proj_txt = f"CÔNG TRÌNH: {self.project_name}"
        h_proj = min(1.9, 142.0 / max(1.0, len(proj_txt) * 0.78))
        self.add_text(proj_txt, (tb_x + tb_w / 2.0, tb_y + 28.5 * s), height_paper_mm=h_proj, layer="0_KHUNG")
        row_h = (25.0 / 3.0) * s
        for idx, (role, person) in enumerate(self.roles[:3]):
            yc = tb_y + (2 - idx + 0.5) * row_h
            self.add_text(role, (tb_x + 8.5 * s, yc), height_paper_mm=1.55, layer="4_DIM_TEXT")
            self.add_text(person, (tb_x + 29.5 * s, yc), height_paper_mm=1.50, layer="4_DIM_TEXT")

        xm = (x_col1 + x_col2) / 2.0
        mid_w_mm = 70.0
        self.add_text("TÊN BẢN VẼ (REV 02 — THẨM TRA 5 KS):", (xm, tb_y + 21.3 * s), height_paper_mm=1.45, layer="4_DIM_TEXT")
        h_title = min(1.80, mid_w_mm / max(1.0, len(self.drawing_title) * 0.80))
        self.add_text(self.drawing_title, (xm, tb_y + 13.8 * s), height_paper_mm=h_title, layer="0_KHUNG")
        if self.subtitle:
            h_sub = min(1.25, mid_w_mm / max(1.0, len(self.subtitle) * 0.76))
            self.add_text(self.subtitle, (xm, tb_y + 6.3 * s), height_paper_mm=h_sub, layer="4_DIM_TEXT")

        xr = x_col2 + 17.0 * s
        self.add_text(f"TỶ LỆ: 1:{self.scale}", (xr, tb_y + 20.8 * s), height_paper_mm=1.8, layer="4_DIM_TEXT")
        self.add_text(f"BẢN VẼ: {self.drawing_code}", (xr, tb_y + 12.4 * s), height_paper_mm=2.1, layer="0_KHUNG")
        self.add_text(f"A3 | {datetime.now().strftime('%d/%m/%Y')}", (xr, tb_y + 4.1 * s), height_paper_mm=1.5, layer="4_DIM_TEXT")

    def save(self, filepath: Path) -> None:
        filepath.parent.mkdir(parents=True, exist_ok=True)
        self.doc.saveas(str(filepath))


def _estimate_text_bbox(entity):
    if entity.dxftype() != "TEXT":
        return None
    txt = (entity.dxf.text or "").strip()
    if not txt:
        return None
    h = float(entity.dxf.height)
    w = max(len(txt) * h * 0.52, h * 0.55)
    rot = math.radians(float(getattr(entity.dxf, "rotation", 0.0)))
    halign = getattr(entity.dxf, "halign", 0)
    valign = getattr(entity.dxf, "valign", 0)
    if halign != 0 or valign != 0:
        ax, ay = entity.dxf.align_point.x, entity.dxf.align_point.y
    else:
        ax, ay = entity.dxf.insert.x, entity.dxf.insert.y

    lx0, lx1 = (-w / 2.0, w / 2.0) if halign in (1, 4) else ((-w, 0.0) if halign == 2 else (0.0, w))
    ly0, ly1 = (-h / 2.0, h / 2.0) if (valign == 2 or halign == 4) else ((-h, 0.0) if valign == 3 else (0.0, h))
    px, py = (lx1 - lx0) * 0.05, (ly1 - ly0) * 0.10
    corners = [(lx0 + px, ly0 + py), (lx1 - px, ly0 + py), (lx1 - px, ly1 - py), (lx0 + px, ly1 - py)]
    c, s = math.cos(rot), math.sin(rot)
    xs = [ax + x * c - y * s for x, y in corners]
    ys = [ay + x * s + y * c for x, y in corners]
    return (min(xs), min(ys), max(xs), max(ys), txt)


def audit_dxf(dxf_path: Path) -> Dict[str, object]:
    doc = ezdxf.readfile(str(dxf_path))
    msp = doc.modelspace()
    auditor = doc.audit()

    layer_issues = []
    for name, color, ltype, lw, _ in TCVN_LAYERS:
        if name not in doc.layers:
            layer_issues.append(f"Thiếu layer {name}")
            continue
        ly = doc.layers.get(name)
        if ly.dxf.color != color:
            layer_issues.append(f"{name}: sai màu ({ly.dxf.color} != {color})")
        if ly.dxf.linetype.upper() != ltype.upper():
            layer_issues.append(f"{name}: sai nét ({ly.dxf.linetype} != {ltype})")
        if ly.dxf.lineweight != lw:
            layer_issues.append(f"{name}: sai bề dày ({ly.dxf.lineweight} != {lw})")

    seen_segs = set()
    dup_lines = 0
    open_walls = 0
    dim_count = 0
    hatch_count = 0
    text_boxes = []
    entity_counts: Dict[str, int] = {}

    for e in msp:
        et = e.dxftype()
        entity_counts[et] = entity_counts.get(et, 0) + 1
        layer = e.dxf.layer
        if et == "LINE":
            p1 = (round(e.dxf.start.x * 10), round(e.dxf.start.y * 10))
            p2 = (round(e.dxf.end.x * 10), round(e.dxf.end.y * 10))
            k = (layer, p1, p2) if p1 <= p2 else (layer, p2, p1)
            if k in seen_segs:
                dup_lines += 1
            seen_segs.add(k)
        elif et == "LWPOLYLINE":
            if layer == "2_TUONG" and not e.closed:
                open_walls += 1
            pts = [(round(p[0] * 10), round(p[1] * 10)) for p in e.get_points("xy")]
            n = len(pts)
            for i in range(n if e.closed else n - 1):
                a, b_pt = pts[i], pts[(i + 1) % n]
                if a == b_pt:
                    continue
                k = (layer, a, b_pt) if a <= b_pt else (layer, b_pt, a)
                if k in seen_segs:
                    dup_lines += 1
                seen_segs.add(k)
        elif et == "DIMENSION":
            dim_count += 1
        elif et == "HATCH":
            hatch_count += 1
        elif et == "TEXT":
            box = _estimate_text_bbox(e)
            if box:
                text_boxes.append(box)

    overlaps = []
    for i in range(len(text_boxes)):
        ax0, ay0, ax1, ay1, atxt = text_boxes[i]
        for j in range(i + 1, len(text_boxes)):
            bx0, by0, bx1, by1, btxt = text_boxes[j]
            if ax0 < bx1 and ax1 > bx0 and ay0 < by1 and ay1 > by0:
                overlaps.append((atxt, btxt))

    return {
        "file": dxf_path.name,
        "entities_total": sum(entity_counts.values()),
        "entity_counts": entity_counts,
        "layer_issues": layer_issues,
        "duplicate_segments": dup_lines,
        "open_wall_polylines": open_walls,
        "dimension_count": dim_count,
        "hatch_count": hatch_count,
        "text_count": len(text_boxes),
        "text_overlaps": overlaps,
        "dxf_audit_errors": len(auditor.errors),
        "passed": (
            len(layer_issues) == 0
            and dup_lines == 0
            and open_walls == 0
            and len(overlaps) == 0
            and len(auditor.errors) == 0
        ),
    }


def render_dxf_to_png(dxf_path: Path, png_path: Path, dpi: int = 220) -> None:
    """
    Xuất ảnh bản vẽ in A3 chuẩn Hồ sơ Thiết kế Kiến trúc (nền giấy trắng chuyên nghiệp,
    bảng màu nét in CTB sắc nét: nét cắt đen đậm, trục/thép đỏ thẫm, thiết bị xanh dương,
    cây xanh lá đậm, hatch xám nhạt thanh mảnh, chữ Unicode sắc nét).
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from ezdxf.addons.drawing import Frontend, RenderContext
    from ezdxf.addons.drawing.config import BackgroundPolicy, ColorPolicy, Configuration
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend

    plt.rcParams["font.sans-serif"] = ["Liberation Sans", "DejaVu Sans", "Arial"]
    plt.rcParams["axes.unicode_minus"] = False

    doc = ezdxf.readfile(str(dxf_path))
    if os.name != "nt":
        for font_cand in (
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ):
            if os.path.exists(font_cand) and "TCVN_ARIAL" in doc.styles:
                doc.styles.get("TCVN_ARIAL").dxf.font = os.path.basename(font_cand)
                break

    # Áp bảng màu in CTB chuẩn giấy trắng trên bản sao trong RAM (không làm thay đổi file DXF gốc!)
    ctb_layer_rgb = {
        "0_KHUNG":    (17, 24, 39),     # Đen than sắc nét (khung tên)
        "1_TRUC":     (196, 30, 58),    # Đỏ kỹ thuật (trục & đường cắt)
        "2_TUONG":    (15, 23, 42),     # Đen đậm (tường/kết cấu cắt qua)
        "3_THAY":     (2, 102, 160),    # Xanh kiến trúc đậm (nét thấy, thiết bị, cửa)
        "4_DIM_TEXT": (23, 66, 118),    # Xanh navy (Dim & chữ tiếng Việt cực dễ đọc)
        "5_HATCH":    (138, 150, 166),  # Xám xanh mảnh (hatch vật liệu dịu mắt)
    }
    for lname, rgb in ctb_layer_rgb.items():
        if lname in doc.layers:
            doc.layers.get(lname).rgb = rgb

    # Chuyển các entity override màu ACI (ví dụ cây xanh color=3, thép đỏ color=1, Tartan color=30) sang màu in CTB đẹp trên nền trắng
    aci_to_rgb = {
        1: (204, 24, 42),      # Đỏ thép/chống sét/PCCC
        3: (22, 128, 60),      # Xanh lá cây cảnh quan
        4: (3, 105, 161),      # Xanh dương kiến trúc
        30: (194, 65, 12),     # Đỏ gạch Tartan / lam gỗ
        141: (23, 66, 118),    # Navy đậm
        8: (148, 163, 184),    # Xám mảnh
    }
    for e in doc.modelspace():
        c = getattr(e.dxf, "color", 256)
        if c in aci_to_rgb:
            e.rgb = aci_to_rgb[c]
    for blk in doc.blocks:
        for e in blk:
            c = getattr(e.dxf, "color", 256)
            if c in aci_to_rgb:
                e.rgb = aci_to_rgb[c]

    fig = plt.figure(figsize=(16.54, 11.69), dpi=dpi)
    ax = fig.add_axes([0.008, 0.008, 0.984, 0.984])
    ax.set_facecolor("#FFFFFF")
    fig.patch.set_facecolor("#FFFFFF")

    ctx = RenderContext(doc)
    cfg = Configuration.defaults().with_changes(
        background_policy=BackgroundPolicy.CUSTOM,
        custom_bg_color="#FFFFFF",
        color_policy=ColorPolicy.COLOR,
        lineweight_scaling=1.35,
    )
    Frontend(ctx, MatplotlibBackend(ax), config=cfg).draw_layout(doc.modelspace(), finalize=True)
    ax.set_aspect("equal")
    ax.axis("off")
    png_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(str(png_path), dpi=dpi, facecolor="#FFFFFF")
    plt.close(fig)
