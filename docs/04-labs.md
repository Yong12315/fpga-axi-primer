# 4. 动手：自己数一数，到底传了几拍？

可以先用 Python 观察流握手和包尾，再从仓库里的 VCD 重绘波形。第 C 节给出了重跑 RTL 和 HLS 仿真的入口，第 D 节列出上板时的检查顺序。

## A. 跑数据搬运模型

使用 Python 3.10 或更新版本，在仓库根目录运行。

~~~sh
python examples/axi_dataflow.py
python -m unittest discover -s tests -v
~~~

示例搬运 6 个字节，流口每拍最多带 4 个字节，因此发生两次握手。第一拍的 `TKEEP = 1111`。第二拍只有低位两个字节有效，`TKEEP = 0011`、`TLAST = 1`。在第二拍遭遇背压的几个周期里，观察数据、`TKEEP` 和 `TLAST` 如何一起保持。

模型约定有效字节从低位连续排列，只有末拍可以不满。模型在验证整包之后一次写入 Python 缓冲区。后面的 RTL 和 HLS 波形还可以用来观察 AXI 地址、数据和响应。HLS 实验使用仿真内存模型。

## B. 从仓库 VCD 重绘波形

下面的命令使用已保存的仿真记录，输出到 `build/waves/`。只需要 Python。

~~~sh
python hls/render_wave.py docs/waves/hls-cosim.vcd build/waves
python scripts/render_amd_axi_lite.py docs/waves/amd-axi-lite.vcd build/waves/amd-axi-lite-write.svg --read-output build/waves/amd-axi-lite-read.svg
~~~

可对照 [AXI4-Lite 波形说明](rtl-simulation.md)和 [HLS 波形说明](hls-simulation.md)检查各次握手。

## C. 用 Vivado 重跑仿真

### AXI4-Lite 寄存器仿真

从 [Vivado 工程入口](vivado-project.md) 生成工程并运行自检 testbench。先配对 `AWVALID/AWREADY` 和 `WVALID/WREADY`，再观察 `BREADY` 和 `RREADY` 为 0 时，响应如何保留到被接收。正常的逐笔读写实验会打印 `PASS: generated AMD AXI4-Lite template`。还可以单独跑[连续读背压实验](vivado-project.md#3-连续读背压实验)，检查首个读响应等待时模板如何处理下一笔读地址。

### 验证旧版 HLS 的 `axis off`

在 Vivado HLS 2018.3 命令环境中，进入 `hls/` 后运行 `vivado_hls -f probe.tcl`。查看 `probe/solution1/syn/verilog/axis_off_probe.v` 中的 `src_V_TDATA`、`src_V_TVALID` 和 `src_V_TREADY`，确认综合生成了流接口。需要验证数据写入和握手时序时，按 [HLS 联合仿真步骤](hls-simulation.md#复现) 重跑带 testbench 的 `probe_sim.tcl`。[HLS 探针源码](../hls/axis_off_probe.cpp)

## D. 上板时从近到远查

| 现象 | 先查哪里 |
| --- | --- |
| CPU 写了，寄存器没变 | 地址映射、复位、AW/W 各自有没有握手；再看 WSTRB、BRESP |
| 流数据少一拍 | 只数 TVALID 与 TREADY 同高的边沿；堵住时数据和包尾仍须保持 |
| 传了但没完成 | 检查 TLAST 与有效字节数，核对 DMA 的错误位和完成条件 |
| 完成了但 CPU 读到旧数据 | 检查缓冲所有权、缓存同步、地址/长度单位，再比对预期数据 |
| 突发或总线响应异常 | 看 AXI 的地址、突发边界及 RRESP/BRESP；不要只看流信号 |

推荐验证顺序：**仿真握手 → 仿真响应和边界 → 上板对照数据与完成状态**。三者不要互相冒充。
