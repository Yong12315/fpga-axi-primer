# 4. 动手：从三个观察点找到问题

## A. 跑数据搬运模型

在仓库根目录运行：

~~~sh
python examples/axi_dataflow.py
python -m unittest discover -s tests -v
~~~

静态内存模型以字节为单位，从一个地址读 6 个字节，经 32 位流口写入另一个地址。预期 2 次有效握手：第一拍 TKEEP=1111，第二拍 TKEEP=0011、TLAST=1。在测试中还有故意插入的背压、空传输拒绝、错误包尾和写越界。模型每拍直接读写 Python 缓冲，只用于观察数据、包尾和字节数量；**没有模拟 AXI 地址/响应通道、突发、缓存或真实 DDR 时序**。

## B. 跑 AXI4-Lite RTL 自检

如果更习惯 GUI，先用 [Vivado 工程脚本](vivado-project.md) 生成并打开 XPR，再点击 Run Behavioral Simulation。命令行方式如下。

Vivado 命令环境下，从仓库根目录执行（会生成仿真临时文件）：

~~~text
xvlog -sv rtl/axi_lite_demo.sv rtl/tb_axi_lite_demo.sv
xelab tb_axi_lite_demo -s axi_lite_tb
xsim axi_lite_tb -runall
~~~

看到 `PASS: AXI4-Lite register lab` 为通过。若用 Icarus Verilog，可用 `iverilog -g2012 -s tb_axi_lite_demo -o axi_tb rtl/axi_lite_demo.sv rtl/tb_axi_lite_demo.sv` 后运行 `vvp axi_tb`。

先用测试里的波形追一次 AW 先到、一次 W 先到。然后观察 BREADY 或 RREADY 为 0 时，响应能否保持不变。样例为同一个时钟域、32 位、每个方向一次未完成事务的寄存器外设；不能当作高吞吐 interconnect。

## C. 验证旧版 HLS 的 `axis off`

仓库的 [探针源码](../hls/axis_off_probe.cpp) 只做无关业务的 32 位搬运。在 Vivado HLS 2018.3 命令环境中，进入 `hls/` 后执行 `vivado_hls -f probe.tcl`。查看 `probe/solution1/syn/verilog/axis_off_probe.v`：本次实测仍生成 `src_V_TDATA`、`src_V_TVALID` 和 `src_V_TREADY`，没有 `src_V_TLAST`。这证明该版本的旧写法没有关闭 AXI4-Stream；是否有包尾等边带要看端口声明。这个实验只验证接口生成，不等于对原工程综合、联合仿真或上板的验收。

## D. 上板时从近到远查

| 现象 | 先查哪里 |
| --- | --- |
| CPU 写了，寄存器没变 | 地址映射、复位、AW/W 各自有没有握手；再看 WSTRB、BRESP |
| 流数据少一拍 | 只数 TVALID 与 TREADY 同高的边沿；堵住时数据和包尾仍须保持 |
| 传了但没完成 | 检查 TLAST 与有效字节数，核对 DMA 的错误位和完成条件 |
| 完成了但 CPU 读到旧数据 | 检查缓冲所有权、缓存同步、地址/长度单位，再比对预期数据 |
| 突发或总线响应异常 | 看 AXI 的地址、突发边界及 RRESP/BRESP；不要只看流信号 |

推荐验证顺序：**仿真握手 → 仿真响应和边界 → 上板对照数据与完成状态**。三者不要互相冒充。
