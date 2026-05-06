"""
main.py

基于 Qt6 的图像处理 GUI 系统。
GUI 使用 PySide6，图像处理调用 image_processor.py 中的 OpenCV/NumPy 封装函数。
"""

from __future__ import annotations

import sys
import traceback
from functools import partial
from pathlib import Path
from typing import Any, Callable

import cv2
import numpy as np
from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtGui import QFont, QImage, QMovie, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QSpinBox,
    QSplitter,
    QStatusBar,
    QStyle,
    QVBoxLayout,
    QWidget,
)

import image_processor as processor


THEME_FILES = {
    "dark": "style.qss",
    "light": "style_light.qss",
}


def resource_path(file_name: str) -> Path:
    """兼容源码运行和 PyInstaller 打包后的资源路径。"""
    base_path = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base_path / file_name


def cv_image_to_qimage(image: np.ndarray) -> QImage:
    """OpenCV 图像转 QImage。BGR 转 RGB，灰度图使用 Format_Grayscale8。"""
    if image.ndim == 2:
        gray = np.ascontiguousarray(image)
        h, w = gray.shape
        return QImage(gray.data, w, h, w, QImage.Format.Format_Grayscale8).copy()

    if image.shape[2] == 4:
        rgba = cv2.cvtColor(image, cv2.COLOR_BGRA2RGBA)
        rgba = np.ascontiguousarray(rgba)
        h, w, ch = rgba.shape
        return QImage(rgba.data, w, h, ch * w, QImage.Format.Format_RGBA8888).copy()

    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    rgb = np.ascontiguousarray(rgb)
    h, w, ch = rgb.shape
    return QImage(rgb.data, w, h, ch * w, QImage.Format.Format_RGB888).copy()


class ImageView(QLabel):
    """用于等比例显示 OpenCV 图像的 QLabel。"""

    def __init__(self, empty_text: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._cv_image: np.ndarray | None = None
        self._source_pixmap: QPixmap | None = None
        self._reference_shape: tuple[int, int] | None = None
        self._empty_text = empty_text
        self.setObjectName("imageView")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumSize(360, 320)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setText(empty_text)

    def set_cv_image(self, image: np.ndarray | None, reference_shape: tuple[int, int] | None = None) -> None:
        self._cv_image = None if image is None else image.copy()
        self._source_pixmap = None if image is None else QPixmap.fromImage(cv_image_to_qimage(image))
        self._reference_shape = reference_shape
        self.setText(self._empty_text if image is None else "")
        self.update()

    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt override
        super().resizeEvent(event)
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt override
        return QSize(480, 360)

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt override
        if self._source_pixmap is None:
            super().paintEvent(event)
            return

        target_size = self.contentsRect().size()
        if target_size.width() <= 4 or target_size.height() <= 4:
            return

        super().paintEvent(event)

        pixmap = self._source_pixmap
        if self._reference_shape is not None:
            ref_h, ref_w = self._reference_shape
            base_scale = min(target_size.width() / ref_w, target_size.height() / ref_h)
            display_w = max(1, int(pixmap.width() * base_scale))
            display_h = max(1, int(pixmap.height() * base_scale))
        else:
            fit_scale = min(target_size.width() / pixmap.width(), target_size.height() / pixmap.height())
            display_w = max(1, int(pixmap.width() * fit_scale))
            display_h = max(1, int(pixmap.height() * fit_scale))

        rect = self.contentsRect()
        x = rect.x() + (rect.width() - display_w) // 2
        y = rect.y() + (rect.height() - display_h) // 2

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        painter.drawPixmap(QRect(x, y, display_w, display_h), pixmap)


class MainWindow(QMainWindow):
    """主窗口：维护 original_image、current_image 和 history。"""

    def __init__(self) -> None:
        super().__init__()
        self.original_image: np.ndarray | None = None
        self.current_image: np.ndarray | None = None
        self.history: list[np.ndarray] = []
        self.result_uses_reference_scale = False
        self.current_theme = "dark"

        self.current_operation_id: str | None = None
        self.operation_buttons: dict[str, QPushButton] = {}
        self.param_widgets: dict[str, QWidget] = {}
        self.operations = self._build_operations()

        self.setWindowTitle("基于 Qt6 的图像处理系统")
        self.resize(1480, 860)
        self.setMinimumSize(1180, 720)
        self.setFont(QFont("Microsoft YaHei UI", 10))

        self._build_ui()
        self._build_status_bar()
        self.select_operation("gray")

    # ---------- UI 构建 ----------

    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("root")
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(14, 14, 14, 10)
        root_layout.setSpacing(12)

        root_layout.addWidget(self._build_top_bar())

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setObjectName("mainSplitter")
        splitter.addWidget(self._build_left_panel())
        splitter.addWidget(self._build_image_panel())
        splitter.addWidget(self._build_param_panel())
        splitter.setSizes([230, 930, 340])
        splitter.setCollapsible(0, False)
        splitter.setCollapsible(1, False)
        splitter.setCollapsible(2, False)

        root_layout.addWidget(splitter, 1)
        self.setCentralWidget(root)

    def _build_top_bar(self) -> QWidget:
        bar = QFrame()
        bar.setObjectName("topBar")
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(12)

        logo = QLabel()
        logo.setObjectName("logoLabel")
        logo.setFixedSize(54, 54)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo_path = resource_path("国科大.gif")
        if logo_path.exists():
            self.logo_movie = QMovie(str(logo_path))
            self.logo_movie.setScaledSize(QSize(50, 50))
            logo.setMovie(self.logo_movie)
            self.logo_movie.start()
        else:
            logo.setText("UCAS")
        layout.addWidget(logo)

        title_block = QVBoxLayout()
        title_block.setContentsMargins(0, 0, 0, 0)
        title_block.setSpacing(3)

        title = QLabel("基于 Qt6 的图像处理 GUI 系统")
        title.setObjectName("appTitle")
        title_block.addWidget(title)

        subtitle = QLabel("第五组-指导老师 : 王世勇")
        subtitle.setObjectName("appSubtitle")
        title_block.addWidget(subtitle)
        layout.addLayout(title_block, 1)

        layout.addWidget(self._build_theme_selector())
        layout.addWidget(self._build_file_toolbar())
        return bar

    def _build_left_panel(self) -> QWidget:
        panel = QFrame()
        panel.setObjectName("leftPanel")
        panel.setMinimumWidth(220)
        panel.setMaximumWidth(280)

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(14, 16, 14, 16)
        layout.setSpacing(12)

        nav_title = QLabel("功能导航")
        nav_title.setObjectName("sectionTitle")
        layout.addWidget(nav_title)

        scroll = QScrollArea()
        scroll.setObjectName("navScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        nav_content = QWidget()
        nav_layout = QVBoxLayout(nav_content)
        nav_layout.setContentsMargins(0, 0, 0, 0)
        nav_layout.setSpacing(8)

        for group_name in [
            "灰度与直方图",
            "图像增强",
            "几何变换",
            "图像加噪",
            "空域滤波",
            "频域滤波",
        ]:
            nav_layout.addWidget(self._group_title(group_name))
            for op_id, spec in self.operations.items():
                if spec["group"] == group_name:
                    button = QPushButton(spec["name"])
                    button.setObjectName("navButton")
                    button.setCheckable(True)
                    button.clicked.connect(partial(self.select_operation, op_id))
                    self.operation_buttons[op_id] = button
                    nav_layout.addWidget(button)

        nav_layout.addStretch(1)
        scroll.setWidget(nav_content)
        layout.addWidget(scroll, 1)
        return panel

    def _build_theme_selector(self) -> QWidget:
        card = QFrame()
        card.setObjectName("themeCard")
        layout = QHBoxLayout(card)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(8)

        label = QLabel("主题样式")
        label.setObjectName("themeLabel")
        layout.addWidget(label)

        self.theme_combo = QComboBox()
        self.theme_combo.setObjectName("themeCombo")
        self.theme_combo.addItem("深色", "dark")
        self.theme_combo.addItem("白色", "light")
        self.theme_combo.currentIndexChanged.connect(self.change_theme)
        layout.addWidget(self.theme_combo, 1)
        return card

    def _build_file_toolbar(self) -> QWidget:
        toolbar = QWidget()
        toolbar.setObjectName("fileToolbar")
        file_layout = QHBoxLayout(toolbar)
        file_layout.setContentsMargins(0, 0, 0, 0)
        file_layout.setSpacing(8)

        buttons = [
            ("打开图像", QStyle.StandardPixmap.SP_DialogOpenButton, self.open_image),
            ("保存结果", QStyle.StandardPixmap.SP_DialogSaveButton, self.save_result),
            ("撤销一步", QStyle.StandardPixmap.SP_ArrowBack, self.undo_step),
        ]
        for text, icon_type, slot in buttons:
            button = QPushButton(text)
            button.setObjectName("toolbarButton")
            button.setIcon(self.style().standardIcon(icon_type))
            button.clicked.connect(slot)
            file_layout.addWidget(button)
        return toolbar

    def _build_image_panel(self) -> QWidget:
        panel = QWidget()
        panel.setObjectName("centerPanel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        header = QFrame()
        header.setObjectName("headerCard")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(18, 14, 18, 14)

        header_text = QLabel("图像对比工作区")
        header_text.setObjectName("sectionTitle")
        header_layout.addWidget(header_text)

        self.header_hint = QLabel("打开图像后，左侧为原始图像，右侧为处理结果。")
        self.header_hint.setObjectName("mutedText")
        self.header_hint.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        header_layout.addWidget(self.header_hint, 1)
        layout.addWidget(header)

        image_splitter = QSplitter(Qt.Orientation.Horizontal)
        image_splitter.setObjectName("imageSplitter")
        image_splitter.addWidget(self._image_card("原始图像", original=True))
        image_splitter.addWidget(self._image_card("处理结果", original=False))
        image_splitter.setSizes([1, 1])
        layout.addWidget(image_splitter, 1)
        return panel

    def _image_card(self, title_text: str, original: bool) -> QWidget:
        card = QFrame()
        card.setObjectName("imageCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        title = QLabel(title_text)
        title.setObjectName("imageTitle")
        layout.addWidget(title)

        view = ImageView("等待打开图像" if original else "等待处理结果")
        layout.addWidget(view, 1)

        info = QLabel("未加载")
        info.setObjectName("imageInfo")
        layout.addWidget(info)

        if original:
            self.original_view = view
            self.original_info = info
        else:
            self.result_view = view
            self.result_info = info
        return card

    def _build_param_panel(self) -> QWidget:
        panel = QFrame()
        panel.setObjectName("paramPanel")
        panel.setMinimumWidth(300)
        panel.setMaximumWidth(380)

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        title = QLabel("参数控制")
        title.setObjectName("sectionTitle")
        layout.addWidget(title)

        self.param_title = QLabel("未选择功能")
        self.param_title.setObjectName("paramTitle")
        layout.addWidget(self.param_title)

        form_card = QFrame()
        form_card.setObjectName("formCard")
        form_layout = QVBoxLayout(form_card)
        form_layout.setContentsMargins(12, 12, 12, 12)

        self.param_form = QFormLayout()
        self.param_form.setContentsMargins(0, 0, 0, 0)
        self.param_form.setSpacing(10)
        self.param_form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        form_layout.addLayout(self.param_form)
        layout.addWidget(form_card, 1)

        action_layout = QHBoxLayout()
        action_layout.setContentsMargins(0, 0, 0, 0)
        action_layout.setSpacing(10)

        self.reset_button = QPushButton("重置图像")
        self.reset_button.setObjectName("secondaryButton")
        self.reset_button.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_BrowserReload))
        self.reset_button.clicked.connect(self.reset_image)
        action_layout.addWidget(self.reset_button, 1)

        self.apply_button = QPushButton("应用处理")
        self.apply_button.setObjectName("primaryButton")
        self.apply_button.clicked.connect(self.apply_current_operation)
        action_layout.addWidget(self.apply_button, 1)

        layout.addLayout(action_layout)
        return panel

    def _build_status_bar(self) -> None:
        status = QStatusBar()
        status.setObjectName("statusBar")
        self.dimension_label = QLabel("图像尺寸：未加载")
        self.dimension_label.setObjectName("statusLabel")
        status.addPermanentWidget(self.dimension_label)
        self.setStatusBar(status)
        self.statusBar().showMessage("就绪：请打开一张图像")

    @staticmethod
    def _group_title(text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("navGroupTitle")
        return label

    # ---------- 功能定义与参数 ----------

    def _build_operations(self) -> dict[str, dict[str, Any]]:
        Operation = dict[str, Any]

        def item(
            group: str,
            name: str,
            params: list[dict[str, Any]],
            func: Callable[[np.ndarray, dict[str, Any]], tuple[np.ndarray, str]],
            *,
            fit_display: bool = False,
        ) -> Operation:
            return {"group": group, "name": name, "params": params, "func": func, "fit_display": fit_display}

        ksize_param = {
            "name": "ksize",
            "label": "滤波核大小",
            "type": "combo",
            "items": [("3", 3), ("5", 5), ("7", 7), ("9", 9)],
        }

        return {
            "gray": item(
                "灰度与直方图",
                "转灰度",
                [],
                lambda image, p: (processor.convert_to_gray(image), "转灰度"),
            ),
            "histogram": item(
                "灰度与直方图",
                "绘制灰度直方图",
                [],
                lambda image, p: (processor.gray_histogram_image(image), "绘制灰度直方图"),
                fit_display=True,
            ),
            "equalize_gray": item(
                "灰度与直方图",
                "灰度直方图均衡化",
                [],
                lambda image, p: (processor.equalize_gray(image), "灰度直方图均衡化"),
            ),
            "equalize_color": item(
                "灰度与直方图",
                "彩色亮度通道均衡化",
                [],
                lambda image, p: (processor.equalize_color_y_channel(image), "彩色亮度通道均衡化"),
            ),
            "brightness_contrast": item(
                "图像增强",
                "亮度与对比度",
                [
                    {"name": "alpha", "label": "对比度 alpha", "type": "double", "min": 0.1, "max": 3.0, "step": 0.1, "value": 1.2, "decimals": 2},
                    {"name": "beta", "label": "亮度 beta", "type": "slider_spin", "min": -100, "max": 100, "value": 20},
                ],
                lambda image, p: (
                    processor.adjust_brightness_contrast(image, p["alpha"], p["beta"]),
                    f"亮度与对比度调节，alpha = {p['alpha']:.2f}，beta = {p['beta']}",
                ),
            ),
            "normalize": item(
                "图像增强",
                "灰度范围归一化",
                [],
                lambda image, p: (processor.normalize_gray_range(image), "灰度范围归一化，2%~98% 灰度拉伸"),
            ),
            "clahe": item(
                "图像增强",
                "CLAHE 自适应增强",
                [
                    {"name": "clip", "label": "clipLimit", "type": "double", "min": 1.0, "max": 10.0, "step": 0.5, "value": 2.0, "decimals": 1},
                    {"name": "tile", "label": "tileGridSize", "type": "combo", "items": [("4", 4), ("8", 8), ("12", 12), ("16", 16)]},
                ],
                lambda image, p: (
                    processor.clahe_enhance(image, p["clip"], p["tile"]),
                    f"CLAHE 自适应增强，clipLimit = {p['clip']:.1f}，tileGridSize = {p['tile']}",
                ),
            ),
            "resize": item(
                "几何变换",
                "缩放",
                [{"name": "scale", "label": "缩放比例", "type": "double", "min": 0.2, "max": 3.0, "step": 0.1, "value": 1.2, "decimals": 2}],
                lambda image, p: (processor.resize_image(image, p["scale"]), f"缩放，比例 = {p['scale']:.2f}"),
            ),
            "rotate": item(
                "几何变换",
                "旋转",
                [
                    {"name": "angle", "label": "角度", "type": "slider_spin", "min": -180, "max": 180, "value": 45, "suffix": "°"},
                    {"name": "expand_canvas", "label": "画布模式", "type": "combo", "items": [("扩展画布防裁切", True), ("保持原画布", False)]},
                ],
                lambda image, p: (
                    processor.rotate_image(image, p["angle"], p["expand_canvas"]),
                    f"旋转，角度 = {p['angle']}°，模式 = {'扩展画布防裁切' if p['expand_canvas'] else '保持原画布'}",
                ),
                fit_display=True,
            ),
            "translate": item(
                "几何变换",
                "平移",
                [
                    {"name": "tx", "label": "tx", "type": "slider_spin", "min": -300, "max": 300, "value": 50},
                    {"name": "ty", "label": "ty", "type": "slider_spin", "min": -300, "max": 300, "value": 50},
                ],
                lambda image, p: (processor.translate_image(image, p["tx"], p["ty"]), f"平移，tx = {p['tx']}，ty = {p['ty']}"),
            ),
            "flip": item(
                "几何变换",
                "翻转",
                [{"name": "flip_code", "label": "翻转方式", "type": "combo", "items": [("水平翻转", 1), ("垂直翻转", 0), ("水平垂直翻转", -1)]}],
                lambda image, p: (processor.flip_image(image, p["flip_code"]), f"翻转，方式 = {self._flip_name(p['flip_code'])}"),
            ),
            "affine": item(
                "几何变换",
                "仿射变换",
                [],
                lambda image, p: (processor.affine_transform(image), "仿射变换，固定三点轻微倾斜"),
            ),
            "gaussian_noise": item(
                "图像加噪",
                "高斯噪声",
                [
                    {"name": "mean", "label": "mean", "type": "double", "min": -50.0, "max": 50.0, "step": 1.0, "value": 0.0, "decimals": 1},
                    {"name": "sigma", "label": "sigma", "type": "slider_spin", "min": 1, "max": 100, "value": 20},
                ],
                lambda image, p: (
                    processor.add_gaussian_noise(image, p["mean"], p["sigma"]),
                    f"高斯噪声，mean = {p['mean']:.1f}，sigma = {p['sigma']}",
                ),
            ),
            "salt_pepper": item(
                "图像加噪",
                "椒盐噪声",
                [{"name": "amount", "label": "amount", "type": "double", "min": 0.001, "max": 0.2, "step": 0.001, "value": 0.03, "decimals": 3}],
                lambda image, p: (processor.add_salt_pepper_noise(image, p["amount"]), f"椒盐噪声，amount = {p['amount']:.3f}"),
            ),
            "poisson_noise": item(
                "图像加噪",
                "泊松噪声",
                [],
                lambda image, p: (processor.add_poisson_noise(image), "泊松噪声"),
            ),
            "mean_filter": item(
                "空域滤波",
                "均值滤波",
                [ksize_param],
                lambda image, p: (processor.mean_filter(image, p["ksize"]), f"均值滤波，核大小 = {p['ksize']}"),
            ),
            "gaussian_filter": item(
                "空域滤波",
                "高斯滤波",
                [
                    ksize_param,
                    {"name": "sigma_x", "label": "sigmaX", "type": "double", "min": 0.0, "max": 20.0, "step": 0.5, "value": 0.0, "decimals": 1},
                ],
                lambda image, p: (
                    processor.gaussian_filter(image, p["ksize"], p["sigma_x"]),
                    f"高斯滤波，核大小 = {p['ksize']}，sigmaX = {p['sigma_x']:.1f}",
                ),
            ),
            "median_filter": item(
                "空域滤波",
                "中值滤波",
                [ksize_param],
                lambda image, p: (processor.median_filter(image, p["ksize"]), f"中值滤波，核大小 = {p['ksize']}"),
            ),
            "bilateral_filter": item(
                "空域滤波",
                "双边滤波",
                [
                    {"name": "d", "label": "直径 d", "type": "combo", "items": [("5", 5), ("7", 7), ("9", 9), ("11", 11)]},
                    {"name": "sigma_color", "label": "sigmaColor", "type": "slider_spin", "min": 10, "max": 200, "value": 60},
                    {"name": "sigma_space", "label": "sigmaSpace", "type": "slider_spin", "min": 10, "max": 200, "value": 60},
                ],
                lambda image, p: (
                    processor.bilateral_filter(image, p["d"], p["sigma_color"], p["sigma_space"]),
                    f"双边滤波，d = {p['d']}，sigmaColor = {p['sigma_color']}，sigmaSpace = {p['sigma_space']}",
                ),
            ),
            "sharpen": item(
                "空域滤波",
                "锐化滤波",
                [],
                lambda image, p: (processor.sharpen_filter(image), "锐化滤波"),
            ),
            "fft_spectrum": item(
                "频域滤波",
                "显示 FFT 频谱图",
                [],
                lambda image, p: (processor.fft_spectrum(image), "显示 FFT 频谱图"),
            ),
            "low_pass": item(
                "频域滤波",
                "理想低通滤波",
                [{"name": "radius", "label": "radius", "type": "slider_spin", "min": 5, "max": 200, "value": 50}],
                lambda image, p: (processor.ideal_low_pass_filter(image, p["radius"]), f"理想低通滤波，radius = {p['radius']}"),
            ),
            "high_pass": item(
                "频域滤波",
                "理想高通滤波",
                [{"name": "radius", "label": "radius", "type": "slider_spin", "min": 5, "max": 200, "value": 50}],
                lambda image, p: (processor.ideal_high_pass_filter(image, p["radius"]), f"理想高通滤波，radius = {p['radius']}"),
            ),
        }

    @staticmethod
    def _flip_name(flip_code: int) -> str:
        return {1: "水平翻转", 0: "垂直翻转", -1: "水平垂直翻转"}.get(flip_code, "未知")

    def select_operation(self, op_id: str) -> None:
        """左侧功能按钮切换后，重建参数区。"""
        self.current_operation_id = op_id
        spec = self.operations[op_id]
        self.param_title.setText(spec["name"])

        for button_id, button in self.operation_buttons.items():
            button.setChecked(button_id == op_id)
            button.setProperty("active", button_id == op_id)
            button.style().unpolish(button)
            button.style().polish(button)

        self._clear_param_form()
        self.param_widgets.clear()

        if not spec["params"]:
            note = QLabel("该功能无需参数")
            note.setObjectName("paramNote")
            self.param_form.addRow(note)
            return

        for param in spec["params"]:
            widget = self._create_param_widget(param)
            self.param_form.addRow(param["label"], widget)

    def _clear_param_form(self) -> None:
        while self.param_form.rowCount():
            self.param_form.removeRow(0)

    def _create_param_widget(self, param: dict[str, Any]) -> QWidget:
        param_type = param["type"]
        name = param["name"]

        if param_type == "combo":
            widget = QComboBox()
            widget.setObjectName("paramInput")
            for label, value in param["items"]:
                widget.addItem(label, value)
            self.param_widgets[name] = widget
            return widget

        if param_type == "double":
            widget = QDoubleSpinBox()
            widget.setObjectName("paramInput")
            widget.setRange(float(param["min"]), float(param["max"]))
            widget.setSingleStep(float(param.get("step", 0.1)))
            widget.setDecimals(int(param.get("decimals", 2)))
            widget.setValue(float(param["value"]))
            self.param_widgets[name] = widget
            return widget

        if param_type == "slider_spin":
            container = QWidget()
            container.setObjectName("sliderSpinContainer")
            layout = QHBoxLayout(container)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(8)

            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setObjectName("paramSlider")
            slider.setRange(int(param["min"]), int(param["max"]))
            slider.setValue(int(param["value"]))

            spin = QSpinBox()
            spin.setObjectName("paramInput")
            spin.setRange(int(param["min"]), int(param["max"]))
            spin.setValue(int(param["value"]))
            if "suffix" in param:
                spin.setSuffix(param["suffix"])

            slider.valueChanged.connect(spin.setValue)
            spin.valueChanged.connect(slider.setValue)
            layout.addWidget(slider, 1)
            layout.addWidget(spin)
            self.param_widgets[name] = spin
            return container

        widget = QSpinBox()
        widget.setObjectName("paramInput")
        widget.setRange(int(param["min"]), int(param["max"]))
        widget.setValue(int(param["value"]))
        self.param_widgets[name] = widget
        return widget

    def _collect_params(self) -> dict[str, Any]:
        values: dict[str, Any] = {}
        for name, widget in self.param_widgets.items():
            if isinstance(widget, QComboBox):
                values[name] = widget.currentData()
            elif isinstance(widget, (QSpinBox, QDoubleSpinBox)):
                values[name] = widget.value()
        return values

    # ---------- 文件操作 ----------

    def open_image(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "打开图像",
            "",
            "图像文件 (*.png *.jpg *.jpeg *.bmp *.tif *.tiff *.webp);;所有文件 (*.*)",
        )
        if not file_path:
            return

        try:
            image = processor.read_image_unicode(file_path)
        except Exception as exc:
            self._show_error("打开失败", str(exc))
            return

        self.original_image = image
        self.current_image = image.copy()
        self.history.clear()
        self.result_uses_reference_scale = False
        self._refresh_images()
        self._set_status(f"已打开图像：{Path(file_path).name}")

    def save_result(self) -> None:
        if not self._ensure_image_loaded():
            return

        file_path, selected_filter = QFileDialog.getSaveFileName(
            self,
            "保存结果",
            "result.png",
            "PNG 图像 (*.png);;JPEG 图像 (*.jpg *.jpeg);;BMP 图像 (*.bmp);;TIFF 图像 (*.tif *.tiff)",
        )
        if not file_path:
            return

        if not Path(file_path).suffix:
            if "JPEG" in selected_filter:
                file_path += ".jpg"
            elif "BMP" in selected_filter:
                file_path += ".bmp"
            elif "TIFF" in selected_filter:
                file_path += ".tif"
            else:
                file_path += ".png"

        try:
            processor.write_image_unicode(file_path, self.current_image)
        except Exception as exc:
            self._show_error("保存失败", str(exc))
            return

        self._set_status(f"已保存结果：{Path(file_path).name}")

    def reset_image(self) -> None:
        if not self._ensure_image_loaded():
            return
        self._push_history()
        self.current_image = self.original_image.copy()
        self.result_uses_reference_scale = False
        self._refresh_images()
        self._set_status("已重置：current_image 恢复为 original_image")

    def undo_step(self) -> None:
        if not self.history:
            QMessageBox.information(self, "提示", "没有可以撤销的历史记录。")
            return
        self.current_image = self.history.pop()
        self._update_result_display_mode()
        self._refresh_images()
        self._set_status("已撤销一步")

    # ---------- 处理流程 ----------

    def apply_current_operation(self) -> None:
        if not self.current_operation_id:
            QMessageBox.warning(self, "提示", "请先选择一个处理功能。")
            return
        if not self._ensure_image_loaded():
            return

        spec = self.operations[self.current_operation_id]
        params = self._collect_params()
        self._push_history()

        try:
            result, detail = spec["func"](self.current_image.copy(), params)
            if result is None:
                raise ValueError("处理函数没有返回有效图像。")
            self.current_image = result
            self._update_result_display_mode(fit_display=bool(spec.get("fit_display", False)))
            self._refresh_images()
            self._set_status(f"已完成：{detail}")
        except Exception as exc:
            if self.history:
                self.history.pop()
            traceback.print_exc()
            self._show_error("处理失败", str(exc))

    def _push_history(self) -> None:
        if self.current_image is None:
            return
        self.history.append(self.current_image.copy())
        if len(self.history) > 30:
            self.history.pop(0)

    def _ensure_image_loaded(self) -> bool:
        if self.current_image is None or self.original_image is None:
            QMessageBox.warning(self, "提示", "请先打开一张图像。")
            return False
        return True

    def _update_result_display_mode(self, fit_display: bool = False) -> None:
        """结果图尺寸改变时按原图显示比例展示，直方图等展示图仍填充显示框。"""
        if fit_display or self.original_image is None or self.current_image is None:
            self.result_uses_reference_scale = False
            return
        self.result_uses_reference_scale = self.current_image.shape[:2] != self.original_image.shape[:2]

    # ---------- 显示与状态 ----------

    def _refresh_images(self) -> None:
        self.original_view.set_cv_image(self.original_image)
        reference_shape = None
        if self.result_uses_reference_scale and self.original_image is not None:
            reference_shape = self.original_image.shape[:2]
        self.result_view.set_cv_image(self.current_image, reference_shape=reference_shape)
        self.original_info.setText(self._format_image_info(self.original_image))
        self.result_info.setText(self._format_image_info(self.current_image, self.result_uses_reference_scale))
        self.dimension_label.setText(
            f"原图：{self._format_image_info(self.original_image)}    结果：{self._format_image_info(self.current_image)}"
        )

    @staticmethod
    def _format_image_info(image: np.ndarray | None, reference_scale: bool = False) -> str:
        if image is None:
            return "未加载"
        h, w = image.shape[:2]
        mode = "灰度" if image.ndim == 2 else f"{image.shape[2]} 通道"
        suffix = "，按原图比例显示" if reference_scale else ""
        return f"{w} x {h}，{mode}{suffix}"

    def _set_status(self, message: str) -> None:
        self.statusBar().showMessage(message)
        if self.original_image is not None and self.current_image is not None:
            self.dimension_label.setText(
                f"原图：{self._format_image_info(self.original_image)}    结果：{self._format_image_info(self.current_image)}"
            )
        else:
            self.dimension_label.setText("图像尺寸：未加载")

    def _show_error(self, title: str, message: str) -> None:
        QMessageBox.critical(self, title, message)
        self._set_status(f"{title}：{message}")

    def change_theme(self, *_args) -> None:
        theme_name = self.theme_combo.currentData()
        app = QApplication.instance()
        if not isinstance(app, QApplication) or not theme_name:
            return
        load_stylesheet(app, str(theme_name))
        self.current_theme = str(theme_name)
        theme_text = "白色主题" if self.current_theme == "light" else "深色主题"
        self._set_status(f"已切换：{theme_text}")


def load_stylesheet(app: QApplication, theme_name: str = "dark") -> None:
    style_file = THEME_FILES.get(theme_name, THEME_FILES["dark"])
    style_path = resource_path(style_file)
    if style_path.exists():
        app.setStyleSheet(style_path.read_text(encoding="utf-8"))


def main() -> int:
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    load_stylesheet(app)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
