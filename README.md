# AX-500 · 精密直线运动台设计与定位误差诊断

**同样是正向终点偏了 50 μm，应该先查温升，还是先查换向间隙？** 用两张模拟工单做一次判断。也可以先拆开工作台，看伺服、联轴器、丝杠和导轨怎样配合。

[打开三维实训台](https://huoyixuan0610.github.io/precision-linear-stage-lab/)　·　[爆炸图](https://huoyixuan0610.github.io/precision-linear-stage-lab/#explode)　·　[排故实训](https://huoyixuan0610.github.io/precision-linear-stage-lab/#work)　·　[装配验收](https://huoyixuan0610.github.io/precision-linear-stage-lab/#inspect)　·　[选型复算](https://huoyixuan0610.github.io/precision-linear-stage-lab/#design)

[![AX-500 三维装配与部件面板](docs/media/station.png)](https://huoyixuan0610.github.io/precision-linear-stage-lab/)

[完整离线包](https://github.com/huoyixuan0610/precision-linear-stage-lab/releases/download/v1.0.0/AX500-v1.0.0.zip)　·　[61 秒实操演示](https://github.com/huoyixuan0610/precision-linear-stage-lab/releases/download/v1.0.0/AX500-replay.mp4)　·　[16 页图解手册](docs/manual/AX500.pdf)　·　[6 张 A3 评审图](docs/cad/drawings.pdf)　·　[下载整机 STEP](https://github.com/huoyixuan0610/precision-linear-stage-lab/releases/download/v1.0.0/AX500.step)

## 第一次运行

1. 打开在线实训台，或下载离线包，完整解压后用 Edge 或 Chrome 打开 `AX500/index.html`。使用仓库源码时，入口为 `docs/index.html`。无须安装开发环境。
2. 点「去台板」和「往返一周」。观察螺母座与两侧滑块的运动。切换到 0.1×，查看减速段的转矩方向。点「爆炸图」后可旋转、缩放和点选零件。无 WebGL 时可使用二维后备视图。
3. 在「装配验收」试一次临界值，再切到「排故实训」。做双向测量，比较两条曲线的共同斜率和方向差，选一种干预。连续三次往返复验通过后，手动关单并导出 CSV。切换工单或刷新前先保存记录。

## 为什么选用这套机械结构

水平行程 500 mm，设计速度 250 mm/s，加速度 2.5 m/s²。30 kg 是移动总质量上限，含台板、滑块、螺母座、工装等。基准方案采用 Ø20、导程 10 mm 的定制轴端滚珠丝杠、400 W 伺服和两轨四滑块。以下数字均为本项目建模与计算结果。

| 评审问题 | 做法和结果 | 证据 |
|---|---|---|
| 端点会不会越轨 | 780 mm 轨长留出 31.25 mm，缩到 690 mm 会越轨 13.75 mm | [孔位](docs/cad/holes.csv) · [零件清单](docs/cad/BOM.csv) |
| 哪些尺寸会相互影响 | STEP 回读 125 个实体，九个姿态未检出体积干涉。单独下移台板 4 mm 会与螺母法兰碰撞 | [检查记录](docs/cad/audit.json) · [建模源码](docs/build_cad.py) |
| 加粗丝杠有多大收益 | 同为 400 W，直径改为 25 mm 后受载位移减少约 0.74 μm，加速峰值转矩增加约 51% | [四种组合与四个反例](docs/选型对比.csv) |
| 偏心工装怎样影响测量 | 20 kg 工装右移 45 mm，等效厚板模型的支脚平均下沉由 1.259 增至 1.555 μm | [变形图](docs/plate.svg) · [材料、网格与边界](docs/台板刚度.md) |

[完整工程计算书与厂商依据](https://huoyixuan0610.github.io/precision-linear-stage-lab/manual/engineering.html)　·　[传动选型](docs/选型计算书.md)　·　[轴端和联轴器](docs/安装接口核对.md)　·　[导轨与载荷](docs/导轨与载荷.md)　·　[设计变更](docs/设计复核.md)

<details>
<summary>完成两张工单后，再核对这组诊断结果</summary>

| 工单 | 正向终点 | 反向终点 | 复核方向 |
|---|---:|---:|---|
| [A 的 66 行回放](docs/checks/example-A.csv) | +50 μm | +46 μm | 两条曲线同步增长，优先检查温度和参考基准 |
| [B 的 66 行回放](docs/checks/example-B.csv) | +50 μm | −14 μm | 方向差达到 64 μm，优先做同点换向验证 |

两组读数由受控模型生成。真实设备上的方向差还可能受采集时间、摩擦、载荷与反馈影响。

</details>

## 开发与验证

从仓库根目录进入 `docs`。离线包直接在含 `index.html` 的目录运行。下列快速复核仅需 Python 3.10+ 和 Node.js。

```sh
python -B -X utf8 verify.py
python -B -X utf8 -m unittest -v test_selection test_guide
node tests/engine.cjs
```

[完整复跑说明](docs/BUILD.md)包括 22 个 Python 测试、10 组 Node.js 逻辑校验、断网浏览器实操、STEP 重建、图册与有限元复算。[验收记录](docs/checks/验收.md)区分了程序回放与个人练习。

## 使用边界

这是基于公开厂商资料与自拟工况的教学概念设计，使用 AI 辅助建模、编程与测试。尚无样机或实物验证。轴端配合、限扭、键槽、支承刚度、润滑、机械止挡和独立安全回路仍需核实。图纸仅供评审，不能作为加工或实机放行依据。第三方组件 Three.js r160 随附 [MIT 许可](docs/assets/THREE-LICENSE.txt)。
