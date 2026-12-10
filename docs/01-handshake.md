# 1. AXI 握手与背压

在 FPGA 采集系统中，样本可以通过 AXI4-Stream 送入 DMA，再由 DMA 通过 AXI4 Memory-Mapped 写入 DDR。两段接口都用 `VALID` 和 `READY` 判断何时交接一拍。下面先看一路数据流，再看带地址和响应的读写事务。

## 1. AXI4-Stream 握手与背压

发送方用 `TVALID = 1` 表示 `TDATA` 上的数据有效，接收方用 `TREADY = 1` 表示可以接收。**只有两者在 `ACLK` 的同一个上升沿都为 1，才完成一拍（beat）的传输。**

发送方有数据可发时，不能等 `TREADY` 拉高才拉高 `TVALID`。当 `TVALID = 1`、`TREADY = 0` 时，接收方向发送方施加了**背压**。发送方要保持 `TVALID` 和这拍的有效数据，直到握手完成。

以连续发送 A、B 两个样本为例。

| 上升沿 | `TVALID` | `TREADY` | `TDATA` | 结果 |
| --- | --- | --- | --- | --- |
| 0 | 1 | 0 | A | A 等待 |
| 1 | 1 | 1 | A | 接收 A |
| 2 | 1 | 0 | B | B 等待 |
| 3 | 1 | 1 | B | 接收 B |

编号 1 和 3 的上升沿分别接收 A 和 B。编号 2 时接收方暂停接收，发送方因此把 B 保持到编号 3。如果 `TVALID` 和 `TREADY` 连续为高，每个上升沿都能接收一拍，`TVALID` 可以一直保持为高。

### 1.1 AXI4-Stream 仿真波形

![Vivado HLS / XSim 的首笔 AXI4-Stream 输入波形，显示五拍数据和 TLAST 示意](waves/hls-axis-input-zoom.svg)

上图来自 Vivado HLS 的 C/RTL 联合仿真，接口时钟为 `ap_clk`。140 ns 时，`TVALID` 拉高，首个 32 位数据 `0x10203040` 已经有效。**145 ns** 上升沿采样时，`TREADY` 仍为低，直到这个边沿之后才拉高。到 **155 ns** 的上升沿，`TVALID` 与 `TREADY` 首次同为高电平，接收方才收到首拍。图中的五条虚线对应 155、165、175、185 和 195 ns 的五次握手。

图中的 `TLAST (example)` 示意启用包尾标记时的时序。`TLAST` 随第五拍数据一起有效，并在 **195 ns** 的上升沿与数据一起被接收。实际仿真接口按长度参数 `n=5` 结束搬运。完整时间轴见 [Vivado HLS / XSim 联合仿真实验](hls-simulation.md)和 [XSim 原始截图](waves/hls-xsim-waveform.png)。

## 2. AXI4 Memory-Mapped 的五通道握手

以 DMA 访问 DDR 为例，DMA 是发起端，DDR 控制器是目标端。AXI4 分五条通道传输地址、数据和响应。每条通道的发送方驱动 `VALID`，接收方驱动 `READY`。表中的箭头表示地址、数据或响应的传输方向，`READY` 走反方向。

| 通道 | 握手信号 | 随拍信息方向 | 随拍信息举例 |
| --- | --- | --- | --- |
| AW 写地址 | `AWVALID` / `AWREADY` | 发起端 → 目标端 | 起始地址 `AWADDR`、突发长度字段 `AWLEN` |
| W 写数据 | `WVALID` / `WREADY` | 发起端 → 目标端 | 数据 `WDATA`、字节使能 `WSTRB`、末拍标记 `WLAST` |
| B 写响应 | `BVALID` / `BREADY` | 目标端 → 发起端 | 整个写突发的响应 `BRESP` |
| AR 读地址 | `ARVALID` / `ARREADY` | 发起端 → 目标端 | 起始地址 `ARADDR`、突发长度字段 `ARLEN` |
| R 读数据 | `RVALID` / `RREADY` | 目标端 → 发起端 | 数据 `RDATA`、本拍读响应 `RRESP`、末拍标记 `RLAST` |

**同一通道的 `VALID` 和 `READY` 在 `ACLK` 上升沿都为 1，这条通道就交接一拍。** 多条通道可以在同一上升沿各自完成握手。某条通道遇到 `VALID = 1`、`READY = 0`，它的发送方就保持 `VALID` 和随拍信息，直到这一拍完成握手。[Arm IHI 0022E · 握手规则](https://documentation-service.arm.com/static/6425706579edab6d64fb6f54#page=39)

下面是两个独立的四拍突发示例。`T0`、`T1` 等表示时钟上升沿的编号，彩色虚线标记实际完成握手的上升沿。`A` 是起始地址，`D(A0)` 到 `D(A3)` 是四个数据拍。时序依据 Arm 的读写示例重绘。[Arm IHI 0022C · 图 1-6 写突发](https://documentation-service.arm.com/static/64256e84314e245d086bc88f#page=21) · [图 1-4 读突发](https://documentation-service.arm.com/static/64256e84314e245d086bc88f#page=20)

### 2.1 写地址、写数据与写响应

![AXI4 四拍写时序示意图，分色标记 AW、W 和 B 的握手](waves/axi4-write-handshake.svg)

发起端通过 AW 给出起始地址 `A` 和长度字段 `AWLEN = 3`，请求写入四拍数据。

1. **T1 等待，T2 接收地址。** T1 时 `AWVALID = 1`、`AWREADY = 0`，发起端保持写地址和长度。T2 时两者同为高电平，AW 完成握手。
2. **T4 和 T6 接收前两拍。** T3、T5 时 `WVALID = 1`、`WREADY = 0`，目标端暂时接不下这一拍。发起端分别把 `D(A0)` 和 `D(A1)` 保持到 T4、T6 的握手。
3. **T8 和 T9 接收后两拍。** T7 时 `WREADY = 1`、`WVALID = 0`，发起端尚未提供下一拍。T8 接收 `D(A2)`，T9 接收带 `WLAST = 1` 的 `D(A3)`。
4. **T10 接收写响应。** 目标端在 T9 收到末拍后给出 `BVALID` 和 `BRESP = OKAY`。此时 `BREADY` 已经为高，整个突发的响应在 T10 交接。

AW 和 W 可以先后或同拍握手。发起端有地址或数据要发时，不能以 `AWREADY` 或 `WREADY` 作为拉高 `AWVALID` 或 `WVALID` 的前提。目标端要等对应的 AW 和带 `WLAST = 1` 的 W 末拍都完成握手，才可以拉高 `BVALID`。[Arm IHI 0022E · AXI4 写事务通道依赖](https://documentation-service.arm.com/static/6425706579edab6d64fb6f54#page=44)

### 2.2 读地址与读数据

![AXI4 四拍读时序示意图，分色标记 AR 和 R 的握手](waves/axi4-read-handshake.svg)

发起端通过 AR 给出起始地址 `A` 和长度字段 `ARLEN = 3`，请求读取四拍数据。

1. **T1 等待，T2 接收地址。** 发起端保持 `ARVALID`、读地址和长度，直到 T2 的 AR 握手。
2. **T6 接收首拍。** T4、T5 时发起端已经拉高 `RREADY`，目标端要等 `D(A0)` 准备好才拉高 `RVALID`。首拍在 T6 交接。
3. **T9 和 T10 连续接收两拍。** T8 时 `RREADY = 1`、`RVALID = 0`，还没有下一拍。随后两个上升沿都满足握手条件，分别交接 `D(A1)` 和 `D(A2)`。
4. **T13 接收末拍。** 目标端将 `RLAST = 1` 与 `D(A3)` 一起送出。发起端在 T13 同时接收数据、响应和末拍标记。

目标端在 AR 握手后才返回这笔事务的读数据。每拍都带自己的 `RRESP`，图中的四拍均为 `OKAY`。图中的数据间隔来自目标端暂时没有有效数据。如果某个上升沿 `RVALID = 1`、`RREADY = 0`，则是发起端施加背压，目标端需要保持 `RVALID` 和这一拍的 `RDATA`、`RRESP`、`RLAST`，直到握手。[Arm IHI 0022E · 读事务通道依赖](https://documentation-service.arm.com/static/6425706579edab6d64fb6f54#page=43) · [读写响应](https://documentation-service.arm.com/static/6425706579edab6d64fb6f54#page=57)

这些握手都在同一时钟域内判断。跨时钟域时，使用与接口匹配的 AXI 时钟转换器，或在 Stream 路径上使用异步 FIFO。

## 对照官方握手原图

![AMD 官方 Vivado 教程原图：Versal NoC 的 AXI4 写入和读取 ILA 抓波](waves/amd/axi4-noc-ila.png)

*原图：[AMD Vivado Design Tutorials · Hardware Validation](https://github.com/Xilinx/Vivado-Design-Tutorials/blob/05cc232eecf1c607ef52813ff354b6d0e9770d7f/Versal/Memory_and_NoC/NoC_Design_Flows/RTL/Foundational/README.md#5-hardware-validation)，© Advanced Micro Devices, Inc.，按 [MIT 许可](waves/amd/LICENSE.txt) 原样转载。点击图片可放大。*

黄标 **2,048** 附近，最上方的 `wready` 已经为高，`wvalid` 随后拉高。前面的 Stream 仿真是 `TVALID` 先有效，这里的 W 通道是 `wready` 先就绪。两种情况下，都在本通道的 `VALID` 和 `READY` 同为高电平的上升沿接收一拍。

图里也能配对 `bvalid/bready`、`arvalid/arready` 和 `rvalid/rready`，分别判断写响应、读地址和读数据的握手。`awvalid` 只显示写地址何时有效。要数 AW 握手，还需要采集 `awready`。

## 参考资料

- AXI4-Stream 握手示意。[AMD PG109 · Basic Handshake（图 1）](https://docs.amd.com/r/en-US/pg109-xfft/Basic-Handshake)
- `VALID` 先有效、`READY` 先就绪以及两者同拍的三种时序。[Arm IHI 0051B · 图 2-1](https://documentation-service.arm.com/static/64819f1516f0f201aa6b963c#page=18) · [图 2-2、2-3](https://documentation-service.arm.com/static/64819f1516f0f201aa6b963c#page=19)

接着看 [AXI4-Lite 寄存器读写](02-axi4-lite.md)、[XSim 实测读写波形](rtl-simulation.md)和 [AXI4 突发与搬运](03-mm-stream.md)。
