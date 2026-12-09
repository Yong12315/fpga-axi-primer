import unittest

from examples.axi_dataflow import Beat, handshakes, mm2s, s2mm


class DataflowTests(unittest.TestCase):
    def test_backpressure_preserves_data_and_last(self):
        beats = mm2s(bytes(range(12)), 1, 6)
        trace, accepted = handshakes(beats, [False, True, False, False, True])
        self.assertEqual(accepted, beats)
        self.assertEqual([row[2] for row in trace], [beats[0]] * 2 + [beats[1]] * 3)
        self.assertEqual([b.last for b in accepted], [False, True])

    def test_partial_last_beat_preserves_sentinel_bytes(self):
        source = bytes(range(24))
        target = bytearray([0xFF] * 24)
        beats = mm2s(source, 4, 6)
        self.assertEqual([b.keep for b in beats], [0b1111, 0b0011])
        self.assertEqual(s2mm(target, 12, 8, beats), 6)
        self.assertEqual(target[12:18], source[4:10])
        self.assertEqual(target[:12], bytes([0xFF]) * 12)
        self.assertEqual(target[18:], bytes([0xFF]) * 6)

    def test_exact_width_transfer(self):
        beats = mm2s(b"abcd", 0, 4)
        self.assertEqual(beats, [Beat(0x64636261, 0b1111, True)])

    def test_zero_length_and_out_of_bounds(self):
        with self.assertRaises(ValueError):
            mm2s(b"abcd", 0, 0)
        with self.assertRaises(ValueError):
            mm2s(b"abcd", 2, 4)
        with self.assertRaises(ValueError):
            s2mm(bytearray(8), 7, 2, [Beat(0x1234, 3, True)])

    def test_bad_last_or_capacity_does_not_touch_memory(self):
        target = bytearray(8)
        for packet, capacity in [([Beat(0, 15, False)], 8),
                                 ([Beat(0, 15, True), Beat(0, 1, True)], 8),
                                 ([Beat(1, 15, True)], 1),
                                 ([Beat(1, 5, True)], 8)]:
            with self.assertRaises(ValueError):
                s2mm(target, 0, capacity, packet)
            self.assertEqual(target, bytearray(8))

    def test_stall_without_acceptance(self):
        with self.assertRaises(TimeoutError):
            handshakes([Beat(0, 1, True)], [False, False])


if __name__ == "__main__":
    unittest.main()
