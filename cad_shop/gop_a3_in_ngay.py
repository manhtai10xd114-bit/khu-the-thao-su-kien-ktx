#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gop_a3_in_ngay.py — Gộp nhiều file DXF TCVN vào 1 file CAD in ngay khổ A3."""

from pathlib import Path
from typing import List, Tuple
import ezdxf
from ezdxf.addons import Importer
from tcvn_cad_core import A3_H, A3_W, TCVN_LAYERS


def _setup_a3_layout(doc, tab_name: str, center_xy: Tuple[float, float], view_height: float) -> None:
    if tab_name in doc.layouts:
        doc.layouts.delete(tab_name)
    layout = doc.layouts.new(tab_name)
    layout.page_setup(
        size=(A3_W, A3_H),
        margins=(0.0, 0.0, 0.0, 0.0),
        units="mm",
        offset=(0.0, 0.0),
        rotation=0,
        scale=(1.0, 1.0),
        name="ISO_full_bleed_A3_(420.00_x_297.00_MM)",
        device="DWG To PDF.pc3",
    )
    if "DEFPOINTS" not in doc.layers:
        doc.layers.add("DEFPOINTS")
        doc.layers.get("DEFPOINTS").dxf.plot = 0
    vp = layout.add_viewport(
        center=(A3_W / 2.0, A3_H / 2.0),
        size=(A3_W, A3_H),
        view_center_point=center_xy,
        view_height=view_height,
        status=2,
        dxfattribs={"layer": "DEFPOINTS"},
    )
    vp.dxf.flags |= 16384  # Display Locked


def merge_dxf_to_a3(entries: List[Tuple[Path, str, int]], output_path: Path) -> Path:
    first_path, first_tab, first_scale = entries[0]
    master = ezdxf.readfile(str(first_path))
    master.header["$INSUNITS"] = 4
    master.header["$MEASUREMENT"] = 1
    master.header["$LWDISPLAY"] = 1
    master.header["$PSLTSCALE"] = 0
    master.header["$LTSCALE"] = 50.0

    for name, color, ltype, lw, _ in TCVN_LAYERS:
        if name in master.layers:
            ly = master.layers.get(name)
            ly.dxf.color = color
            ly.dxf.linetype = ltype
            ly.dxf.lineweight = lw

    msp = master.modelspace()
    layout_specs = [(first_tab, (A3_W * first_scale / 2.0, A3_H * first_scale / 2.0), A3_H * first_scale)]
    cursor_x = A3_W * first_scale + 12000.0

    for src_path, tab_name, sc in entries[1:]:
        src_doc = ezdxf.readfile(str(src_path))
        for ds in src_doc.dimstyles:
            if ds.dxf.name not in master.dimstyles:
                attrs = {k: v for k, v in ds.dxfattribs().items() if k not in ("handle", "owner", "name")}
                master.dimstyles.add(ds.dxf.name, dxfattribs=attrs)

        for ent in list(src_doc.modelspace()):
            ent.translate(cursor_x, 0.0, 0.0)

        prev_n = len(msp)
        imp = Importer(src_doc, master)
        imp.import_modelspace()
        imp.finalize()

        for ent in list(msp)[prev_n:]:
            if ent.dxftype() == "DIMENSION":
                ent.dxf.discard("geometry")
                ent.render()

        layout_specs.append((tab_name, (cursor_x + A3_W * sc / 2.0, A3_H * sc / 2.0), A3_H * sc))
        cursor_x += A3_W * sc + 12000.0

    for tab_name, cxy, vh in layout_specs:
        _setup_a3_layout(master, tab_name, cxy, vh)

    if "Layout1" in master.layouts and "Layout1" not in [t for t, _, _ in layout_specs]:
        master.layouts.delete("Layout1")
    master.layouts.set_active_layout(layout_specs[0][0])

    output_path.parent.mkdir(parents=True, exist_ok=True)
    master.saveas(str(output_path))
    return output_path
