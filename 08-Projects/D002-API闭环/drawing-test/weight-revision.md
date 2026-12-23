# D002 线宽、DWG 字体与标题栏输入复核

安装的 SolidWorks 2023 SP5.0 和 AutoCAD 2023 Core Console 均参与真机验证。采用 [GB/T 4457.4-2002](https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=5B789BF5B537CF6F89B5D743DA71D883) 的图线分类。本轮标称线宽为轮廓 0.50 mm、尺寸线／尺寸界线／中心线 0.25 mm。

| 检查 | 原图 `weight-original-03` | 改径图 `weight-changed-02` |
|---|---|---|
| 输入名称与代号 | 阶梯轴 / D002 | 阶梯轴校核件 / D002-B |
| 第 2 段直径 | 30 mm | 32 mm |
| 其余 9 个尺寸 | 原预期全部通过 | 原预期全部通过 |
| 原生 PDF 矢量宽度 | 约 0.500 / 0.250 mm | 约 0.500 / 0.250 mm |
| DWG 标称线宽 | 22 条粗轮廓、10 个细线尺寸、1 条细中心线 | 同左 |
| Core Console 打印 PDF | 0.508 / 0.254 mm | 0.508 / 0.254 mm |
| D4、D5 与轮廓重叠的尺寸界线 | 两种 PDF 均为 0 | 两种 PDF 均为 0 |

Core Console 打印宽度受 PDF 驱动离散化影响。矢量检查容差为 0.015 mm。可见轮廓采用粗实线，斜线核对只比对几何重叠和宽度。第 4、5 段通过隐藏圆缘尺寸的界线消除投影重叠，重开后仍有几何关联。两版 AutoCAD 打印 PDF 已渲染查看，SHX 文字为路径，标题栏字体统一为 `gbenor.shx + gbcbig.shx`。

第一次原图失败于 SolidWorks 单尺寸线宽设置接口返回 false，改由图纸文档级线宽控制。第一次 Core Console 检查发现 SolidWorks DWG 转换未传递粗轮廓和中心线宽，改为脚本给对应导出实体显式设置线宽。打印纸幅试探发现本机中文驱动需要“毫米”形式的媒体名。最终两个模型及尺寸金样保持原状，SLDDRW、SLDPRT 留在本机。

[原图输入](title-original.json) · [改径图输入](title-changed.json) · [原图读回](weight-original-03/readback.json) · [改径图读回](weight-changed-02/readback.json)。Windows 单元回归 618/618。Work 待独立复现，PR 保持草稿。
