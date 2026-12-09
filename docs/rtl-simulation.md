# AXI4-Lite 实测波形（Vivado XSim）

两张图由本仓库的自检 testbench 在 **Vivado XSim 2018.3** 运行后导出的 VCD 生成，不是示意图。虚线是实际握手边沿，背景色标出接收端施加背压的区段。时间是本次实验值，不是协议规定的固定延迟。

## 1. 写地址先到：AW、W、B 各有自己的握手

![AW 先到、W 后到、B 响应等待](waves/rtl-axi-lite-write.svg)

| 时间 | 观察点 |
| --- | --- |
| 105 ns | AW 握手，外设收下偏移 0x00，此时还没有 W。 |
| 145 ns | W 握手，收下 0x11223344，WSTRB=1111。 |
| 155–190 ns | BVALID 已拉高，而 BREADY 还没拉高。BRESP 保持 OKAY。 |
| 195 ns | BVALID 与 BREADY 同高且遇到 ACLK 上升沿，写响应成交。 |

## 2. 写数据先到：只更新两个字节，再读回

![W 先到，按 WSTRB 部分更新；R 响应遭遇背压](waves/rtl-axi-lite-readback.svg)

275 ns 收下 W，315 ns 才收下 AW，365 ns 接收写响应。WSTRB=0101 只选字节 0 与 2，0x11223344 经 0x00AA0055 部分更新后成为 **0x11AA3355**。385 ns 的 AR 成交后，RDATA 在 RREADY 拉低时保持，直到 425 ns 接收端才取走这拍。

图中数据/响应线在 VALID=0 时可能仍显示前一次的值。只在对应握手边沿读出该次事务的值。testbench 还检查了复位值、只读寄存器、非法读和响应不重复；图没有把所有用例都画进去。

## 复现

也可以先生成 [Vivado GUI 仿真工程](vivado-project.md)，然后在界面里运行并查看波形。

在 Vivado 命令环境下，从仓库根目录运行：

~~~text
xvlog -sv rtl/axi_lite_demo.sv rtl/tb_axi_lite_demo.sv
xelab tb_axi_lite_demo -s axi_lite_tb -debug typical
xsim axi_lite_tb -tclbatch scripts/rtl-export-vcd.tcl
python scripts/render_rtl_waves.py axi_lite.vcd docs/waves
~~~

- 仿真应输出 `PASS: AXI4-Lite register lab`，本次在 **620 ns** 结束。
- Tcl 会生成 `axi_lite.vcd`，可用支持 VCD 的波形查看器打开。绘图脚本直接读此文件，并核验示例的握手时间顺序、写入掩码以及读回值；不依赖第三方 Python 库。
- 这里只验证仓库里的通用 RTL 示例，没有运行原工程、时序收敛或上板。
