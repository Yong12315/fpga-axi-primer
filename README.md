# FPGA 开发者的 AXI 入门

假设你在 Zynq 上做一个小实验：CPU 告诉 FPGA「开始」，FPGA 处理一段采样，然后把结果放回 DDR。这个流程里，**发命令、读写内存、在模块间传数据，是三件不同的事**。AXI 的三个常见接口，刚好各擅长一件。

| 需求 | 选哪种接口 | 记住什么 |
| --- | --- | --- |
| CPU 配置 FPGA 外设、读状态 | AXI4-Lite | 有地址，单拍事务；写地址、写数据分别握手 |
| 从 DDR 读写大量数据 | AXI4 memory-mapped | 有地址，支持突发；读写都有响应语义 |
| 在模块之间传样本或报文 | AXI4-Stream | 无地址；逐拍握手，可用边带标记包边界 |

以「内存里的采样 → FPGA 做简单处理 → 结果写回内存」为例：

~~~text
CPU ──AXI4-Lite──> 配置寄存器 / DMA 控制口

DDR ──AXI4 读──> MM2S ──AXI4-Stream──> 处理模块
DDR <──AXI4 写── S2MM <──AXI4-Stream── 处理模块
~~~

图中的读写箭头表示数据流向。CPU 写寄存器发出命令，MM2S 把 DDR 里的采样送给处理模块，S2MM 再把结果写回 DDR。

## 学习路线

1. [AXI 握手与背压](docs/01-handshake.md)。从 Stream 的逐拍传输入手，再用两张四拍突发时序图认识 AXI4 的五条通道。
2. [AXI4-Lite 寄存器读写](docs/02-axi4-lite.md)。结合 Vivado 模板理解寄存器偏移、`WSTRB` 和响应等待。
3. [AXI4 Memory-Mapped、AXI4-Stream 与搬运](docs/03-mm-stream.md)。看突发如何跨接到流接口，以及 FIFO、包尾和 DMA 完成条件各自的作用。
4. [动手实验与排错](docs/04-labs.md)。运行 Python 模型、从 VCD 重绘波形或使用 Vivado 重跑仿真。

## 快速体验

安装 Python 3.10 或更新版本，在仓库根目录运行数据搬运示例和自检。

~~~sh
python examples/axi_dataflow.py
python -m unittest discover -s tests -v
~~~

可直接用仓库里的 VCD [重绘仿真波形](docs/04-labs.md#b-从仓库-vcd-重绘波形)，或用 [Vivado GUI 仿真工程](docs/vivado-project.md) 生成 AXI4-Lite 外设并运行自检 testbench。

## 图解与实测波形

- [Stream 和 AXI4 读写握手](docs/01-handshake.md)。先看 Stream 的 XSim 放大波形，再看 AXI4 读写示意和 AMD ILA 抓波。
- [Vivado XSim 的 AXI4-Lite 寄存器实验](docs/rtl-simulation.md)。查看写地址、写数据和写响应的时序，以及读回数据在背压下如何保持。
- [工程模块的 AXI4-Lite 读写](docs/02-axi4-lite.md#工程实例中的寄存器读写)。用原 Verilog 和独立 testbench 复现写 `0x04`、读 `0x00` 的接口时序。
- [Vivado HLS 的 AXI4-Stream 写内存实验](docs/hls-simulation.md)。从 C 仿真、综合和 C/RTL 联合仿真走到波形导出，沿同一时间轴对照流输入和内存写入。

仓库提供通用教学模型和 AXI4-Lite 寄存器仿真实验。工程实例附有原寄存器模块、独立 testbench 和创建 Vivado 工程的 Tcl 脚本。实际系统的接口约束以协议规范和所用 IP 的手册为准。

### 规范与厂商资料

- [Arm IHI 0022 H.c：AMBA AXI and ACE（含 AXI4 / AXI4-Lite）](https://support.arm.com/documentation/ihi0022/hc/)
- [Arm IHI 0051B：AMBA AXI-Stream](https://documentation-service.arm.com/static/64819f1516f0f201aa6b963c)
- [AMD PG021：AXI DMA Core Overview](https://docs.amd.com/r/en-US/pg021_axi_dma/Core-Overview)
- [AMD PG022：AXI DataMover Overview](https://docs.amd.com/r/en-US/pg022_axi_datamover/Overview)
