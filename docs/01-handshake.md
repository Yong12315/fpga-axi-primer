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

## 图解：三种顺序，都在同一个地方成交

![VALID 先到、READY 先到、两者同拍的采样图](waves/guide-handshake-order.svg)

绿色列才是一次传输。比如第一栏的第 1、2 个上升沿，VALID 已经是 1，但 READY 仍是 0，因此数据还留在源端。第二栏说明 READY 可以先高，并不代表已经收到数据。

## 图解：最后一拍遇到背压

![两拍数据的时序：末拍和 TLAST 在背压期间保持](waves/guide-stream-backpressure.svg)

先顺着 E2 和 E5 的虚线读信号，再回答：E3、E4 虽然 TLAST=1，为什么包还没结束？因为 TLAST 和数据属于同一拍，也必须等两信号同时为 1 的边沿。

这两张是本仓库原创教学图，使用独立的示例数据，不是手册截图，也不是实测波形。可以打开官方原图对照：

- [Arm IHI 0051B 图 2-1：TVALID 先到](https://documentation-service.arm.com/static/64819f1516f0f201aa6b963c#page=18)
- [Arm IHI 0051B 图 2-2、图 2-3：TREADY 先到、两者同拍](https://documentation-service.arm.com/static/64819f1516f0f201aa6b963c#page=19)
- [Arm IHI 0022E 图 A3-2：通用 AXI 通道的 VALID 先到](https://documentation-service.arm.com/static/6425706579edab6d64fb6f54#page=39)
- [AMD PG109 的 AXI4-Stream 握手图](https://docs.amd.com/r/en-US/pg109-xfft/Basic-Handshake)

接着看：[AXI4-Lite 寄存器读写](02-axi4-lite.md) · [本机 XSim 的真实波形](rtl-simulation.md) · [本机 HLS 的真实波形](hls-simulation.md)。
