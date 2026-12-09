"""make_ibom.py <board.kicad_pcb> <out_ibom.html> <title> (KiCad Python):
Generate a self-contained Interactive HTML BOM (iBOM) for hand-reflow assembly on a 200x200 mm hot plate.
Works cleanly offline over file:// in Safari, Chrome, Firefox, and Edge (safe localStorage fallback,
explicit SVG sizing, scroll-wheel zoom & drag-pan, crosshair highlight, pin-1 red markers, keyboard nav)."""
import os, sys, json, collections, re
import pcbnew

IU, MM = pcbnew.FromMM, pcbnew.ToMM

def main():
    pcb_path, out_html, title = sys.argv[1:4]
    b = pcbnew.LoadBoard(pcb_path)
    edge = b.GetBoardEdgesBoundingBox()
    x0, y0 = MM(edge.GetLeft()), MM(edge.GetTop())
    w, h = MM(edge.GetWidth()), MM(edge.GetHeight())

    parts = []
    groups = collections.defaultdict(list)
    for f in b.GetFootprints():
        ref = f.GetReference()
        if f.IsDNP() or f.IsBoardOnly() or f.IsExcludedFromBOM():
            continue
        val = f.GetValue()
        fp = f.GetFPIDAsString().split(':')[-1]
        pos = f.GetPosition()
        cx, cy = MM(pos.x) - x0, MM(pos.y) - y0
        cy_poly = f.GetCourtyard(pcbnew.F_CrtYd)
        bb = cy_poly.BBox() if cy_poly.OutlineCount() else f.GetBoundingBox()
        bx0, by0 = MM(bb.GetLeft()) - x0, MM(bb.GetTop()) - y0
        bw, bh = MM(bb.GetWidth()), MM(bb.GetHeight())
        pads = []
        for p in f.Pads():
            pp = p.GetPosition()
            ps = p.GetSize()
            prot = round(-p.GetOrientationDegrees(), 1)
            pads.append([
                p.GetNumber(),
                round(MM(pp.x) - x0, 2),
                round(MM(pp.y) - y0, 2),
                round(MM(ps.x), 2),
                round(MM(ps.y), 2),
                1 if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH else 0,
                prot,
            ])
        parts.append({
            'ref': ref, 'val': val, 'fp': fp,
            'x': round(bx0, 2), 'y': round(by0, 2), 'w': round(bw, 2), 'h': round(bh, 2),
            'cx': round(cx, 2), 'cy': round(cy, 2), 'rot': round(f.GetOrientationDegrees(), 1),
            'pads': pads,
        })
        groups[(val, fp)].append(ref)

    def rkey(s):
        m = re.match(r'([A-Za-z]+)(\d+)', s)
        return (m.group(1), int(m.group(2))) if m else (s, 0)

    bom = []
    for (val, fp), refs in sorted(groups.items(), key=lambda kv: rkey(sorted(kv[1], key=rkey)[0])):
        refs = sorted(refs, key=rkey)
        bom.append({'refs': refs, 'val': val, 'fp': fp, 'qty': len(refs)})

    data = {'title': title, 'w': round(w, 2), 'h': round(h, 2), 'parts': parts, 'bom': bom}
    # Escape </script> defensively if ever present in values
    data_json = json.dumps(data).replace('</', '<\\/')

    html = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — Interactive BOM</title>
<style>
* {{ box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif; }}
html, body {{ margin: 0; padding: 0; background: #0b1120; color: #e2e8f0; }}
#app {{ display: flex; height: 780px; width: 100%; overflow: hidden; }}
#left {{ width: 46%; min-width: 360px; border-right: 1px solid #1e293b; display: flex; flex-direction: column; background: #0f172a; }}
#hdr {{ padding: 12px 14px; background: #1e293b; border-bottom: 1px solid #334155; flex-shrink: 0; }}
#hdr h1 {{ margin: 0 0 4px 0; font-size: 15px; color: #38bdf8; }}
#hdr .meta {{ font-size: 12px; color: #94a3b8; display: flex; gap: 12px; align-items: center; flex-wrap: wrap; }}
#hdr .bar {{ display: flex; gap: 6px; margin-top: 8px; align-items: center; }}
#search {{ flex: 1; padding: 6px 10px; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #f8fafc; font-size: 13px; }}
.btn {{ padding: 5px 9px; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #e2e8f0; font-size: 12px; cursor: pointer; white-space: nowrap; }}
.btn:hover {{ background: #334155; }}
.btn.active {{ background: #0369a1; border-color: #38bdf8; color: #fff; }}
#tblwrap {{ flex: 1; overflow-y: auto; }}
table {{ width: 100%; border-collapse: collapse; font-size: 12px; }}
th {{ position: sticky; top: 0; z-index: 2; background: #1e293b; text-align: left; padding: 7px 8px; border-bottom: 1px solid #334155; color: #94a3b8; }}
td {{ padding: 6px 8px; border-bottom: 1px solid #1e293b; vertical-align: top; cursor: pointer; }}
tr:hover {{ background: #1e293b; }}
tr.sel {{ background: #0369a1 !important; color: #fff; }}
tr.done td {{ opacity: 0.42; text-decoration: line-through; }}
#right {{ flex: 1; display: flex; flex-direction: column; background: #020617; overflow: hidden; }}
#toolbar {{ display: flex; justify-content: space-between; align-items: center; gap: 10px; padding: 8px 12px; background: #0f172a; border-bottom: 1px solid #1e293b; flex-shrink: 0; }}
#info {{ font-size: 12px; color: #e2e8f0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
#controls {{ display: flex; gap: 6px; flex-shrink: 0; }}
#stage {{ flex: 1; position: relative; overflow: hidden; display: flex; align-items: center; justify-content: center; cursor: grab; }}
#stage.dragging {{ cursor: grabbing; }}
#pcb {{ width: 100%; height: 100%; display: block; user-select: none; }}
.fp-box {{ fill: #1e293b; fill-opacity: 0.78; stroke: #64748b; stroke-width: 0.22; cursor: pointer; }}
.fp-box:hover {{ stroke: #38bdf8; stroke-width: 0.4; }}
.fp-box.placed {{ fill: #14532d; stroke: #22c55e; fill-opacity: 0.7; }}
.fp-box.hl {{ fill: #f59e0b !important; fill-opacity: 0.92 !important; stroke: #fef08a !important; stroke-width: 0.7 !important; }}
.pad {{ fill: #d4af37; fill-opacity: 0.85; pointer-events: none; }}
.pad.p1 {{ fill: #ef4444; }}
.pad.pth {{ stroke: #020617; stroke-width: 0.18; }}
.ref-lbl {{ fill: #f8fafc; font-size: 1.45px; font-weight: 700; text-anchor: middle; dominant-baseline: central; pointer-events: none; }}
.crosshair {{ stroke: #facc15; stroke-width: 0.35; stroke-dasharray: 1.2 1.0; pointer-events: none; opacity: 0.85; }}
.hl-ring {{ fill: none; stroke: #fef08a; stroke-width: 0.65; pointer-events: none; }}
</style></head><body>
<div id="app">
  <div id="left">
    <div id="hdr">
      <h1>{title}</h1>
      <div class="meta">
        <strong id="prog" style="color:#4ade80;">0 / {len(parts)} placed (0%)</strong>
        <span>Board: {w:.1f} &times; {h:.1f} mm &bull; ENIG &bull; 0.12 mm stencil</span>
      </div>
      <div class="bar">
        <input id="search" type="text" placeholder="Filter ref (U1, C1), value, or footprint... (↑/↓ step, Space check)">
        <button class="btn" id="btnHideDone" title="Hide placed rows">Hide done</button>
        <button class="btn" id="btnResetProg" title="Clear all checkmarks">Clear</button>
      </div>
    </div>
    <div id="tblwrap"><table>
      <thead><tr><th style="width:28px">&#10003;</th><th style="width:36px">Qty</th><th>Refs</th><th>Value</th><th>Footprint</th></tr></thead>
      <tbody id="tbody"></tbody>
    </table></div>
  </div>
  <div id="right">
    <div id="toolbar">
      <div id="info">Click any BOM row (or part on board) to highlight placement &amp; pin-1 (red pad). Scroll to zoom, drag to pan.</div>
      <div id="controls">
        <button class="btn" id="btnZoomIn">+</button>
        <button class="btn" id="btnZoomOut">&minus;</button>
        <button class="btn" id="btnZoomFit">Fit</button>
      </div>
    </div>
    <div id="stage">
      <svg id="pcb" xmlns="http://www.w3.org/2000/svg" viewBox="-4 -4 {w+8:.2f} {h+8:.2f}" preserveAspectRatio="xMidYMid meet"></svg>
    </div>
  </div>
</div>
<script>
(function() {{
  const DATA = {data_json};
  const KEY = "ibom_" + DATA.title.replace(/\\W+/g, "_");

  function loadPlaced() {{
    try {{
      const raw = window.localStorage.getItem(KEY);
      if (raw) return new Set(JSON.parse(raw));
    }} catch (e) {{}}
    return new Set();
  }}
  function savePlaced() {{
    try {{
      window.localStorage.setItem(KEY, JSON.stringify([...placed]));
    }} catch (e) {{}}
    updateProg();
  }}

  let placed = loadPlaced();
  let selectedRefs = new Set();
  let selectedRowIdx = -1;
  let hideDone = false;

  // ViewBox zoom/pan state
  const fullVB = {{ x: -4, y: -4, w: DATA.w + 8, h: DATA.h + 8 }};
  let vb = {{ ...fullVB }};
  const svg = document.getElementById("pcb");
  const ns = "http://www.w3.org/2000/svg";

  function applyVB() {{
    svg.setAttribute("viewBox", vb.x.toFixed(2) + " " + vb.y.toFixed(2) + " " + vb.w.toFixed(2) + " " + vb.h.toFixed(2));
  }}

  function zoomAt(factor, cx, cy) {{
    const nw = Math.max(12, Math.min(fullVB.w * 1.4, vb.w * factor));
    const nh = nw * (fullVB.h / fullVB.w);
    const rx = (cx - vb.x) / vb.w;
    const ry = (cy - vb.y) / vb.h;
    vb.x = cx - rx * nw;
    vb.y = cy - ry * nh;
    vb.w = nw;
    vb.h = nh;
    applyVB();
  }}

  function updateProg() {{
    const pct = Math.round(100 * placed.size / Math.max(1, DATA.parts.length));
    document.getElementById("prog").textContent = placed.size + " / " + DATA.parts.length + " placed (" + pct + "%)";
  }}

  function el(tag, attrs, parent) {{
    const e = document.createElementNS(ns, tag);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
    if (parent) parent.appendChild(e);
    return e;
  }}

  // Board outline + silk grid
  el("rect", {{ x: 0, y: 0, width: DATA.w, height: DATA.h, rx: 0.8, fill: "#0b3b24", stroke: "#eab308", "stroke-width": 0.45 }}, svg);
  const partsLayer = el("g", {{ id: "partsLayer" }}, svg);
  const overlayLayer = el("g", {{ id: "overlayLayer" }}, svg);

  const fpEls = {{}};
  const partByRef = {{}};
  DATA.parts.forEach(p => {{
    partByRef[p.ref] = p;
    const g = el("g", {{}}, partsLayer);
    const r = el("rect", {{ x: p.x, y: p.y, width: p.w, height: p.h, rx: 0.2, class: "fp-box" }}, g);
    p.pads.forEach(pd => {{
      const isP1 = pd[0] === "1";
      const cls = (isP1 ? "pad p1" : "pad") + (pd[5] ? " pth" : "");
      const attrs = {{ x: pd[1] - pd[3] / 2, y: pd[2] - pd[4] / 2, width: pd[3], height: pd[4], rx: pd[5] ? Math.min(pd[3], pd[4]) / 2 : 0.08, class: cls }};
      if (pd[6]) attrs.transform = "rotate(" + pd[6] + " " + pd[1] + " " + pd[2] + ")";
      el("rect", attrs, g);
    }});
    const t = el("text", {{ x: p.x + p.w / 2, y: p.y + p.h / 2, class: "ref-lbl" }}, g);
    t.textContent = p.ref;
    g.addEventListener("click", (ev) => {{
      ev.stopPropagation();
      selectRefs([p.ref], p.ref + " — " + p.val + " (" + p.fp + ") @ (" + p.cx + ", " + p.cy + ") mm, rot " + p.rot + "°");
    }});
    fpEls[p.ref] = r;
  }});

  function refreshSvg() {{
    overlayLayer.innerHTML = "";
    DATA.parts.forEach(p => {{
      const r = fpEls[p.ref];
      const isHl = selectedRefs.has(p.ref);
      r.classList.toggle("placed", placed.has(p.ref));
      r.classList.toggle("hl", isHl);
      if (isHl) {{
        const cx = p.x + p.w / 2;
        const cy = p.y + p.h / 2;
        const rad = Math.max(p.w, p.h) / 2 + 1.4;
        el("circle", {{ cx, cy, r: rad, class: "hl-ring" }}, overlayLayer);
        el("line", {{ x1: 0, y1: cy, x2: DATA.w, y2: cy, class: "crosshair" }}, overlayLayer);
        el("line", {{ x1: cx, y1: 0, x2: cx, y2: DATA.h, class: "crosshair" }}, overlayLayer);
      }}
    }});
  }}

  function selectRefs(refs, msg) {{
    selectedRefs = new Set(refs);
    document.getElementById("info").textContent = msg;
    const rows = Array.from(document.querySelectorAll("#tbody tr"));
    selectedRowIdx = -1;
    rows.forEach((tr, idx) => {{
      const rlist = tr.dataset.refs.split(",");
      const match = rlist.some(r => selectedRefs.has(r));
      tr.classList.toggle("sel", match);
      if (match && selectedRowIdx === -1) selectedRowIdx = idx;
    }});
    refreshSvg();
  }}

  function renderTable(q = "") {{
    const tb = document.getElementById("tbody");
    tb.innerHTML = "";
    const ql = q.trim().toLowerCase();
    DATA.bom.forEach(row => {{
      const allDone = row.refs.every(r => placed.has(r));
      if (hideDone && allDone) return;
      const txt = (row.refs.join(",") + " " + row.val + " " + row.fp).toLowerCase();
      if (ql && !txt.includes(ql)) return;
      const tr = document.createElement("tr");
      tr.dataset.refs = row.refs.join(",");
      if (allDone) tr.classList.add("done");
      if (row.refs.some(r => selectedRefs.has(r))) tr.classList.add("sel");
      const cb = document.createElement("input");
      cb.type = "checkbox";
      cb.checked = allDone;
      cb.addEventListener("click", (e) => {{
        e.stopPropagation();
        row.refs.forEach(r => cb.checked ? placed.add(r) : placed.delete(r));
        savePlaced();
        renderTable(document.getElementById("search").value);
        refreshSvg();
      }});
      const td0 = document.createElement("td");
      td0.appendChild(cb);
      tr.appendChild(td0);
      [row.qty, row.refs.join(", "), row.val, row.fp].forEach(v => {{
        const td = document.createElement("td");
        td.textContent = v;
        tr.appendChild(td);
      }});
      tr.addEventListener("click", () => {{
        selectRefs(row.refs, row.val + " (" + row.fp + ") — " + row.qty + "x: " + row.refs.join(", "));
      }});
      tb.appendChild(tr);
    }});
  }}

  // Controls & mouse pan/zoom
  document.getElementById("search").addEventListener("input", (e) => renderTable(e.target.value));
  document.getElementById("btnHideDone").addEventListener("click", (e) => {{
    hideDone = !hideDone;
    e.target.classList.toggle("active", hideDone);
    renderTable(document.getElementById("search").value);
  }});
  document.getElementById("btnResetProg").addEventListener("click", () => {{
    if (placed.size === 0 || window.confirm("Clear all placed checkmarks?")) {{
      placed.clear(); savePlaced(); renderTable(document.getElementById("search").value); refreshSvg();
    }}
  }});
  document.getElementById("btnZoomIn").addEventListener("click", () => zoomAt(0.75, vb.x + vb.w / 2, vb.y + vb.h / 2));
  document.getElementById("btnZoomOut").addEventListener("click", () => zoomAt(1.33, vb.x + vb.w / 2, vb.y + vb.h / 2));
  document.getElementById("btnZoomFit").addEventListener("click", () => {{ vb = {{ ...fullVB }}; applyVB(); }});

  const stage = document.getElementById("stage");
  stage.addEventListener("wheel", (e) => {{
    e.preventDefault();
    const rect = svg.getBoundingClientRect();
    const sx = vb.x + ((e.clientX - rect.left) / rect.width) * vb.w;
    const sy = vb.y + ((e.clientY - rect.top) / rect.height) * vb.h;
    zoomAt(e.deltaY < 0 ? 0.85 : 1.18, sx, sy);
  }}, {{ passive: false }});

  let drag = null;
  stage.addEventListener("mousedown", (e) => {{
    drag = {{ x: e.clientX, y: e.clientY, vbx: vb.x, vby: vb.y }};
    stage.classList.add("dragging");
  }});
  window.addEventListener("mousemove", (e) => {{
    if (!drag) return;
    const rect = svg.getBoundingClientRect();
    const scale = Math.max(vb.w / Math.max(1, rect.width), vb.h / Math.max(1, rect.height));
    vb.x = drag.vbx - (e.clientX - drag.x) * scale;
    vb.y = drag.vby - (e.clientY - drag.y) * scale;
    applyVB();
  }});
  window.addEventListener("mouseup", () => {{
    drag = null;
    stage.classList.remove("dragging");
  }});

  // Keyboard navigation: Up/Down step BOM rows, Space toggles check
  window.addEventListener("keydown", (e) => {{
    if (document.activeElement === document.getElementById("search")) return;
    const rows = Array.from(document.querySelectorAll("#tbody tr"));
    if (!rows.length) return;
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {{
      e.preventDefault();
      const next = e.key === "ArrowDown" ? Math.min(rows.length - 1, selectedRowIdx + 1) : Math.max(0, selectedRowIdx - 1);
      rows[next].click();
      rows[next].scrollIntoView({{ block: "nearest" }});
    }} else if (e.key === " " && selectedRowIdx >= 0 && rows[selectedRowIdx]) {{
      e.preventDefault();
      rows[selectedRowIdx].querySelector("input[type=checkbox]").click();
    }}
  }});

  function fitWindow() {{
    try {{
      if (window.self === window.top && window.innerHeight > 400) {{
        document.getElementById("app").style.height = window.innerHeight + "px";
      }}
    }} catch (e) {{}}
  }}
  window.addEventListener("resize", fitWindow);
  fitWindow();

  renderTable();
  refreshSvg();
  updateProg();
}})();
</script></body></html>'''
    open(out_html, 'w', encoding='utf-8').write(html)
    print(f'Wrote iBOM {out_html}: {len(parts)} fitted parts, {len(bom)} BOM lines')
    sys.stdout.flush()

if __name__ == '__main__':
    main()
    os._exit(0)
