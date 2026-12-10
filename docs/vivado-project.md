# Vivado GUI：用官方模板跑一次寄存器读写

想亲手看一次「写地址比写数据更早出现」？这个实验用 Vivado 自带的 **AXI4-Lite 外设模板**做被测模块，外加仓库里的自检 testbench。不用接板，也不用手工把源码一个个加进去。

## 1. 生成并打开工程

在装有 Zynq-7000 器件支持的 Vivado 中，先关闭其它工程，再在 **Tcl Console** 执行：

~~~tcl
source {<仓库目录>/scripts/create_vivado_project.tcl}
~~~

路径用斜杠 `/`。脚本会生成并打开 `build/amd-axi-lite-lab/project/amd_axi_lite.xpr`。再次执行时，脚本先检查生成的 HDL、已加入工程的 testbench 和仿真顶层，再重开完整工程。如果生成中断，请先移走 `build/amd-axi-lite-lab/`，然后重新运行脚本。默认器件为 XC7Z020。

想手动走同一类官方流程，可以在 Vivado 的 **Tools** 菜单启动 IP 打包向导，选择新建 AXI4 外设，添加一个 AXI4-Lite 从接口，数据宽度 32 位，四个寄存器。详见 [AMD UG1118：新建 AXI4 外设](https://docs.amd.com/r/2025.2-English/ug1118-vivado-creating-packaging-custom-ip/Creating-a-New-AXI4-Peripheral)。脚本调用 Vivado 的外设生成命令；生成的 HDL 不随仓库分发。

在 Vivado 2018.3，打开生成目录 `build/amd-axi-lite-lab/ip/amd_lite_demo_1.0/hdl/`，会看到外层的 `amd_lite_demo_v1_0.v`，以及真正处理寄存器读写的 `amd_lite_demo_v1_0_S00_AXI.v`。刚开始只看后者，找 `slv_reg0` 和 `S_AXI_WSTRB`。

## 2. 点击仿真，先找四根线

在 **Flow Navigator → Simulation → Run Simulation → Run Behavioral Simulation** 打开波形。先在 `tb_amd_axi_lite` 层找 `awvalid`、`awready`、`wvalid`、`wready`。按时间顺序看：地址什么时候出现？哪一拍外设才真正把它收下？

终端看到以下消息就通过。实验实测于 **Vivado/XSim 2018.3**：

~~~text
PASS: generated AMD AXI4-Lite template, full and partial write, B/R backpressure
~~~

[对照本次仿真的波形和读回值](rtl-simulation.md)。默认测试覆盖单笔寄存器读写、字节使能及 B/R 等待。等待握手超过 testbench 的 2000 ns 时限时，仿真会报超时。

## 3. 连续读背压实验

这个实验在首笔读响应有效后保持 `RREADY = 0`，再送出第二笔读地址 `0x04`。在第二笔地址发出四个时钟周期后拉高 `RREADY`，计数实际完成的 AR 和 R 握手。支持单笔在途读的外设可以先让第二笔地址等待，等首笔响应被收下再接受它。

关闭当前仿真，在工程的 Tcl Console 执行以下命令启用实验。

~~~tcl
set sim [get_filesets sim_1]
set saved_options [get_property xsim.simulate.xsim.more_options $sim]
set probe_options [concat $saved_options {-testplusarg AXI_LITE_READ_OVERLAP}]
set_property -dict [list xsim.simulate.xsim.more_options $probe_options] $sim
launch_simulation
~~~

Vivado 2018.3 生成的这份模板在首笔 R 等待时已经接收了第二笔 AR。释放 `RREADY` 后的 32 拍内只观察到一笔 R，控制台会输出以下结果。

~~~text
LIMITATION: second AR accepted while first R was blocked, AR=2 R=1 after 32 cycles
~~~

能够正确完成两笔读的实现会报告 `AR=2 R=2`。这个实验用来检查每笔已经接受的地址是否都有响应，默认的单笔读写实验仍可独立运行。结束后关闭仿真并恢复原选项。

~~~tcl
close_sim
set_property -dict [list xsim.simulate.xsim.more_options $saved_options] $sim
~~~
