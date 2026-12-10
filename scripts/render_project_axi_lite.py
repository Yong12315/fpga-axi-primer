"""Render the engineering register example from an interface-only XSim VCD."""

import argparse
from pathlib import Path

from hls.render_wave import svg

from .axi_wave_plot import handshake, number, read_vcd


def panel(path, waves, title, groups, start, end, markers, caption):
    rows = [("aclk", "ACLK", "#94a3b8")]
    for color, names in groups:
        rows.extend((name, name.upper(), color) for name in names)
    widths = {name: waves[name].width for name, _, _ in rows}
    events = {name: list(zip(waves[name].times, waves[name].values)) for name in widths}
    ticks = {time: f"{time:g}" for time, value in events["aclk"]
             if value == "1" and start <= time <= end}
    strobes = {bits: f"{int(bits, 2):04b}" for bits in waves["wstrb"].values
               if set(bits) <= {"0", "1"}}
    responses = {"0": "OKAY", "00": "OKAY"}
    svg(path, title, "Vivado XSim 2018.3 VCD. Time in ns. Dashed lines mark handshakes.",
        rows, (widths, events, {}), markers, caption, lo=start, hi=end, tick_labels=ticks,
        value_labels={"wstrb": strobes, "bresp": responses, "rresp": responses})


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("vcd", type=Path)
    cli.add_argument("output", type=Path, help="directory for the write and read SVGs")
    args = cli.parse_args()
    waves = read_vcd(args.vcd)

    handshakes = [handshake(waves, channel) for channel in ("aw", "w", "b", "ar", "r")]
    if any(len(times) != 1 for times in handshakes):
        raise SystemExit("Expected a single handshake on each AXI4-Lite channel")
    aw, w, b, ar, r = (times[0] for times in handshakes)
    if not aw == w < b < ar < r:
        raise SystemExit("Expected one write followed by one read with the recorded handshake order")
    write_payload = tuple(number(waves, signal, time) for signal, time in (
        ("awaddr", aw), ("wdata", w), ("wstrb", w), ("bresp", b),
    ))
    read_address, read_data, read_response = (
        number(waves, signal, time) for signal, time in (("araddr", ar), ("rdata", r), ("rresp", r))
    )
    if write_payload != (0x04, 1, 1, 0) or (read_address, read_data, read_response) != (0x00, 0x20261231, 0):
        raise SystemExit("Capture does not match the engineering register example")

    args.output.mkdir(parents=True, exist_ok=True)
    address, write, response, read = "#86efac", "#fcd34d", "#c4b5fd", "#67e8f9"
    first_awvalid, first_arvalid = (
        next(time for time, value in zip(waves[name].times, waves[name].values) if value == "1")
        for name in ("awvalid", "arvalid")
    )
    panel(args.output / "project-axi-lite-write.svg", waves, "AXI4-Lite register write", (
        (address, ("awaddr", "awvalid", "awready")),
        (write, ("wdata", "wstrb", "wvalid", "wready")),
        (response, ("bresp", "bvalid", "bready")),
    ), first_awvalid - 10, b + 10, [("AW/W", [(w, {})], write), ("B", [(b, {})], response)],
          f"AW and W at {w:g} ns. B at {b:g} ns (OKAY).")

    panel(args.output / "project-axi-lite-read.svg", waves, "AXI4-Lite register read", (
        (address, ("araddr", "arvalid", "arready")),
        (read, ("rdata", "rresp", "rvalid", "rready")),
    ), first_arvalid - 10, r + 10, [("AR", [(ar, {})], address), ("R", [(r, {})], read)],
          f"AR at {ar:g} ns (0x{read_address:02X}). R at {r:g} ns (0x{read_data:08X}, OKAY).")

    print(f"PASS: AW/W at {w:g} ns; B at {b:g} ns; AR at {ar:g} ns; R at {r:g} ns, RDATA=0x{read_data:08X}")


if __name__ == "__main__":
    main()
