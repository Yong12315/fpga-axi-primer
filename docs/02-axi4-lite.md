# 2. AXI4-Lite：把寄存器当成有地址的开关

假设你想让 CPU 往 FPGA 的第一个寄存器 `slv_reg0` 写个数，再读回来看看写对没有。一次写入要说清三件事：**写到哪、写什么、写得怎么样**。读就简单一点：**读哪儿、读到了什么**。AXI4-Lite 把这五件事放在五条各自握手的通道里。

先顺着一次读写走，不用背信号表：

| 通道 | 方向 | 传什么 |
| --- | --- | --- |
| AW | 发起端 → 外设 | 写地址 AWADDR |
| W | 发起端 → 外设 | 写数据 WDATA 和字节使能 WSTRB |
| B | 外设 → 发起端 | 写响应 BRESP |
| AR | 发起端 → 外设 | 读地址 ARADDR |
| R | 外设 → 发起端 | 读回 RDATA 和读响应 RRESP |

## 写和读各走一遍

**先写。** 比如 AW 先送来地址 `0x00`，W 过几拍才送来数据。外设不能拿着地址就更新寄存器，要等地址和数据都收到，再处理这次写入，并通过 B 回话。W 先到也一样；两者也可以同拍。CPU 一侧如果还没拉高 BREADY，外设就保留 BVALID 和 BRESP，等对方收下。

**再读。** 用 AR 交代「我要读 `0x00`」。AR 握手之后，外设通过 R 返回数值和读响应。RREADY 没起来，外设就得把 RVALID、数据和响应留着。[读回与背压波形](rtl-simulation.md#axi4-lite-读回与背压)

### 实操：用 Vivado 的官方模板

[生成工程并直接跑仿真](vivado-project.md)。这份实验的外设由 **Vivado 2018.3** 生成，仓库的 testbench 只负责发请求和检查结果。

看这一版模板的波形时，AWVALID 先拉高，外设等 WVALID 也到了才同时接收 AW 和 W。发送方可以分别在不同拍送出地址和数据。[写入波形](rtl-simulation.md)

默认实验每次只发起一笔事务。在连续读实验中，这个 2018.3 模板会在首笔 R 等待时接收第二笔 AR，随后只返回一笔 R。一次只处理一笔读事务的实现可以通过 `ARREADY` 延迟接受下一笔地址。每一笔已经握手的 AR 都需要对应的 R 响应。[连续读背压实验](vivado-project.md#3-连续读背压实验)

| 字节偏移 | 生成的寄存器 |
| --- | --- |
| 0x00 | slv_reg0 |
| 0x04 | slv_reg1 |
| 0x08 | slv_reg2 |
| 0x0C | slv_reg3 |

为什么每次加 4？因为地址按字节算，每个 32 位寄存器占 4 字节。现在往 `slv_reg0` 写入 `0x11223344`，再写一次 `0x00AA0055`，但把 `WSTRB` 设为 `0101`。它只更新第 0、2 个字节，所以读回的是 **`0x11AA3355`**。

**写响应不是任务完成。** 对控制寄存器的写事务有了响应，并不表示外设算法或 DMA 已经跑完；另看目标 IP 定义的完成状态、中断或队列回报。CPU 内存屏障也不替代完成信号。

## 工程实例中的寄存器读写

下面两张图来自 Vivado XSim 2018.3 对工程寄存器模块的仿真。被测模块使用修改自 Xilinx AXI4-Lite 模板的原始 Verilog。独立 testbench 先写 `0x04`，再读 `0x00`，并延迟拉高 `BREADY` 和 `RREADY` 来观察响应等待。[原工程 Verilog](../examples/project-axi-lite/rtl/DroneID_axi_reg_S.v) · [自检 testbench](../examples/project-axi-lite/tb_project_axi_lite.sv)

### 写寄存器 `0x04`

![工程 AXI4-Lite 寄存器写仿真，105 ns 接收地址和数据，145 ns 接收写响应](waves/project-axi-lite-write.svg)

| 通道 | 握手上升沿 | 接收内容 |
| --- | --- | --- |
| AW | 105 ns | 字节偏移 `0x04` |
| W | 105 ns | `WDATA = 0x00000001`，`WSTRB = 0001`，只写低位字节 |
| B | 145 ns | 写响应 `BRESP = OKAY` |

`AWVALID` 先拉高，`WVALID` 随后拉高。这个模块等两路都有效后，在 105 ns 同拍接收地址和数据。写响应随后保持有效，直到 145 ns 的 B 握手。

### 读寄存器 `0x00`

![工程 AXI4-Lite 寄存器读仿真，195 ns 接收地址，245 ns 返回固定值](waves/project-axi-lite-read.svg)

| 通道 | 握手上升沿 | 接收内容 |
| --- | --- | --- |
| AR | 195 ns | 字节偏移 `0x00` |
| R | 245 ns | 固定读值 `RDATA = 0x20261231`，`RRESP = OKAY` |

195 ns 上升沿后，模块给出读数据和响应。`RREADY` 为低期间，`RVALID`、`RDATA` 和 `RRESP` 保持到 245 ns 的 R 握手。`0x20261231` 来自 `0x00` 的读地址译码。

### 复现工程仿真

下载或克隆本仓库，在装有 Zynq-7000 器件支持的 Vivado 环境中，从仓库根目录运行。

~~~sh
vivado -mode batch -nolog -nojournal -source examples/project-axi-lite/run_sim.tcl
~~~

仿真通过时会打印 `PASS: project register write` 开头的消息，并在 `build/project-axi-lite/` 保存工程和 `project-axi-lite.vcd`。上面两张图由这个接口记录重绘。[原始 VCD](waves/project-axi-lite.vcd)

要在 Vivado 界面拖动光标，先关闭当前工程，再在 Tcl Console 运行下面两行。

~~~tcl
source {<仓库目录>/examples/project-axi-lite/create_project.tcl}
launch_simulation
~~~

用 Python 3.10 或更新版本重绘仓库现有的 VCD，只需在仓库根目录运行以下命令。把第一个参数换成新仿真生成的 VCD，也可以对照自己的结果。

~~~sh
python -m scripts.render_project_axi_lite docs/waves/project-axi-lite.vcd build/project-axi-lite/waves
~~~

## 两个常见误读

- **连续读写多个偏移，不等于突发。** AXI4-Lite 没有 AXI4 的 ARLEN/AWLEN。连续读取两个 32 位寄存器仍是两个 AR 和两个单拍 R；写两个寄存器仍分别对应两组 AW/W 与两个 B。
- **AWPROT / ARPROT 不是缓存属性。** 这两组位描述特权、安全属性及数据/指令访问类别。官方模板保留这两个端口；实验未使用保护属性，testbench 将它们接为 0。完整系统的接法看平台定义。[Arm IHI 0022E：Access permissions，表 A4-6](https://documentation-service.arm.com/static/6425706579edab6d64fb6f54#page=73)

采样外设可以通过 AXI4-Lite 暴露控制、状态和结果寄存器。若多次读取必须来自同一轮采样，外设需要定义快照、锁存或序号校验机制；多次 AXI4-Lite 读不会自动冻结数据。

下一章：[搬运与转换](03-mm-stream.md)。
