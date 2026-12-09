# Vivado GUI：用官方模板跑一次寄存器读写

想亲手看一次「写地址比写数据更早出现」？这个实验用 Vivado 自带的 **AXI4-Lite 外设模板**做被测模块，外加仓库里的自检 testbench。不用接板，也不用手工把源码一个个加进去。

## 1. 生成并打开工程

在装有 Zynq-7000 器件支持的 Vivado 中，先关闭其它工程，再在 **Tcl Console** 执行：

~~~tcl
source {<仓库目录>/scripts/create_vivado_project.tcl}
~~~

路径用斜杠 `/`。脚本会生成并打开 `build/amd-axi-lite-lab/project/amd_axi_lite.xpr`；下次执行会重开这个工程。默认器件为 XC7Z020，工程和生成文件都在仓库的 `build/` 目录。

想手动走同一类官方流程，可以在 Vivado 的 **Tools** 菜单启动 IP 打包向导，选择新建 AXI4 外设，添加一个 AXI4-Lite 从接口，数据宽度 32 位，四个寄存器。详见 [AMD UG1118：新建 AXI4 外设](https://docs.amd.com/r/2025.2-English/ug1118-vivado-creating-packaging-custom-ip/Creating-a-New-AXI4-Peripheral)。脚本调用 Vivado 的外设生成命令；生成的 HDL 不随仓库分发。

在 Vivado 2018.3，打开生成目录 `build/amd-axi-lite-lab/ip/amd_lite_demo_1.0/hdl/`，会看到外层的 `amd_lite_demo_v1_0.v`，以及真正处理寄存器读写的 `amd_lite_demo_v1_0_S00_AXI.v`。刚开始只看后者，找 `slv_reg0` 和 `S_AXI_WSTRB`。

## 2. 点击仿真，先找四根线

在 **Flow Navigator → Simulation → Run Simulation → Run Behavioral Simulation** 打开波形。先在 `tb_amd_axi_lite` 层找 `awvalid`、`awready`、`wvalid`、`wready`。按时间顺序看：地址什么时候出现？哪一拍外设才真正把它收下？

终端看到以下消息就通过。实验实测于 **Vivado/XSim 2018.3**：

~~~text
PASS: generated AMD AXI4-Lite template, full and partial write, B/R backpressure
~~~

[对照本次仿真的波形和读回值](rtl-simulation.md)。测试覆盖一次只发一笔的基础读写、字节使能及 B/R 等待；不是整套 AXI4-Lite 一致性验证，也不是上板结果。
