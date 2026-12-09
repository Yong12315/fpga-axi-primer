"""Render two AXI4-Lite teaching panels directly from an XSim VCD."""

import argparse
from bisect import bisect_left, bisect_right
from dataclasses import dataclass, field
from html import escape
from pathlib import Path
import re


@dataclass
class Wave:
    width: int
    times: list = field(default_factory=list)
    values: list = field(default_factory=list)

    def at(self, time, before=False):
        seek = bisect_left if before else bisect_right
        idx = seek(self.times, time) - 1
        return self.values[idx] if idx >= 0 else "x"

    def set(self, time, value):
        if self.times and self.times[-1] == time:
            self.values[-1] = value
        elif not self.values or self.values[-1] != value:
            self.times.append(time)
            self.values.append(value)


def read_vcd(path):
    raw = path.read_text(encoding="ascii")
    scale = re.search(r"\$timescale\s+(\d+)\s*(fs|ps|ns|us|ms|s)\s*\$end", raw)
    if scale is None:
        raise ValueError("missing or unsupported VCD timescale")
    factor = int(scale[1]) * {"fs": 1e-6, "ps": 1e-3, "ns": 1, "us": 1e3,
                              "ms": 1e6, "s": 1e9}[scale[2]]
    header, samples = raw.split("$enddefinitions", 1)
    by_code, by_name = {}, {}
    for width, code, name in re.findall(r"\$var\s+\S+\s+(\d+)\s+(\S+)\s+(\S+)", header):
        wave = Wave(int(width))
        by_code[code] = wave
        by_name[name] = wave
    time = 0
    for line in samples.splitlines():
        line = line.strip()
        if not line:
            continue
        if line[0] == "#":
            time = int(line[1:]) * factor
        elif line[0] in "01xXzZ":
            by_code[line[1:]].set(time, line[0].lower())
        elif line[0] in "bB":
            value, code = line[1:].split()
            by_code[code].set(time, value.lower())
    return by_name


def handshake(waves, channel):
    clock = waves["aclk"]
    # VCD at the sampling timestamp can already contain state updated by the
    # clock edge. A handshake uses the inputs immediately before that edge.
    return [
        t for t, value in zip(clock.times, clock.values)
        if value == "1" and waves[channel + "valid"].at(t, before=True) == "1"
        and waves[channel + "ready"].at(t, before=True) == "1"
    ]


def number(waves, signal, time):
    return int(waves[signal].at(time, before=True), 2)


def svg_panel(destination, waves, title, subtitle, lanes, start, end, markers,
              shaded, takeaway):
    width, left, right = 1100, 132, 1070
    top, row = 132, 35
    bottom = top + len(lanes) * row
    height = bottom + 92
    ink, muted, line = "#17283c", "#4d6074", "#e0e7ef"
    colors = {"aw": "#9a520f", "w": "#087c73", "b": "#6945a8",
              "ar": "#9a520f", "r": "#087c73", "aclk": "#536779"}

    def x(t):
        return left + (t - start) * (right - left) / (end - start)

    def text(x0, y, value, *, fill=ink, size=12, weight=400, anchor="start",
             monospace=False):
        font = "ui-monospace, monospace" if monospace else "system-ui, sans-serif"
        return (f'<text x="{x0:.1f}" y="{y:.1f}" fill="{fill}" font-family="{font}" '
                f'font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">'
                f'{escape(str(value))}</text>')

    def rect(x0, y, w, h, fill, radius=0):
        return (f'<rect x="{x0:.1f}" y="{y:.1f}" width="{w:.1f}" '
                f'height="{h:.1f}" fill="{fill}" rx="{radius}"/>')

    def vline(x0, y0, y1, color, dash=None):
        suffix = f' stroke-dasharray="{dash}"' if dash else ""
        return (f'<line x1="{x0:.1f}" x2="{x0:.1f}" y1="{y0}" y2="{y1}" '
                f'stroke="{color}"{suffix}/>')

    e = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
         f'role="img" aria-label="{escape(title)}">',
         rect(0, 0, width, height, "#f2f6fa", 15),
         rect(14, 14, width - 28, height - 28, "#ffffff", 12),
         text(29, 39, "FPGA / AXI4-LITE", fill=muted, size=11, weight=700),
         text(29, 66, title, size=24, weight=700),
         text(29, 88, subtitle, fill=muted, size=13),
         text(1070, 39, "VIVADO XSIM 2018.3", fill=muted, size=11,
              weight=700, anchor="end", monospace=True)]

    for index in range(len(lanes)):
        if index % 2 == 0:
            e.append(rect(22, top + row * index, right - 22, row, "#f8fafc"))
    for t in range(start, end + 1, 10):
        e.append(vline(x(t), top, bottom, line))
        e.append(text(x(t), bottom + 18, t, fill=muted, anchor="middle",
                      size=11, monospace=True))
    e.append(text(right, bottom + 38, "Time / ns", fill=muted, anchor="end",
                  size=11))
    for t0, t1, label, channel in shaded:
        e.append(rect(x(t0), top, x(t1) - x(t0), bottom - top,
                      "#f0e9fa" if channel == "b" else "#e4f4ef", 2))
        e.append(text((x(t0) + x(t1)) / 2, bottom + 39, label,
                      fill=colors[channel], anchor="middle", size=11, weight=600))
    for t, label, channel in markers:
        color = colors[channel]
        e.extend([vline(x(t), 121, bottom, color, "4 4"),
                  rect(x(t) - 20, 105, 40, 17, color, 5),
                  text(x(t), 117, label, size=10, weight=700, fill="#fff",
                       anchor="middle", monospace=True)])

    for i, name in enumerate(lanes):
        y = top + row * i + row / 2
        wave = waves[name]
        channel = "aclk" if name == "aclk" else name[:2] if name.startswith(("aw", "ar")) else name[0]
        color = colors[channel]
        e.append(text(30, y + 4, name.upper(), fill=color, size=12, weight=700,
                      monospace=True))
        changes = [start] + [t for t in wave.times if start < t < end] + [end]
        if wave.width == 1:
            levels = {"0": y + 8, "1": y - 8}
            path = f'M{x(start):.1f} {levels.get(wave.at(start), y):.1f}'
            for a, b in zip(changes, changes[1:]):
                path += (f' V{levels.get(wave.at(a), y):.1f}'
                         f' H{x(b):.1f}')
            e.append(f'<path d="{path}" fill="none" stroke="{color}" '
                     'stroke-width="2" stroke-linejoin="round"/>')
        else:
            for a, b in zip(changes, changes[1:]):
                xa, xb = x(a), x(b)
                h = 9
                wedge = min((xb - xa) / 3, 5)
                points = f"{xa:.1f},{y:.1f} {xa+wedge:.1f},{y-h:.1f} {xb-wedge:.1f},{y-h:.1f} "
                points += f"{xb:.1f},{y:.1f} {xb-wedge:.1f},{y+h:.1f} {xa+wedge:.1f},{y+h:.1f}"
                e.append(f'<polygon points="{points}" fill="#ffffff" stroke="{color}" stroke-width="1.3"/>')
                v = wave.at(a)
                if any(c in v for c in "xz"):
                    label = "X"
                elif name == "wstrb":
                    label = f"{int(v, 2):04b}"
                elif name in ("bresp", "rresp"):
                    label = {"0": "OKAY", "10": "SLVERR", "11": "DECERR"}.get(
                        format(int(v, 2), "b"), v)
                else:
                    label = f"0x{int(v, 2):0{(wave.width + 3) // 4}X}"
                if xb - xa > len(label) * 7 + 12:
                    e.append(text((xa + xb) / 2, y + 4, label, fill=color,
                                  size=11, weight=600, anchor="middle", monospace=True))

    e.extend([text(30, height - 24, takeaway, size=12, weight=600),
              '</svg>'])
    destination.write_text("\n".join(e) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vcd", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    w = read_vcd(args.vcd)
    args.output.mkdir(parents=True, exist_ok=True)
    events = {c: handshake(w, c) for c in ("aw", "w", "b", "ar", "r")}
    aw0, w0, b0 = (events[c][0] for c in ("aw", "w", "b"))
    assert aw0 < w0 < b0
    assert number(w, "wdata", w0) == 0x11223344 and number(w, "wstrb", w0) == 15
    assert number(w, "bresp", b0) == 0
    bv0 = next(t for t, v in zip(w["bvalid"].times, w["bvalid"].values)
               if w0 < t < b0 and v == "1")
    rdy0 = next(t for t, v in zip(w["bready"].times, w["bready"].values)
                if bv0 < t < b0 and v == "1")
    svg_panel(args.output / "rtl-axi-lite-write.svg", w,
              "Write: address first, data later",
              "One transaction / sampled at rising ACLK edges",
              ["aclk", "awvalid", "awready", "awaddr", "wvalid", "wready",
               "wdata", "wstrb", "bvalid", "bready", "bresp"],
              int(aw0) - 15, int(b0) + 15,
              [(aw0, "AW", "aw"), (w0, "W", "w"), (b0, "B", "b")],
              [(bv0, rdy0, "BVALID held while BREADY = 0", "b")],
              "AW captures address only. W completes the write payload. B transfers only when BVALID and BREADY are high at a rising edge.")

    w1 = next(t for t in events["w"] if number(w, "wstrb", t) == 5)
    aw1 = next(t for t in events["aw"] if t > w1)
    b1 = next(t for t in events["b"] if t > aw1)
    ar1 = next(t for t in events["ar"] if t > b1)
    r1 = next(t for t in events["r"] if t > ar1)
    assert number(w, "wdata", w1) == 0x00AA0055
    assert number(w, "rdata", r1) == 0x11AA3355 and number(w, "rresp", r1) == 0
    rr1 = next(t for t, v in zip(w["rready"].times, w["rready"].values)
               if ar1 < t < r1 and v == "1")
    svg_panel(args.output / "rtl-axi-lite-readback.svg", w,
              "Partial write and readback",
              "W arrives before AW; read data holds under backpressure",
              ["aclk", "wvalid", "wready", "wdata", "wstrb", "awvalid",
               "awready", "bvalid", "bready", "arvalid", "arready", "rvalid",
               "rready", "rdata", "rresp"],
              int(w1) - 15, int(r1) + 15,
              [(w1, "W", "w"), (aw1, "AW", "aw"), (b1, "B", "b"),
               (ar1, "AR", "ar"), (r1, "R", "r")],
              [(ar1, rr1, "RVALID held while RREADY = 0", "r")],
              "WSTRB 0101 updates byte lanes 0 and 2: 0x11223344 becomes 0x11AA3355.")
    print(f"PASS: AW={aw0:g}, W={w0:g}, B={b0:g}; W={w1:g}, AW={aw1:g}, "
          f"B={b1:g}, AR={ar1:g}, R={r1:g} ns; readback=0x11AA3355")


if __name__ == "__main__":
    main()
