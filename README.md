# 基于 Qt6 的图像处理 GUI 系统

这是一个课程期中作业展示项目，使用 Python 3 + PySide6(Qt6) + OpenCV + NumPy 实现。界面采用现代深色风格，支持中文路径读取和保存图片。

## 项目结构

```text
.
├── main.py              # PySide6 主界面、参数面板、历史撤销、文件操作
├── image_processor.py   # OpenCV / NumPy 图像处理函数封装
├── pyi_rth_qt_dll_paths.py # PyInstaller 打包时的 DLL 搜索路径 hook
├── style.qss            # Qt 深色主题样式
├── style_light.qss      # Qt 白色主题样式
├── 国科大.gif            # 左上角 logo 动图
├── requirements.txt     # 依赖列表
└── README.md            # 使用说明
```

## 安装与运行

推荐使用 conda 创建独立环境：

```bash
conda create -n qt6-image-gui python=3.11 -y
conda activate qt6-image-gui
pip install -r requirements.txt
python main.py
```

## 打包为可执行程序

本项目推荐使用 PyInstaller 的文件夹模式，Qt 依赖更稳定：

```powershell
conda activate qt6-image-gui
cd "F:\图像处理"
pip install pyinstaller
pyinstaller --noconfirm --clean --onedir --windowed `
  --noupx `
  --contents-directory "." `
  --runtime-hook "pyi_rth_qt_dll_paths.py" `
  --name "Qt6图像处理系统" `
  --add-data "style.qss;." `
  --add-data "style_light.qss;." `
  --add-data "国科大.gif;." `
  main.py

# 避免 conda 的 ICU DLL 覆盖 Windows 系统 ICU，导致 QtCore 加载失败
Remove-Item "dist\Qt6图像处理系统\icuuc.dll" -ErrorAction SilentlyContinue
Remove-Item "dist\Qt6图像处理系统\icudt73.dll" -ErrorAction SilentlyContinue
```

打包结果位于：

```text
dist\Qt6图像处理系统\Qt6图像处理系统.exe
```

如果需要在 GitHub Release 中发布可执行程序，建议压缩整个文件夹：

```text
dist\Qt6图像处理系统
```

不要只上传单独的 exe，因为 Qt、OpenCV、NumPy 的 DLL 依赖都在同级文件夹中。

也可以直接在已有 Python 环境中安装依赖：

```bash
pip install -r requirements.txt
python main.py
```

## 中文路径读写

本项目没有直接使用 `cv2.imread` 和 `cv2.imwrite`，而是在 `image_processor.py` 中封装：

- 读取：`np.fromfile + cv2.imdecode`
- 保存：`cv2.imencode + tofile`

这样可以正常处理中文文件夹和中文文件名。

## 已实现功能与对应库函数

| 模块 | 功能 | 主要函数 |
| --- | --- | --- |
| 文件操作 | 打开图像 | `np.fromfile`, `cv2.imdecode` |
| 文件操作 | 保存结果 | `cv2.imencode`, `tofile` |
| 文件操作 | 重置图像 / 撤销一步 | `copy`, `history` 列表 |
| 灰度与直方图 | 转灰度 | `cv2.cvtColor(..., cv2.COLOR_BGR2GRAY)` |
| 灰度与直方图 | 绘制灰度直方图 | `cv2.calcHist`, `cv2.normalize`, `cv2.line` |
| 灰度与直方图 | 灰度直方图均衡化 | `cv2.equalizeHist` |
| 灰度与直方图 | 彩色亮度通道均衡化 | `cv2.cvtColor`, `cv2.split`, `cv2.merge`, `cv2.equalizeHist` |
| 图像增强 | 亮度与对比度 | `cv2.convertScaleAbs` |
| 图像增强 | 灰度范围归一化 | `np.percentile`, `np.clip`, `cv2.normalize` |
| 图像增强 | CLAHE 自适应增强 | `cv2.createCLAHE` |
| 几何变换 | 缩放 | `cv2.resize` |
| 几何变换 | 旋转 | `cv2.getRotationMatrix2D`, `cv2.warpAffine` |
| 几何变换 | 平移 | `cv2.warpAffine` |
| 几何变换 | 翻转 | `cv2.flip` |
| 几何变换 | 仿射变换 | `cv2.getAffineTransform`, `cv2.warpAffine` |
| 图像加噪 | 高斯噪声 | `np.random.normal`, `np.clip` |
| 图像加噪 | 椒盐噪声 | `np.random.rand`, `np.clip` |
| 图像加噪 | 泊松噪声 | `np.random.poisson`, `np.clip` |
| 空域滤波 | 均值滤波 | `cv2.blur` |
| 空域滤波 | 高斯滤波 | `cv2.GaussianBlur` |
| 空域滤波 | 中值滤波 | `cv2.medianBlur` |
| 空域滤波 | 双边滤波 | `cv2.bilateralFilter` |
| 空域滤波 | 锐化滤波 | `cv2.filter2D` |
| 频域滤波 | FFT 频谱图 | `np.fft.fft2`, `np.fft.fftshift`, `np.log` |
| 频域滤波 | 理想低通滤波 | `np.fft.fft2`, `np.fft.ifft2`, 圆形 mask |
| 频域滤波 | 理想高通滤波 | `np.fft.fft2`, `np.fft.ifft2`, 圆形 mask |

## 界面与交互说明

- 顶部横向工具栏左侧显示 `国科大.gif` logo 和软件标题。
- 顶部横向工具栏右侧提供“主题样式”、打开图像、保存结果、重置图像、撤销一步按钮。
- 左侧是功能导航区，按模块分组。
- 中间是图像对比工作区，原图和结果图并排显示。
- 右侧是参数控制区，会根据当前功能自动切换控件，底部提供“重置图像”和“应用处理”按钮。
- 旋转默认使用“扩展画布防裁切”模式，保证旋转后的图片内容不被原始宽高裁掉；程序会自动裁掉旋转产生的黑色空白边，避免连续旋转时像素尺寸无限变大。
- 灰度范围归一化会先做 2%~98% 灰度拉伸，再用 `cv2.normalize` 映射到 0~255，视觉效果比单纯 min-max 更明显。
- 几何变换导致结果图尺寸变化时，右侧结果图会按原图显示比例展示，便于观察缩放后的真实大小变化，并会限制在显示框内。
- 点击“应用处理”后，会把当前结果图保存到 `history`，再执行处理。
- 点击“撤销一步”会从 `history` 中恢复上一张图像。
- 底部状态栏会显示当前操作、原图尺寸和结果图尺寸。

## 代码变量说明

`main.py` 的 `MainWindow` 类中维护了作业要求的三个核心变量：

```python
self.original_image  # 原始图像，OpenCV BGR 格式
self.current_image   # 当前处理结果，BGR 或灰度格式
self.history         # 撤销历史列表
```

每次执行图像处理前，程序都会把 `current_image.copy()` 压入 `history`，处理完成后更新右侧结果显示区。
