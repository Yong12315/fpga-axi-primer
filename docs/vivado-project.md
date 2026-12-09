# Vivado GUI：打开项目直接看波形

仓库提供一个可复现的 Vivado 工程，不用先手工添加 RTL。脚本建的是 **AXI4-Lite 寄存器教学项目**；不是原工程，也不需要连接板卡。

## 1. 打开工程

确认已经安装 Vivado 和 Zynq-7000 器件支持（示例器件为 XC7Z020）。在 Vivado GUI 的 **Tcl Console** 中执行：

~~~tcl
source {<仓库目录>/scripts/create_vivado_project.tcl}
~~~

把花括号中的占位路径换成真实路径。例如，Tcl Console 已在仓库根目录时，可以直接执行 `source scripts/create_vivado_project.tcl`。如果有其他工程打开，先关闭它；脚本不会自动关闭已有项目。

也可以从 Vivado 命令环境在仓库根目录运行：

~~~text
vivado -mode batch -source scripts/create_vivado_project.tcl
~~~

脚本在 `build/vivado-axi-lite/` 生成 `axi_lite_lab.xpr`，把设计和 testbench 副本放在这个生成目录内。以后打开这个 XPR 即可，也可以再次执行脚本来重开它。若要用修改后的仓库源码重新生成，先关闭项目，把整个生成目录挪到别处留档，再运行脚本。生成目录不是需要提交的仓库内容。

## 2. 开始仿真

1. 左侧 **Flow Navigator → Simulation → Run Simulation → Run Behavioral Simulation**。项目已设置设计顶层 `axi_lite_demo`、仿真顶层 `tb_axi_lite_demo`，仿真器是 XSim。
2. 在 **Tcl Console** 看结果：`PASS: AXI4-Lite register lab`。在已测环境中，testbench 于 **620 ns** 主动结束。打开波形后可用 **Zoom Fit** 看完整时间段。
3. 若 Wave 窗口里还没有要看的信号，在 **Scopes** 选择 `tb_axi_lite_demo`，从 **Objects** 选中信号右键 **Add to Wave Window**。重跑用 **Restart**，再点 **Run All**。

建议首轮只看 `AWVALID/AWREADY`、`WVALID/WREADY`、`BVALID/BREADY` 和 ACLK。找到三个握手边沿后，再看 WSTRB、RDATA。带时间标注的对照见 [Vivado 实测波形](rtl-simulation.md)。

本流程用本机 **Vivado 2018.3** 在项目模式完成创建、重开和行为仿真。无需综合或实现，也没有上板验证。
