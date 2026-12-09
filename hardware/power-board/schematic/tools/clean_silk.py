"""clean_silk.py: place every F.SilkS Reference text cleanly without overlapping pads, silk lines,
board edges, or other Reference labels, using JLC-compliant stroke width (0.16 mm >= 0.153 mm)."""
import pcbnew

IU, MM = pcbnew.FromMM, pcbnew.ToMM


def _rect_intersects(a, b):
    return not (a[2] <= b[0] or a[0] >= b[2] or a[3] <= b[1] or a[1] >= b[3])


def _pad_boxes(board, margin_mm=0.25):
    boxes = []
    for f in board.GetFootprints():
        for p in f.Pads():
            bb = p.GetBoundingBox()
            boxes.append((
                MM(bb.GetLeft()) - margin_mm,
                MM(bb.GetTop()) - margin_mm,
                MM(bb.GetRight()) + margin_mm,
                MM(bb.GetBottom()) + margin_mm,
            ))
    return boxes


def _silk_graphic_boxes(board, margin_mm=0.12):
    boxes = []
    for f in board.GetFootprints():
        for g in f.GraphicalItems():
            if g.GetLayer() == pcbnew.F_SilkS:
                bb = g.GetBoundingBox()
                boxes.append((
                    MM(bb.GetLeft()) - margin_mm,
                    MM(bb.GetTop()) - margin_mm,
                    MM(bb.GetRight()) + margin_mm,
                    MM(bb.GetBottom()) + margin_mm,
                ))
    return boxes


def _courtyard_boxes(board):
    boxes = []
    for f in board.GetFootprints():
        cy = f.GetCourtyard(pcbnew.F_CrtYd)
        bb = cy.BBox() if cy.OutlineCount() else f.GetBoundingBox()
        boxes.append((
            f.GetReference(),
            (MM(bb.GetLeft()), MM(bb.GetTop()), MM(bb.GetRight()), MM(bb.GetBottom())),
        ))
    return boxes


def clean_silkscreen(board, x_min, y_min, x_max, y_max, text_h=0.80, stroke=0.16, edge_margin=0.4):
    """Reposition F.SilkS Reference labels on board so they don't hit pads, silk graphics, edges, other courtyards, or each other."""
    pad_boxes = _pad_boxes(board, margin_mm=0.25)
    gfx_boxes = _silk_graphic_boxes(board, margin_mm=0.12)
    cy_boxes = _courtyard_boxes(board)
    placed = []  # (x0, y0, x1, y1) of placed reference labels

    # Sort smallest/densest footprints first so tight clusters get first pick, testpoints/holes last
    fps = list(board.GetFootprints())
    fps.sort(key=lambda f: (f.GetReference().startswith(('TP', 'H', 'TH')), len(list(f.Pads())), f.GetReference()))

    for f in fps:
        ref_field = f.Reference()
        if ref_field.GetLayer() != pcbnew.F_SilkS or not ref_field.IsVisible():
            continue
        # Hide M3/TH mounting hole refs if desired? No, keep them visible if they fit nicely
        ref_field.SetTextSize(pcbnew.VECTOR2I(IU(text_h), IU(text_h)))
        ref_field.SetTextThickness(IU(stroke))
        ref_field.SetTextAngleDegrees(0)
        ref_field.SetKeepUpright(True)

        # Estimate rendered text box width/height
        txt = f.GetReference()
        tw = max(len(txt) * text_h * 0.72 + stroke, text_h)
        th = text_h + stroke

        cy = f.GetCourtyard(pcbnew.F_CrtYd)
        bb = cy.BBox() if cy.OutlineCount() else f.GetBoundingBox()
        cx = (MM(bb.GetLeft()) + MM(bb.GetRight())) / 2.0
        cy_c = (MM(bb.GetTop()) + MM(bb.GetBottom())) / 2.0
        fx0, fy0, fx1, fy1 = MM(bb.GetLeft()), MM(bb.GetTop()), MM(bb.GetRight()), MM(bb.GetBottom())

        # Candidate positions: (x, y, rot_deg) in board/page mm
        # Try close above, below, right, left, then further rings, both 0 deg and 90 deg
        gap = 0.35
        cands = []
        for mult in (1.0, 1.8, 2.8, 4.0):
            g = gap * mult
            # Horizontal (0 deg)
            cands.append((cx, fy0 - g - th / 2.0, 0))
            cands.append((cx, fy1 + g + th / 2.0, 0))
            cands.append((fx1 + g + tw / 2.0, cy_c, 0))
            cands.append((fx0 - g - tw / 2.0, cy_c, 0))
            # Corners
            cands.append((fx1 + g + tw / 2.0, fy0 - g / 2.0, 0))
            cands.append((fx0 - g - tw / 2.0, fy0 - g / 2.0, 0))
            cands.append((fx1 + g + tw / 2.0, fy1 + g / 2.0, 0))
            cands.append((fx0 - g - tw / 2.0, fy1 + g / 2.0, 0))
            # Vertical (90 deg)
            cands.append((fx1 + g + th / 2.0, cy_c, 90))
            cands.append((fx0 - g - th / 2.0, cy_c, 90))
            cands.append((cx, fy0 - g - tw / 2.0, 90))
            cands.append((cx, fy1 + g + tw / 2.0, 90))

        best = None
        best_cost = 1e9
        for px, py, rot in cands:
            w, h = (tw, th) if rot == 0 else (th, tw)
            box = (px - w / 2.0, py - h / 2.0, px + w / 2.0, py + h / 2.0)
            # Hard reject outside board edge
            if box[0] < x_min + edge_margin or box[2] > x_max - edge_margin or box[1] < y_min + edge_margin or box[3] > y_max - edge_margin:
                continue
            pad_hits = sum(1 for pb in pad_boxes if _rect_intersects(box, pb))
            txt_hits = sum(1 for tb in placed if _rect_intersects(box, tb))
            gfx_hits = sum(1 for gb in gfx_boxes if _rect_intersects(box, gb))
            other_cy_hits = sum(1 for rname, cb in cy_boxes if rname != txt and _rect_intersects(box, cb))
            dist = ((px - cx) ** 2 + (py - cy_c) ** 2) ** 0.5
            cost = pad_hits * 2000.0 + txt_hits * 1000.0 + other_cy_hits * 300.0 + gfx_hits * 100.0 + dist * 2.0 + (0.5 if rot != 0 else 0.0)
            if cost < best_cost:
                best_cost = cost
                best = (px, py, rot, box)
            if pad_hits == 0 and txt_hits == 0 and gfx_hits == 0 and other_cy_hits == 0:
                break

        if best is not None:
            px, py, rot, box = best
            ref_field.SetPosition(pcbnew.VECTOR2I(IU(px), IU(py)))
            ref_field.SetTextAngleDegrees(rot)
            placed.append((box[0] - 0.1, box[1] - 0.1, box[2] + 0.1, box[3] + 0.1))
