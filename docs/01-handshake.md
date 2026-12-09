# 1. 看懂 VALID / READY

看 AXI 波形时，最常见的误会是：数据已经出现在总线上，是不是就传过去了？**还不一定。** 先找时钟上升沿，再看两根线：

- `VALID = 1`：发送方说「这笔数据已经准备好了」。
- `READY = 1`：接收方说「我现在接得住」。

**在同一个上升沿，两根线都是 1，才传一拍。** 一拍（beat）就是这次交接的一份数据。发送方有数据可发时，不用等 READY 才拉高 VALID；如果接收方没准备好，发送方就得把 VALID 和这一拍的数据都保持住。这种「后面暂时接不住，前面就等一下」叫**背压**。

下面跟着 A、B 两笔数据走四拍。这里用 `TLAST = 1` 表示「B 是包里的最后一笔」。

| 上升沿 | VALID | READY | DATA | TLAST | 结果 |
| --- | --- | --- | --- | --- | --- |
| 0 | 1 | 0 | A | 0 | A 等待 |
| 1 | 1 | 1 | A | 0 | A 成交 |
| 2 | 1 | 0 | B | 1 | B 等待，包还没结束 |
| 3 | 1 | 1 | B | 1 | B 成交，包结束 |

**试着数一下：**四个上升沿一共接了几笔？只有两笔。编号 1 的上升沿接到 A，编号 3 的才接到 B。编号 2 的上升沿虽然已经看到 B 和包尾标记，接收方还没接到它们；这时候发送方不能偷偷把 B 换成 C。

再多看一步：如果 VALID、READY 连续几拍都是 1，就可以每拍传一笔，VALID 不必拉低再拉高。不同通道要各数各的握手；如果跨时钟域，别直接把三组信号各自接过去，要用合适的 AXI 时钟转换器或异步 FIFO。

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
