"""Plot register transactions from the Vivado-generated peripheral's XSim VCD."""
import argparse
from pathlib import Path

from axi_wave_plot import handshake, number, read_vcd, svg_panel


def render_read(output, waves):
    expected = 0x11AA3355
    for ar, r in zip(handshake(waves, "ar"), handshake(waves, "r")):
        if number(waves, "rdata", r) == expected:
            break
    else:
        raise SystemExit(f"Expected a read returning 0x{expected:08X}")

    assert ar < r
    assert number(waves, "araddr", ar) == 0
    assert number(waves, "rresp", r) == 0
    rv = next(t for t, value in zip(waves["rvalid"].times, waves["rvalid"].values)
              if ar <= t < r and value == "1")
    assert waves["rready"].at(rv) == "0"
    rr = next(t for t, value in zip(waves["rready"].times, waves["rready"].values)
              if rv < t < r and value == "1")
    for signal, value in (("rvalid", 1), ("rdata", expected), ("rresp", 0)):
        wave = waves[signal]
        assert int(wave.at(rv), 2) == value
        assert all(int(v, 2) == value for t, v in zip(wave.times, wave.values) if rv < t < r)

    svg_panel(output, waves,
              "AMD-generated AXI4-Lite: register readback",
              "Vivado-generated DUT, repository testbench, measured XSim waveform",
              ["aclk", "arvalid", "arready", "araddr", "rvalid", "rready", "rdata", "rresp"],
              int(ar) - 25, int(r) + 15,
              [(ar, "AR", "ar"), (r, "R", "r")],
              [(rv, rr, "RVALID, RDATA and RRESP held while RREADY = 0", "r")],
              "The read returns 0x11AA3355 and OKAY when RVALID and RREADY handshake.")
    print(f"PASS: AR at {ar:g} ns; R at {r:g} ns, RDATA=0x{expected:08X}, RRESP=OKAY")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("vcd", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--read-output", type=Path, help="also plot the readback after the partial write")
    args = cli.parse_args()
    waves = read_vcd(args.vcd)
    waves["aclk"] = waves["clk"]
    aw, w, b = (handshake(waves, channel)[0] for channel in ("aw", "w", "b"))
    assert aw == w < b
    assert number(waves, "wdata", w) == 0x11223344
    assert number(waves, "wstrb", w) == 0b1111
    assert number(waves, "bresp", b) == 0
    bv = next(t for t, v in zip(waves["bvalid"].times, waves["bvalid"].values)
              if w <= t < b and v == "1")
    br = next(t for t, v in zip(waves["bready"].times, waves["bready"].values)
              if bv < t < b and v == "1")
    svg_panel(args.output, waves,
              "AMD-generated AXI4-Lite: one register write",
              "Vivado-generated DUT, repository testbench, measured XSim waveform",
              ["aclk", "awvalid", "awready", "wvalid", "wready",
               "wdata", "wstrb", "bvalid", "bready", "bresp"],
              int(aw) - 55, int(b) + 15,
              [(aw, "AW/W", "aw"), (b, "B", "b")],
              [(bv, br, "BVALID held while BREADY = 0", "b")],
              "AWVALID arrives first. The template accepts both AW and W together, then waits for BREADY.")
    print(f"PASS: AW and W at {w:g} ns; B at {b:g} ns")
    if args.read_output:
        render_read(args.read_output, waves)


if __name__ == "__main__":
    main()
