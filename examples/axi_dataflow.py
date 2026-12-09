"""Teaching model for an addressed byte buffer and a READY/VALID stream."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Beat:
    data: int
    keep: int
    last: bool


def mm2s(memory, offset, length, width=4):
    """Return little-endian stream beats for one packet."""
    if width <= 0 or length <= 0 or offset < 0 or offset + length > len(memory):
        raise ValueError("invalid source range or beat width")
    result = []
    for i in range(0, length, width):
        chunk = memory[offset + i:offset + min(i + width, length)]
        result.append(Beat(int.from_bytes(chunk, "little"),
                           (1 << len(chunk)) - 1, i + width >= length))
    return result


def handshakes(beats, ready_pattern):
    """Keep the pending beat unchanged until the ready trace accepts it."""
    trace, received = [], []
    for cycle, ready in enumerate(ready_pattern):
        if len(received) == len(beats):
            break
        beat = beats[len(received)]
        trace.append((cycle, bool(ready), beat))
        if ready:
            received.append(beat)
    if len(received) != len(beats):
        raise TimeoutError("ready trace ended with a pending beat")
    return trace, received


def s2mm(memory, offset, capacity, beats, width=4):
    """Validate one packet and write only its valid bytes."""
    if width <= 0 or capacity <= 0 or offset < 0 or offset + capacity > len(memory):
        raise ValueError("invalid destination range or beat width")
    if not beats:
        raise ValueError("missing packet")
    packet = bytearray()
    for i, beat in enumerate(beats):
        final = i == len(beats) - 1
        if beat.last != final:
            raise ValueError("missing or early TLAST")
        full = (1 << width) - 1
        if not 0 < beat.keep <= full or beat.keep & (beat.keep + 1):
            raise ValueError("demo expects contiguous low-order TKEEP")
        if not final and beat.keep != full:
            raise ValueError("demo allows short beats only at packet end")
        packet.extend(beat.data.to_bytes(width, "little")[:beat.keep.bit_count()])
    if len(packet) > capacity:
        raise ValueError("packet exceeds destination capacity")
    memory[offset:offset + len(packet)] = packet
    return len(packet)


def demo():
    source = bytes(range(24))
    target = bytearray([0xFF] * 24)
    beats = mm2s(source, 4, 6)
    trace, received = handshakes(beats, [False, True, False, False, True])
    print("cycle valid ready data       keep last")
    for cycle, ready, beat in trace:
        print(f"{cycle:5}     1     {int(ready)} 0x{beat.data:08X}"
              f" {beat.keep:04b}    {int(beat.last)}")
    written = s2mm(target, 12, 8, received)
    print(f"Wrote {written} bytes: {target[12:12 + written].hex(' ')}")


if __name__ == "__main__":
    demo()
