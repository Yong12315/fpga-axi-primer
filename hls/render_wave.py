"""Render Stream and memory-mapped write waveforms from the captured HLS XSim VCD."""

import re
import sys
from bisect import bisect_right
from html import escape
from pathlib import Path

TRANSACTIONS = {
    "Stream": ("src_V_T", ("DATA",)),
    "Address": ("m_axi_gmem_AW", ("ADDR", "LEN")),
    "Write data": ("m_axi_gmem_W", ("DATA", "STRB", "LAST")),
    "Response": ("m_axi_gmem_B", ("RESP",)),
}
INPUTS = ("10203040", "50607080", "90A0B0C0", "D0E0F001", "02030405")


def load_trace(source):
    header, body = source.read_text(encoding="ascii").split("$enddefinitions $end", 1)
    scale = re.search(r"\$timescale\s+(\d+)\s*([munpf]?s)\s+\$end", header)
    if not scale:
        raise ValueError("VCD header has no timescale")
    units_ns = {"s": 1e9, "ms": 1e6, "us": 1000, "ns": 1, "ps": .001, "fs": .000001}
    factor = int(scale[1]) * units_ns[scale[2]]
    symbols = {m[2]: (m[3], int(m[1])) for m in re.finditer(
        r"\$var\s+\w+\s+(\d+)\s+(\S+)\s+(\S+)", header
    )}
    widths = dict(symbols.values())
    groups = {}
    t = 0
    for line in body.splitlines():
        line = line.strip()
        if line.startswith("#"):
            t = int(line[1:])
        elif line and line[0].lower() in "b01xz":
            if line[0].lower() == "b":
                bits, ident = line[1:].split()
            else:
                bits, ident = line[0], line[1:]
            if ident in symbols:
                groups.setdefault(t, {})[symbols[ident][0]] = bits.lower()

    events = {name: [] for name in widths}
    handshakes = {name: [] for name in TRANSACTIONS}
    pre = {}
    for tick, changes in sorted(groups.items()):
        t_ns = tick * factor
        if changes.get("ap_clk") == "1" and pre.get("ap_clk") == "0":
            for name, (prefix, fields) in TRANSACTIONS.items():
                if pre.get(prefix + "VALID") == pre.get(prefix + "READY") == "1":
                    payload = {field: pre[prefix + field] for field in fields}
                    handshakes[name].append((t_ns, payload))
        for name, value in changes.items():
            if pre.get(name) != value:
                events[name].append((t_ns, value))
        pre.update(changes)
    return widths, events, handshakes


def hex_label(bits, width):
    if not bits or re.search(r"[^01]", bits):
        return "X"
    return f"{int(bits, 2):0{(width + 3) // 4}X}"


def intervals(events, lo, hi):
    times = [t for t, _ in events]
    index = bisect_right(times, lo)
    prev = events[index - 1][1] if index else "x"
    start = lo
    for t, v in events[index:]:
        if t >= hi:
            break
        yield start, t, prev
        start, prev = t, v
    yield start, hi, prev


def svg(path, title, subtitle, rows, roll, highlights, caption, lo=110, hi=335,
        tick_labels=None, value_labels=None):
    widths, events, _ = roll
    left, right, width = 175, 1160, 1185
    top, dy = 100, 30
    bottom = top + dy * len(rows)
    height = bottom + 58

    def x(t):
        return left + (t - lo) * (right - left) / (hi - lo)

    def label(s, x0, y0, size=13, color="#cbd5e1", extra=""):
        return f'<text x="{x0:.1f}" y="{y0:.1f}" fill="{color}" font-size="{size}" {extra}>{escape(s)}</text>'

    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}"'
         f' role="img" aria-label="{escape(title)}">',
         f'<rect width="{width}" height="{height}" rx="12" fill="#101827"/>',
         '<g font-family="ui-monospace, Consolas, monospace">',
         label(title, 24, 31, 21, "#f8fafc", 'font-weight="700"'),
         label(subtitle, 24, 55, 13, "#94a3b8")]

    if tick_labels is None:
        tick_labels = {t: str(t) if t % 20 == 0 else ""
                       for t in range((lo + 9) // 10 * 10, hi + 1, 10)}
    for t, tick_label in tick_labels.items():
        xs = x(t)
        p.append(f'<line x1="{xs:.1f}" y1="{top-19}" x2="{xs:.1f}" y2="{bottom}"'
                 ' stroke="#26354d"/>')
        if tick_label:
            p.append(label(tick_label, xs, top-25, 11, "#94a3b8", 'text-anchor="middle"'))

    for name, records, color in highlights:
        for t, _ in records:
            if not lo <= t <= hi:
                continue
            xs = x(t)
            p.append(f'<line x1="{xs:.2f}" y1="{top-13}" x2="{xs:.2f}" y2="{bottom}"'
                     f' stroke="{color}" opacity=".32" stroke-dasharray="4 4"/>')

    value_labels = value_labels or {}
    for idx, (name, short, color) in enumerate(rows):
        y = top + idx * dy + 15
        p.append(label(short, 24, y+4, 13, color))
        segments = list(intervals(events[name], lo, hi))
        prev = None
        for a, b, v in segments:
            xa, xb = x(a), x(b)
            if widths[name] == 1:
                yy = {"1": y-8, "0": y+7}.get(v, y)
                if prev is not None:
                    p.append(f'<line x1="{xa:.1f}" y1="{prev}" x2="{xa:.1f}" y2="{yy}"'
                             f' stroke="{color}" stroke-width="1.35"/>')
                p.append(f'<line x1="{xa:.1f}" y1="{yy}" x2="{xb:.1f}" y2="{yy}"'
                         f' stroke="{color}" stroke-width="1.35"/>')
                prev = yy
            else:
                txt = value_labels.get(name, {}).get(v, hex_label(v, widths[name]))
                p.append(f'<rect x="{xa:.1f}" y="{y-8}" width="{max(0,xb-xa):.1f}"'
                         f' height="16" rx="2" stroke="{color}" fill="#18243a"/>')
                if xb-xa > len(txt) * 6.9 + 5:
                    p.append(label(txt, (xa+xb)/2, y+4, 11, color, 'text-anchor="middle"'))

    p.append(label(caption, 24, bottom+30, 13, "#a5b4fc"))
    p.extend(["</g>", "</svg>"])
    with path.open("w", encoding="utf-8", newline="\n") as output:
        output.write("\n".join(p) + "\n")


def main(source, destination):
    destination.mkdir(parents=True, exist_ok=True)
    roll = load_trace(source)
    widths, signal_events, all_h = roll
    first_done = next(t for t, value in signal_events["ap_done"] if value == "1")
    h = {name: [(t, payload) for t, payload in events if t <= first_done]
         for name, events in all_h.items()}
    words = [hex_label(p["DATA"], 32) for _, p in h["Stream"]]
    writes = [hex_label(p["DATA"], 32) for _, p in h["Write data"]]
    if words != list(INPUTS) or writes != list(INPUTS):
        raise SystemExit(f"Unexpected capture: stream={words} write={writes}")
    if not h["Address"] or not h["Response"] or any(
        int(p["RESP"], 2) != 0 for _, p in h["Response"]
    ):
        raise SystemExit("Missing address/write response or non-OKAY response")
    if [int(p["LEN"], 2) for _, p in h["Address"]] != [4]:
        raise SystemExit("Expected one five-beat write burst")
    if [int(p["LAST"], 2) for _, p in h["Write data"]] != [0, 0, 0, 0, 1]:
        raise SystemExit("Missing final WLAST")

    white, cyan, green, amber, purple = "#94a3b8", "#67e8f9", "#86efac", "#fcd34d", "#c4b5fd"
    # Illustrate the optional packet boundary on the captured fifth data beat.
    last_start, last_end = (time for time, _ in h["Stream"][-2:])
    stream_roll = (
        {**widths, "tlast_example": 1},
        {**signal_events, "tlast_example": [(0, "0"), (last_start, "1"), (last_end, "0")]},
        all_h,
    )
    common = [("ap_clk", "ap_clk", white)]
    stream = [
        ("src_V_TVALID", "TVALID", cyan), ("src_V_TREADY", "TREADY", cyan),
        ("src_V_TDATA", "TDATA (hex)", cyan),
        ("tlast_example", "TLAST (example)", amber),
    ]
    write = [
        ("m_axi_gmem_AWVALID", "AWVALID", green), ("m_axi_gmem_AWREADY", "AWREADY", green),
        ("m_axi_gmem_AWADDR", "AWADDR (hex)", green), ("m_axi_gmem_AWLEN", "AWLEN (hex)", green),
        ("m_axi_gmem_WVALID", "WVALID", amber), ("m_axi_gmem_WREADY", "WREADY", amber),
        ("m_axi_gmem_WDATA", "WDATA (hex)", amber), ("m_axi_gmem_WSTRB", "WSTRB (hex)", amber),
        ("m_axi_gmem_WLAST", "WLAST", amber), ("m_axi_gmem_BVALID", "BVALID", purple),
        ("m_axi_gmem_BREADY", "BREADY", purple), ("m_axi_gmem_BRESP", "BRESP (hex)", purple),
    ]
    stream_rows = common + stream
    stream_markers = [("Stream", h["Stream"], cyan)]
    stream_caption = "TLAST (example) is an illustrative overlay marking the fifth accepted beat."
    svg(destination / "hls-axis-input.svg", "Vivado HLS 2018.3 | AXI4-Stream input",
        "XSim C/RTL co-simulation. Time in ns. Dashed lines mark accepted input beats.",
        stream_rows, stream_roll, stream_markers, stream_caption)

    first_beat = h["Stream"][0][0]
    valid_start, ready_start = (
        max(t for t, value in signal_events[name] if t < first_beat and value == "1")
        for name in ("src_V_TVALID", "src_V_TREADY")
    )
    lo, hi = max(0, valid_start - 10), last_end + 5
    ticks = {lo, valid_start, ready_start, hi, *(t for t, _ in h["Stream"])}
    tick_labels = {t: f"{t:g}" for t in sorted(ticks) if lo <= t <= hi}
    # Mask TDATA before the first word and after the final handshake.
    zoom_events = {**stream_roll[1], "src_V_TDATA": [
        (t, value) for t, value in signal_events["src_V_TDATA"]
        if valid_start <= t < last_end
    ] + [(last_end, "x")]}
    svg(destination / "hls-axis-input-zoom.svg", "Vivado HLS 2018.3 | AXI4-Stream first transfer",
        "XSim C/RTL co-simulation. Time in ns. Dashed lines mark the five accepted beats.",
        stream_rows, (stream_roll[0], zoom_events, all_h), stream_markers, stream_caption,
        lo=lo, hi=hi, tick_labels=tick_labels)

    svg(destination / "hls-axi-write.svg", "Vivado HLS 2018.3 | AXI4 memory-mapped write",
        "The same XSim capture and time axis. Green: AW handshake; amber: W; purple: B.",
        common + write, roll, [(name, h[name], color) for name, color in
                               [("Address", green), ("Write data", amber), ("Response", purple)]],
        "The write data matches the five stream words; BRESP=0 (OKAY) on accepted responses.")
    for name, events in h.items():
        print(f"{name}: " + "; ".join(
            f"{t:g} ns " + ", ".join(f"{k}=0x{int(v, 2):X}" for k, v in payload.items())
            for t, payload in events
        ))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: python render_wave.py INPUT.vcd OUTPUT_DIR")
    main(Path(sys.argv[1]), Path(sys.argv[2]))
