# 1. 看懂 VALID / READY

抓波形先找采样边沿。**在时钟上升沿，只有 VALID 和 READY 同为 1，才传走一拍（beat）。** 按通道分别判断，不要把地址握手算成数据握手。

- 源端有数据就可以拉高 VALID，不能等 READY 才拉高。
- VALID 已置位而 READY 为 0 时，源端继续保持 VALID，同时保持该拍的 payload（例如数据、地址或 TLAST）不变，直到握手。
- READY 低是背压，不代表丢包；连续多个边沿都满足两个条件时，可以每拍传一笔，VALID 无须在中间拉低。
- 跨时钟域不能直接把 VALID、READY 和数据各自拉过去。用合适的 AXI 时钟转换器或异步 FIFO。

| 上升沿 | VALID | READY | DATA | TLAST | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 1 | 0 | A | 0 | A 等待 |
| 1 | 1 | 1 | A | 0 | A 成交 |
| 2 | 1 | 0 | B | 1 | B 等待，包还没结束 |
| 3 | 1 | 1 | B | 1 | B 成交，包结束 |

**练习：**如果源端在边沿 2 后改成 C，会怎么样？接收端没接到 B，就会把 C 当成上一拍仍在等的数据。这不是合理的重试，而是发送端违反了保持规则。

## 对照官方握手原图

![AMD 官方 Vivado 教程原图：Versal NoC 的 AXI4 写入和读取 ILA 抓波](waves/amd/axi4-noc-ila.png)

*原图：[AMD Vivado Design Tutorials · Hardware Validation](https://github.com/Xilinx/Vivado-Design-Tutorials/blob/05cc232eecf1c607ef52813ff354b6d0e9770d7f/Versal/Memory_and_NoC/NoC_Design_Flows/RTL/Foundational/README.md#5-hardware-validation)，© Advanced Micro Devices, Inc.，按 [MIT 许可](waves/amd/LICENSE.txt) 原样转载。点击图片可放大。*

先找黄标 **2,048** 附近的 `wvalid` 和最上方的 `wready`：图中 `wready` 已为高，`wvalid` 随后拉高。两者在同一个时钟上升沿都为高时，`wdata` 才交接一拍。这是 **AXI4 Memory-Mapped 的 W 写数据通道**；图里还有独立的 `awvalid`，不要拿它和 `wready` 配对。

## 用实测波形核对握手

![本仓库 Vivado XSim 原始截图：AXI4-Stream 到 AXI4 Memory-Mapped 的联合仿真](waves/hls-xsim-waveform.png)

上图是本仓库 [Vivado HLS / XSim 联合仿真](hls-simulation.md) 的原始抓图。与上面的 `WVALID/WREADY` 同理，这里只配对输入端的 `TVALID/TREADY`，不要拿下方写内存通道的信号来配。

看[聚焦输入的放大波形](waves/hls-axis-input.svg)：**140 ns 左右已有 `TVALID`，但第一次实际交接在 155 ns**，即两条信号同时为高时的第一个时钟上升沿。两张图刚好展示了不同的先后顺序：官方抓波里 READY 先就绪，本仓库的例子里 VALID 先到；判断成交的规则一样。

官方手册可用于进一步对照，不影响在本页读图：

- [AMD PG109 · Basic Handshake（图 1）](https://docs.amd.com/r/en-US/pg109-xfft/Basic-Handshake)：AXI4-Stream 握手示意。
- [Arm IHI 0051B · 图 2-1](https://documentation-service.arm.com/static/64819f1516f0f201aa6b963c#page=18)和[图 2-2、2-3](https://documentation-service.arm.com/static/64819f1516f0f201aa6b963c#page=19)：VALID 先到、READY 先到、同拍到。
- [Arm IHI 0022E · 图 A3-2](https://documentation-service.arm.com/static/6425706579edab6d64fb6f54#page=39)：通用 AXI 通道的握手。

这次实测接口按固定长度搬运，没有 TLAST。上面的末拍练习是启用 TLAST 时的另一种用法。

接着看：[AXI4-Lite 寄存器读写](02-axi4-lite.md) · [XSim 实测读写波形](rtl-simulation.md)。
