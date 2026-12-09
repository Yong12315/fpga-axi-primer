# FPGA 开发者的 AXI 入门

第一次遇到 AXI，不必先背信号表。先问：**我是要配置寄存器、按地址访问内存，还是传一串数据？**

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

AXI4-Lite 负责发命令，不负责搬采样。桥接模块负责给流数据和内存地址建立对应关系。

## 学习路线

1. [先看懂 VALID/READY](docs/01-handshake.md)：用时钟表数握手，理解背压。
2. [AXI4-Lite 寄存器读写](docs/02-axi4-lite.md)：追完五条通道，区分地址和数据，并试一次部分字节写。
3. [AXI4 Memory-Mapped、AXI4-Stream 与搬运](docs/03-mm-stream.md)：从突发访问到两个方向的转换，辨认 FIFO 和 AXI4-Stream 的边界。
4. [动手实验与排错](docs/04-labs.md)：跑模型、看 RTL 波形、核对真正的完成条件。

## 快速体验

`python examples/axi_dataflow.py` 打印一段带背压的搬运记录。
`python -m unittest discover -s tests -v` 运行纯 Python 实验，无需 FPGA 工具。
想直接在 Vivado 里点运行？从 [Vivado GUI 仿真工程](docs/vivado-project.md) 开始。
另有可仿真的 [AXI4-Lite 示例](rtl/axi_lite_demo.sv) 和 [自检 testbench](rtl/tb_axi_lite_demo.sv)。

## 图解与实测波形

- [VALID/READY 握手](docs/01-handshake.md#对照官方握手原图)：正文直接展示 AMD 官方教程的 ILA 原图和本仓库的 XSim 波形。
- [Vivado XSim：AXI4-Lite 寄存器读写](docs/rtl-simulation.md)：AW/W 错拍、B/R 背压及部分字节写的实际波形。
- [Vivado HLS：AXI4-Stream 写入内存](docs/hls-simulation.md)：从 C 仿真、综合、C/RTL 联合仿真到波形导出，附实际握手与写响应。

本仓库依据已有的 AXI-Lite 寄存器和双向搬运材料重写通用示例。原工程文件、设备地址和算法没有纳入。教学模型不代替协议规范或具体 IP 手册。

### 规范与厂商资料

- [Arm IHI 0022 H.c：AMBA AXI and ACE（含 AXI4 / AXI4-Lite）](https://support.arm.com/documentation/ihi0022/hc/)
- [Arm IHI 0051B：AMBA AXI-Stream](https://documentation-service.arm.com/static/64819f1516f0f201aa6b963c)
- [AMD PG021：AXI DMA Core Overview](https://docs.amd.com/r/en-US/pg021_axi_dma/Core-Overview)
- [AMD PG022：AXI DataMover Overview](https://docs.amd.com/r/en-US/pg022_axi_datamover/Overview)
