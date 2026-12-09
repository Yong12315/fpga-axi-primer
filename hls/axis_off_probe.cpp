#include <hls_stream.h>
void axis_off_probe(hls::stream<unsigned int>& src, unsigned int* dst, unsigned int n) {
#pragma HLS INTERFACE axis off port=src
#pragma HLS INTERFACE m_axi depth=16 port=dst offset=direct
    for (unsigned int i = 0; i < n; ++i) dst[i] = src.read();
}
