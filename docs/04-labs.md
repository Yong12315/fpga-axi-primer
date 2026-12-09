# 4. 动手：自己数一数，到底传了几拍？

没装 Vivado，先跑 A；想看真实 RTL 波形，直接选 B。C 专门回答旧版 HLS 的 `axis off` 到底会生成什么，最后的表留着上板排错用。

## A. 跑数据搬运模型

在仓库根目录运行：

~~~sh
python examples/axi_dataflow.py
python -m unittest discover -s tests -v
~~~

假设只搬 6 个字节，但流口每拍最多带 4 个字节。跑之前猜一下：要握手几次？答案是两次。第一拍满 4 个字节（`TKEEP = 1111`），第二拍只剩 2 个（`TKEEP = 0011`），顺便用 `TLAST = 1` 告诉你到包尾了。在测试中还有故意插入的背压、空传输拒绝、错误包尾和写越界。模型每拍直接读写 Python 缓冲，只用于观察数据、包尾和字节数量；**没有模拟 AXI 地址/响应通道、突发、缓存或真实 DDR 时序**。

## B. 跑 Vivado 官方 AXI4-Lite 模板

从 [Vivado 工程入口](vivado-project.md) 生成并打开工程。想知道外设是先收地址还是一起收？打开波形只看四根线：`AWVALID/AWREADY` 和 `WVALID/WREADY`。再看 `BREADY` 为 0 时，写响应有没有留在总线上。

仿真通过会打印 `PASS: generated AMD AXI4-Lite template` 开头的消息。和[实际抓波](rtl-simulation.md)对照一次，就能看清「发出请求」与「外设接收」是两个不同的时刻。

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
