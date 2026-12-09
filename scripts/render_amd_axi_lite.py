"""Plot the first write from the Vivado-generated peripheral's XSim VCD."""
import argparse
from pathlib import Path

from axi_wave_plot import handshake, number, read_vcd, svg_panel


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("vcd", type=Path)
    cli.add_argument("output", type=Path)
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


if __name__ == "__main__":
    main()
