# Vivado HLS 实验：从 AXI4-Stream 写到内存

假设流口送来 5 个数，我们想把它们按顺序写进内存，同时确认旁边的位置没被动到。这一页先看实验怎么布置，再到波形里找第一笔交接。

用 Vivado HLS 2018.3 / XSim 验证这份仓库的通用 32 位搬运示例，不依赖板卡或原工程。输入依次为 **10203040、50607080、90A0B0C0、D0E0F001、02030405**（十六进制）。输出缓冲区共 16 个字，预先填入 `DEADBEEF`；本例只写前 5 个字。

## 逐步看结果

| 步骤 | 看到了什么 | 不能证明什么 |
| --- | --- | --- |
| C 仿真（CSIM） | 5 个字按序写入，后 11 个哨兵值不变，输入队列读完 | C++ 的语义正确不代表 RTL 时序正确 |
| HLS 综合（CSYNTH） | 流端生成 `src_V_TDATA`、`src_V_TVALID`、`src_V_TREADY`；内存端生成 `m_axi_gmem`；没有 `src_V_TLAST` | 综合报告不是仿真，也不代表上板时序收敛 |
| C/RTL 联合仿真（COSIM） | Vivado HLS 生成测试平台并用 XSim 跑 Verilog；C 后置对比通过 | 只验证此测试向量和仿真内存模型，不代表跨时钟、缓存一致性、真实 DDR 或各类背压都已验证 |

`axis off` 在该版本仍选择 AXI4-Stream；`off` 是流接口信号不插寄存器，不是关闭 AXIS。没有 `TLAST` 不妨碍按已知长度搬运：这里由参数 `n=5` 决定处理多少个字，AXI4 写通道仍独立使用 `WLAST` 标记突发末拍。

## Vivado XSim 波形窗口实拍

![Vivado XSim 2018.3 原生波形窗口：AXI4-Stream 输入与 AXI4 写内存](waves/hls-xsim-waveform.png)

截图来自 Vivado HLS C/RTL 联合仿真的 XSim 波形窗口。沿着时间轴可以看到流端握手、写地址、写数据、`WLAST`、写响应和 `ap_done`。五个输入字可在[首笔传输放大图](waves/hls-axis-input-zoom.svg)中逐拍查看。

## 实测波形：同一时间轴上的两端

![AXI4-Stream 输入的五个接收边沿，附 TLAST 示意](waves/hls-axis-input.svg)

首字在 140 ns 已经有效，`TREADY` 在 145 ns 的上升沿之后拉高，所以下一个上升沿 **155 ns** 才完成首拍握手。流端随后在 165、175、185 和 195 ns 分别接收其余四拍。图中附加的 `TLAST (example)` 是与第五拍对齐的包尾示意。

![AXI4 写路径：AW、W、B 各自握手](waves/hls-axi-write.svg)

| 时间（ns） | 实测动作 |
| --- | --- |
| 215 | AW 握手，仿真目的地址 0，`AWLEN=4`，对应 5 拍突发 |
| 235–275 | 每 10 ns 一次 W 握手，数据顺序与流输入一致，`WSTRB=0xF` |
| 275 | 第五个 W 握手，`WLAST=1` |
| 305 | B 握手，`BRESP=0`（OKAY） |
| 325 | `ap_done` 置位 |

[原始 VCD](waves/hls-cosim.vcd) 来自 XSim 的同一次捕获，图仅裁取首笔已验证的事务；自动测试平台在末尾保持 `ap_start` 并开始下一轮，不能把仿真结束前的残余活动算作第二笔已验证事务。绝对时间、突发组织是这次实现和仿真条件的观察值，不是协议规定。

## 复现

只想重绘已有记录时，可[用仓库的 VCD 直接生成 SVG](04-labs.md#b-从仓库-vcd-重绘波形)。要重新运行 C/RTL 联合仿真并捕获新波形，在 Vivado HLS 2018.3 和 Vivado 的命令环境下从仓库根目录运行以下命令。最后一步使用 Python 3.10 或更新版本。

~~~sh
cd hls
vivado_hls -f probe_sim.tcl
cd probe/solution1/sim/verilog
xsim --noieeewarnings axis_off_probe -tclbatch ../../../../capture_vcd.tcl -wdb hls-capture.wdb
cd ../../../..
python render_wave.py probe/solution1/sim/verilog/hls-cosim.vcd ../build/waves
~~~

- `probe_sim.tcl` 会重建 `hls/probe`，这是生成目录；不要把其他文件放在里面。
- C 仿真及 RTL 联合仿真都应出现 `PASS: 5 32-bit words copied and remaining memory unchanged`；联合仿真应另有 `C/RTL co-simulation finished: PASS`。
- 若要自己拖动光标，可用波形查看器打开生成的 `hls-cosim.vcd`，或用 XSim 打开本地 `hls-capture.wdb`。不需要提交整个 HLS 工程、构建日志或 WDB。
- 制图脚本在上升沿使用边沿前值检查握手，并检查首笔传输的字序、突发长度、`WLAST` 与写响应；脚本不是通用 VCD 查看器。

参考：[AMD HLS 接口选项](https://docs.amd.com/r/en-US/ug1399-vitis-hls/Interface) · [AMD Vivado VCD 导出](https://docs.amd.com/r/2023.2-English/ug900-vivado-logic-simulation/Using-the-Value-Change-Dump-Feature)
