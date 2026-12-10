# 3. 一段数据怎么从 DDR 来，又怎么回去？

想象 DDR 里有四个采样值。读 DDR 的模块得知道它们从哪个地址起；做滤波的模块只想按顺序收到四个数；写回 DDR 时又得告诉硬件写去哪里。**有地址的一侧用 Memory-Mapped，没有地址的一侧用 Stream，搬运模块负责接起两边。**

## AXI4 Memory-Mapped

如果你要从 `0x1000` 开始读四个 32 位数，没有必要挨个报地址。一次递增突发（INCR）可以报起点和长度，后面依次读到 `0x1000`、`0x1004`、`0x1008`、`0x100C`，最后一个数带 `RLAST = 1`。读写还是走 AW/W/B 和 AR/R 这五条通道，只是一次地址请求可以对应好几拍数据。

> 看总线参数时再记这两个数：这次 `ARLEN = 3`，因为拍数是 `AxLEN + 1`；`ARSIZE = 2`，因为每拍是 `2^AxSIZE` 字节。写突发用 `WLAST` 标记最后一拍。一个突发不能跨 4 KiB 地址边界，实际硬件也可能因为对齐或自身限制把一段数据拆开。

## AXI4-Stream

到了滤波模块这边，四个数不用再带着 DDR 地址。数据从 `TDATA` 进来，每次 `TVALID/TREADY` 握手就接一拍。接口带 `TLAST` 时，可以用它标记包尾。`TKEEP` 用来指明这拍中哪些字节随流传输。

如果一个包太长，得拆成两次内存突发，两次突发各有自己的末拍，流上的包却只有一个包尾。**RLAST/WLAST 管的是内存突发，TLAST 管的是流里的包。**

处理模块和 DMA 之间可以插入 AXI4-Stream FIFO 来吸收短时停顿。FIFO 负责缓存数据和已启用的边带信号，AXI4-Stream 负责定义 FIFO 两端如何握手。下游暂停接收时，FIFO 先缓存数据，空间不足时再通过输入端的 `TREADY` 向上游施加背压。需要跨时钟域时，可选用支持异步时钟的 FIFO。

## 两个搬运方向

- **MM2S（内存 → 流）。** 配起始地址和长度，DMA 发起 AXI4 读，再把数据按顺序送到流端。按一条命令发送一个包时，DMA 在最后一拍带上 `TLAST`。仓库用 Python 模型演示这一路。[MM2S 教学模型](../examples/axi_dataflow.py)
- **S2MM（流 → 内存）。** 配目的地址和长度或缓冲容量。DMA 接收流数据，分批发起 AXI4 写并处理写响应，最后按具体 IP 的规则报告完成。末拍可能只携带部分字节，接线时要核对 IP 对 `TKEEP` 和地址对齐的要求。仓库用 HLS 演示定长流输入写内存。[HLS 源码](../hls/axis_off_probe.cpp) · [联合仿真](hls-simulation.md)

| 实现 | 长度的含义 | 如何确定数据结束 |
| --- | --- | --- |
| 仓库的定长 HLS 写入 | `n` 是 32 位字的个数 | 收到 `n` 个字后结束流读取，任务完成看 `ap_done` |
| AMD AXI DMA Simple MM2S | `MM2S_LENGTH` 是发送的字节数 | DMA 在送出的包尾标记 `TLAST` |
| AMD AXI DMA Simple S2MM（非 Micro） | `S2MM_LENGTH` 是接收缓冲区的字节容量，须覆盖预期的最大包。完成后可读回实际写入字节数 | 输入 `TLAST` 标记包尾，DMA 的完成和错误状态另看 `S2MM_DMASR` |

包尾握手表示最后一拍流数据已被接收。判断数据是否已写入并可供软件使用，还要按具体 DMA 的定义检查完成和错误状态。[AMD PG021 · Direct Register Mode](https://docs.amd.com/r/en-US/pg021_axi_dma/Direct-Register-Mode-Simple-DMA) · [S2MM_LENGTH 寄存器](https://docs.amd.com/r/en-US/pg021_axi_dma/S2MM_LENGTH-S2MM-DMA-Buffer-Length-Register-Offset-58h)

## 看懂 HLS 里容易认错的 `axis off`

在仓库的 HLS 示例中，`axis` 端接收 32 位数据，`m_axi` 端写入内存。输入接口只包含 `TDATA`、`TVALID` 和 `TREADY`，长度由参数 `n` 指定。

在 Vivado HLS 2018.3 的写法中，`axis` 选择接口协议，`off` 关闭接口信号的寄存选项。确认接口类型和可选边带时，直接查看综合后的 RTL 端口。[动手验证 `axis off`](04-labs.md#验证旧版-hls-的-axis-off)

## 上板前先写下这四项

1. **长度单位。** 写明软件、寄存器和 HLS 循环用字节还是数据元素。四个 32 位字等于 16 字节。
2. **包边界：**有无 TLAST？长度与包尾谁决定结束？末拍 TKEEP 如何处理？用实际 IP 文档确认。
3. **完成：**开始、空闲和完成不是同一件事；明确哪一个状态或中断代表数据已可用，同时检查错误响应。
4. **缓存：**CPU 与不具备硬件一致性的 DMA 共用缓冲时，按平台 DMA API 管理缓冲所有权和缓存；常见做法是提交前将发送数据清到可见位置，DMA 完成后先同步接收缓冲再由 CPU 读。地址/长度对齐、缓存行和实际传输字节分别核对。

厂商对照：[AMD AXI DMA Direct Register Mode](https://docs.amd.com/r/en-US/pg021_axi_dma/Direct-Register-Mode-Simple-DMA) · [AMD HLS：axis 与 register_mode=off](https://docs.amd.com/r/en-US/ug1399-vitis-hls/Interface?contentId=tc0LTIfzuY829c4Q9U5mBg)。通用握手看 [第 1 章](01-handshake.md)，练习看 [第 4 章](04-labs.md)。
