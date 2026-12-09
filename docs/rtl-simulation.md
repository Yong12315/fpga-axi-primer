# 看着波形跑一遍 AMD 官方 AXI4-Lite 模板

CPU 已经把写地址放上去了，外设是不是马上就收下了？不妨先看 AW，再看 W。下面这张图来自 **Vivado XSim 2018.3** 对 Vivado 自动生成外设的仿真，按实际 VCD 绘出，不是手画的示意图。

![Vivado 自动生成的 AXI4-Lite 外设：AWVALID 先出现，AW/W 随后同拍握手](waves/amd-axi-lite-write.svg)

| 时间 | 波形里发生了什么 |
| --- | --- |
| 130 ns | testbench 先拉高 `AWVALID`。外设这时还没拉高 `AWREADY`，所以地址还没交接。 |
| 160 ns | `WVALID` 拉高，写数据 `0x11223344` 已经摆好。 |
| 175 ns | AW 与 W 在同一个时钟上升沿握手。这时地址和数据才都被接收。 |
| 225 ns | `BVALID` 等到 `BREADY`，写响应完成交接；响应码为 `OKAY`。 |

这里的关键不是背下「175 ns」，而是分清 **VALID 亮了** 和 **VALID、READY 同时为高的上升沿**。这版模板会等地址和数据都来了再接收。别把它的接收策略当成 AXI4-Lite 规定发送端必须同拍发地址和数据。

## 只想改两个字节，怎么写？

寄存器里已经是 `0x11223344`。第二次写入 `0x00AA0055`，只打开 `WSTRB = 0101`，意思是改字节 0、2，留下字节 1、3。testbench 最后读回 **`0x11AA3355`**，也检查了 `RREADY` 没起来时，读数据和响应不会提前消失。

[打开可复现的 Vivado 工程](vivado-project.md) · [原始 XSim VCD](waves/amd-axi-lite.vcd)。每个时间点都来自本次实验，不是协议固定延迟。
