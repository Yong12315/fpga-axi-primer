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

[![AMD PG109 图 1：AXI4-Stream 数据传输与 VALID/READY 握手](https://docs.amd.com/api/khub/maps/nITMTNocTnh68pN5wSEULw/resources/44~BlDOfYN0JlyZ7OHGOQQ-nITMTNocTnh68pN5wSEULw/content?v=c7236a1b16115d12)](https://docs.amd.com/r/en-US/pg109-xfft/Basic-Handshake)

*来源：AMD PG109，Basic Handshake，图 1。正文直接引用 AMD 官方站点托管的原图，未重绘。*

**先看 D1。** TVALID 拉高后，TREADY 还没拉高，D1、L1、U1 这组信息保持不变。沿红色虚线找到第一个 TVALID 和 TREADY 同为高的 ACLK 上升沿，那才是 D1 的交接点。后面两信号持续为高，D2、D3、D4 才能连续传输。

Arm 手册的三种时序仍可作为补充对照：

- **VALID 先到：**[Arm IHI 0051B 图 2-1（官方原图）](https://documentation-service.arm.com/static/64819f1516f0f201aa6b963c#page=18)。观察 TVALID 为高、TREADY 为低时，数据怎样保持到握手。
- **READY 先到、两者同拍：**[Arm IHI 0051B 图 2-2 和图 2-3（官方原图）](https://documentation-service.arm.com/static/64819f1516f0f201aa6b963c#page=19)。提前表示能接收，不等于已经接收。
- **通用 AXI 通道：**[Arm IHI 0022E 图 A3-2（官方原图）](https://documentation-service.arm.com/static/6425706579edab6d64fb6f54#page=39)。

## 在实测波形上找握手

![Vivado HLS / XSim 联合仿真的 AXI4-Stream 输入波形](waves/hls-axis-input.svg)

这张是 [Vivado HLS / XSim 联合仿真](hls-simulation.md) 实际捕获的波形。140 ns 已有首字和 TVALID，但两者同时为高的第一个采样边沿是 **155 ns**。先数图里的实际成交边沿，再对照官方图理解为什么不能只数 TVALID 为高的周期。

这次实测接口按固定长度搬运，没有 TLAST。上面的末拍练习是启用 TLAST 时的另一种用法。

接着看：[AXI4-Lite 寄存器读写](02-axi4-lite.md) · [XSim 实测读写波形](rtl-simulation.md)。
