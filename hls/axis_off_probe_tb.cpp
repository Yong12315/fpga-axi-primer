#include <hls_stream.h>
#include <cstdio>

void axis_off_probe(hls::stream<unsigned int>& src, unsigned int* dst, unsigned int n);

int main() {
    const unsigned count = 5;
    const unsigned sentinel = 0xDEADBEEF;
    const unsigned input[count] = {
        0x10203040, 0x50607080, 0x90A0B0C0, 0xD0E0F001, 0x02030405
    };
    hls::stream<unsigned int> source;
    unsigned dst[16];
    for (unsigned i = 0; i < 16; ++i) dst[i] = sentinel;
    for (unsigned i = 0; i < count; ++i) source.write(input[i]);

    axis_off_probe(source, dst, count);

    for (unsigned i = 0; i < 16; ++i) {
        const unsigned expected = i < count ? input[i] : sentinel;
        if (dst[i] != expected) {
            std::printf("FAIL: dst[%u]=%08x expected %08x\n", i, dst[i], expected);
            return 1;
        }
    }
    if (!source.empty()) {
        std::printf("FAIL: source was not drained\n");
        return 1;
    }
    std::printf("PASS: %u 32-bit words copied and remaining memory unchanged\n", count);
    return 0;
}
