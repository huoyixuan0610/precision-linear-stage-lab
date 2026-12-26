# AX-500 · 复跑和验收

打开解压目录的 index.html。需要重新生成结果时，先复制整个目录。建议从这份副本运行，保留发布包作对照。重新导出 STEP 和 PDF 会更新时间戳，因此新文件和发布包的二进制指纹可能不同。

## 直接复核

从 GitHub 克隆项目后进入 docs。用 Release 压缩包时进入 AX500。运行下面的快速检查，仅需 Python 3.10+ 和 Node.js。

```sh
python -B -X utf8 verify.py
python -B -X utf8 -m unittest -v test_selection test_guide
node tests/engine.cjs
```

核对样例与本地链接、15 个 Python 测试、10 组 JS 检查。若离线包里有 SHA256SUMS.txt，第一条还会核验原始文件散列。请在运行重建脚本前完成这一步。

## 工程重建

本次使用 Python 3.12、NumPy 2.5.5、SciPy 1.18.1、CadQuery 2.8.0、Markdown 3.8.2。完整复跑在独立环境中安装这些库。计算机需要支持对应平台的二进制包。Python 取已激活环境的解释器。

```sh
python -B -X utf8 build_cad.py
python -B -X utf8 check_cad.py
python -B -X utf8 mass.py
python -B -X utf8 selection.py
python -B -X utf8 guide.py
python -B -X utf8 plate.py
python -B -X utf8 bundle.py
python -B -X utf8 -m unittest discover -v
node tests/engine.cjs
```

预计 125 个 STEP 实体、9 个名义姿态、4 种组合、4 个拒绝算例、22 个 Python 测试和 10 组 JS 核对通过。若 STEP 指纹或孔位不一致，核对几何生成、实体检查和 bundle.py 是否依次成功。修改工况后同步核对控制参数、几何接口、报告和测试，基准代码不会自动批准其他工况。

## 页面与演示

浏览器检查需要 Node.js、Playwright 和 Microsoft Edge。页面无需服务器。重录演示须有 ffmpeg，可使用环境变量 FFMPEG 指向可执行文件。

```sh
python -B -X utf8 draw_ax.py
node tests/screen.cjs
python -B -X utf8 manual.py
node tests/print.cjs
node tests/replay.cjs
```

默认屏幕测试只验证交互。设 AX_CAPTURE=1 后会更新截图和两组示例 CSV。印刷前先更新截图。演示回放按指定的画面时刻采样并加速若干段，不能用视频时长反推真实节拍。

## 主要文件

- [三维实训台](index.html) 和 [计算书](manual/engineering.html) 使用同一套本地数据，无须在线加载库。
- [总装](cad/AX500.step)、[底板](cad/B01.step)、[台板](cad/T01.step)、[电机座](cad/M01.step)、[螺母座](cad/N02.step) 都保留装配坐标。
- [实训手册](manual/AX500.pdf) 和 [评审图册](cad/drawings.pdf) 给出操作步骤与关键接口。材料为教学概念设计，未做实物验收。
- [第三方许可](assets/THREE-LICENSE.txt) 适用于 Three.js。
