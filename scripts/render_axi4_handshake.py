"""Draw the chapter 1 timing examples with python -m scripts.render_axi4_handshake."""

from pathlib import Path

from hls.render_wave import svg
from .axi_wave_plot import Wave, handshake


def wave(width, initial, *changes):
    trace = Wave(width)
    # Place signal changes shortly after the indicated rising edge.
    transitions = [(0, initial)] + [(20 * edge + 4, value) for edge, value in changes]
    for time, value in transitions:
        trace.set(time, "x" if value is None else f"{value:0{width}b}")
    return trace


def draw(path, title, channels, last_edge, caption, value_labels):
    end = 20 * (last_edge + 1)
    clock = Wave(1)
    for time in range(0, end, 10):
        clock.set(time, "1" if time % 20 == 0 else "0")
    signals = {"aclk": clock}
    rows = [("aclk", "ACLK", "#94a3b8")]
    highlights = []
    for channel, color, lanes in channels:
        signals.update(lanes)
        rows.extend((name, name.upper(), color) for name in lanes)
        highlights.append((channel, [(time, {}) for time in handshake(signals, channel)], color))

    widths = {name: trace.width for name, trace in signals.items()}
    events = {name: list(zip(trace.times, trace.values)) for name, trace in signals.items()}
    tick_labels = {20 * edge: f"T{edge}" for edge in range(last_edge + 1)}
    svg(path, title, "Illustrative timing. Dashed lines mark channel handshakes.",
        rows, (widths, events, {}), highlights, caption, lo=0, hi=end,
        tick_labels=tick_labels, value_labels=value_labels)


def main():
    output = Path(__file__).resolve().parents[1] / "docs" / "waves"
    address, write, response, read = "#86efac", "#fcd34d", "#c4b5fd", "#67e8f9"
    start_address = {f"{0x1000:032b}": "A"}
    data = {f"{beat:032b}": f"D(A{beat})" for beat in range(4)}
    okay = {"00": "OKAY"}

    draw(output / "axi4-write-handshake.svg", "AXI4 Memory-Mapped | Four-beat write burst", (
        ("aw", address, {
            "awaddr": wave(32, None, (0, 0x1000), (2, None)),
            "awlen": wave(8, None, (0, 3), (2, None)),
            "awvalid": wave(1, 0, (0, 1), (2, 0)),
            "awready": wave(1, 0, (1, 1), (2, 0)),
        }),
        ("w", write, {
            "wdata": wave(32, None, (2, 0), (4, 1), (6, None), (7, 2), (8, 3), (9, None)),
            "wlast": wave(1, 0, (8, 1), (9, 0)),
            "wvalid": wave(1, 0, (2, 1), (6, 0), (7, 1), (9, 0)),
            "wready": wave(1, 0, (3, 1), (4, 0), (5, 1), (9, 0)),
        }),
        ("b", response, {
            "bresp": wave(2, None, (9, 0), (10, None)),
            "bvalid": wave(1, 0, (9, 1), (10, 0)),
            "bready": wave(1, 0, (2, 1), (10, 0)),
        }),
    ), 10, "AW at T2. W at T4, T6, T8 and T9 (WLAST). B at T10.",
        {"awaddr": start_address, "wdata": data, "bresp": okay})

    draw(output / "axi4-read-handshake.svg", "AXI4 Memory-Mapped | Four-beat read burst", (
        ("ar", address, {
            "araddr": wave(32, None, (0, 0x1000), (2, None)),
            "arlen": wave(8, None, (0, 3), (2, None)),
            "arvalid": wave(1, 0, (0, 1), (2, 0)),
            "arready": wave(1, 0, (1, 1), (2, 0)),
        }),
        ("r", read, {
            "rdata": wave(32, None, (5, 0), (6, None), (8, 1), (9, 2), (10, None), (12, 3), (13, None)),
            "rresp": wave(2, None, (5, 0), (6, None), (8, 0), (10, None), (12, 0), (13, None)),
            "rlast": wave(1, 0, (12, 1), (13, 0)),
            "rvalid": wave(1, 0, (5, 1), (6, 0), (8, 1), (10, 0), (12, 1), (13, 0)),
            "rready": wave(1, 0, (3, 1), (6, 0), (7, 1), (11, 0), (12, 1), (13, 0)),
        }),
    ), 13, "AR at T2. R at T6, T9, T10 and T13 (RLAST).",
        {"araddr": start_address, "rdata": data, "rresp": okay})


if __name__ == "__main__":
    main()
