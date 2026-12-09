# 3. 地址域与流域：转换的不是线名

## AXI4 Memory-Mapped

完整版 AXI4 也有 AW/W/B 和 AR/R 五条通道，但可在一次地址事务后搬多拍。对于常见的 INCR 突发，拍数是 `AxLEN + 1`，每拍传输大小是 `2^AxSIZE` 字节；`WLAST` / `RLAST` 标记总线突发最后一拍。一次突发不得跨 4 KiB 地址边界。

例：32 位全宽数据总线，读 4 个连续字，起始地址 0x1000。一个可能的选择是 ARLEN=3、ARSIZE=2、INCR，覆盖 0x1000、0x1004、0x1008、0x100C，最后一拍 RLAST=1。具体系统可以因对齐、边界或实现策略拆成多次突发。

## AXI4-Stream

信号以 T 开头：TDATA 是数据，TVALID/TREADY 控制每拍是否交付；启用 TLAST 时用它标记包尾；启用 TKEEP 时，用它标记有效字节。**流端没有内存地址**，一个包也可以跨多个 memory-mapped 突发，因此不能拿 RLAST 或 WLAST 自动当成整包 TLAST。

## 两个搬运方向

- **MM2S：内存 → 流。** 配起始地址与长度，桥向 AXI4 发起读，再把返回数据按顺序送到流端。在这里选择「一次命令、一个包」时，最后一个有效流拍带 TLAST；遇下游拒收就缓冲或向前施加背压，不能丢数据。
- **S2MM：流 → 内存。** 配目的地址和缓冲容量；输入与 TREADY 成交后，桥逐步写入对应地址并检查写响应，随后按具体 IP 的规则报告完成。最后一拍若不满字节，遵守对应 IP 对 TKEEP、地址对齐的约束。
- **材料里的两条 HLS 数据路径。** 正向明确使用 `m_axi` 读内存、`axis` 输出，并在最后一个元素设置结束字段。反向使用 `axis` 接收 32 位流、`m_axi` 写内存，由 `DataLength` 决定读多少个元素。`hls::stream` 是 C++ 数据类型；在旧写法 `axis off` 中，`axis` 选接口协议，`off` 是关闭接口信号寄存选项，不是关闭 AXI4-Stream。反向源码按计数结束，不读取 `TLAST`；不要把这条固定长度连接等同于所有能接收任意包长的 S2MM。核对综合接口报告的 `TDATA/TVALID/TREADY` 及可选边带，别用 C++ 类型名或单独的 `off` 猜接口。旧写法已用独立探针在 Vivado HLS 2018.3 综合验证，见[复现实验](04-labs.md#c-验证旧版-hls-的-axis-off)。

## 上板前先写下这四项

1. **单位：**软件、寄存器、HLS 循环各用字节还是元素？四个 32 位字是 16 字节；材料里按元素循环，AMD AXI DMA Simple 模式的长度寄存器用字节，不能互抄。
2. **包边界：**有无 TLAST？长度与包尾谁决定结束？末拍 TKEEP 如何处理？用实际 IP 文档确认。
3. **完成：**开始、空闲和完成不是同一件事；明确哪一个状态或中断代表数据已可用，同时检查错误响应。
4. **缓存：**CPU 与不具备硬件一致性的 DMA 共用缓冲时，按平台 DMA API 管理缓冲所有权和缓存；常见做法是提交前将发送数据清到可见位置，DMA 完成后先同步接收缓冲再由 CPU 读。地址/长度对齐、缓存行和实际传输字节分别核对。

厂商对照：[AMD AXI DMA Direct Register Mode](https://docs.amd.com/r/en-US/pg021_axi_dma/Direct-Register-Mode-Simple-DMA) · [AMD HLS：axis 与 register_mode=off](https://docs.amd.com/r/en-US/ug1399-vitis-hls/Interface?contentId=tc0LTIfzuY829c4Q9U5mBg)。通用握手看 [第 1 章](01-handshake.md)，练习看 [第 4 章](04-labs.md)。
