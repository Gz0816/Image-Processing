"""
image_processor.py

OpenCV + NumPy 图像处理函数集合。
本文件只负责图像算法和中文路径读写，UI 逻辑放在 main.py 中。
"""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np


def read_image_unicode(file_path: str) -> np.ndarray:
    """使用 np.fromfile + cv2.imdecode 读取图片，支持中文路径。"""
    data = np.fromfile(file_path, dtype=np.uint8)
    image = cv2.imdecode(data, cv2.IMREAD_UNCHANGED)
    if image is None:
        raise ValueError("无法读取图像文件，请确认文件格式正确。")

    if image.ndim == 2:
        return cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    if image.shape[2] == 4:
        return cv2.cvtColor(image, cv2.COLOR_BGRA2BGR)
    return image


def write_image_unicode(file_path: str, image: np.ndarray) -> None:
    """使用 cv2.imencode + tofile 保存图片，支持中文路径。"""
    path = Path(file_path)
    ext = path.suffix or ".png"
    success, encoded = cv2.imencode(ext, image)
    if not success:
        raise ValueError("图像编码失败，请检查保存格式。")
    encoded.tofile(str(path))


def is_gray(image: np.ndarray) -> bool:
    """判断图像是否为单通道灰度图。"""
    return image.ndim == 2


def to_gray(image: np.ndarray) -> np.ndarray:
    """将 BGR/BGRA/灰度图统一转为灰度图。"""
    if image.ndim == 2:
        return image.copy()
    if image.shape[2] == 4:
        return cv2.cvtColor(image, cv2.COLOR_BGRA2GRAY)
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)


def normalize_to_uint8(image: np.ndarray) -> np.ndarray:
    """把任意数值图像归一化到 0~255 的 uint8 图像。"""
    normalized = cv2.normalize(image, None, 0, 255, cv2.NORM_MINMAX)
    return np.rint(np.clip(normalized, 0, 255)).astype(np.uint8)


def ensure_odd(value: int) -> int:
    """滤波核大小必须是奇数。"""
    value = max(1, int(value))
    return value if value % 2 == 1 else value + 1


def trim_constant_border(image: np.ndarray, threshold: int = 2, padding: int = 2) -> np.ndarray:
    """
    裁掉旋转/平移产生的纯黑空白边框。
    只根据整行整列是否接近 0 来裁剪，保留少量 padding，避免误伤图像内容。
    """
    if image.size == 0:
        return image

    if image.ndim == 2:
        mask = image > threshold
    else:
        mask = np.any(image > threshold, axis=2)

    rows = np.where(np.any(mask, axis=1))[0]
    cols = np.where(np.any(mask, axis=0))[0]
    if rows.size == 0 or cols.size == 0:
        return image

    y1 = max(0, int(rows[0]) - padding)
    y2 = min(image.shape[0], int(rows[-1]) + padding + 1)
    x1 = max(0, int(cols[0]) - padding)
    x2 = min(image.shape[1], int(cols[-1]) + padding + 1)
    return image[y1:y2, x1:x2].copy()


# ---------- 灰度与直方图 ----------


def convert_to_gray(image: np.ndarray) -> np.ndarray:
    """转灰度：cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)。"""
    return to_gray(image)


def gray_histogram_image(image: np.ndarray) -> np.ndarray:
    """
    绘制灰度直方图。
    使用 cv2.calcHist 统计，cv2.normalize 归一化，再用 cv2.line 绘制成图片。
    """
    gray = to_gray(image)
    hist = cv2.calcHist([gray], [0], None, [256], [0, 256])

    width, height = 640, 420
    margin_left, margin_bottom = 48, 42
    plot_w = width - margin_left - 24
    plot_h = height - 60
    baseline = height - margin_bottom

    canvas = np.full((height, width, 3), (25, 28, 34), dtype=np.uint8)
    cv2.rectangle(canvas, (margin_left, 24), (width - 18, baseline), (44, 50, 60), 1)
    cv2.line(canvas, (margin_left, baseline), (width - 18, baseline), (125, 136, 151), 1)
    cv2.line(canvas, (margin_left, 24), (margin_left, baseline), (125, 136, 151), 1)

    hist = cv2.normalize(hist, None, 0, plot_h, cv2.NORM_MINMAX).flatten()
    points = []
    for i, value in enumerate(hist):
        x = margin_left + int(i * plot_w / 255)
        y = baseline - int(value)
        points.append((x, y))

    for i in range(1, len(points)):
        cv2.line(canvas, points[i - 1], points[i], (70, 220, 170), 2, cv2.LINE_AA)

    cv2.putText(canvas, "Gray Histogram", (margin_left, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (235, 238, 245), 1)
    cv2.putText(canvas, "0", (margin_left - 8, baseline + 24), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (180, 186, 196), 1)
    cv2.putText(canvas, "255", (width - 54, baseline + 24), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (180, 186, 196), 1)
    return canvas


def equalize_gray(image: np.ndarray) -> np.ndarray:
    """灰度直方图均衡化：cv2.equalizeHist(gray)。"""
    gray = to_gray(image)
    return cv2.equalizeHist(gray)


def equalize_color_y_channel(image: np.ndarray) -> np.ndarray:
    """
    彩色亮度通道均衡化。
    BGR -> YCrCb，对 Y 通道执行 cv2.equalizeHist，再转回 BGR。
    """
    if image.ndim == 2:
        return cv2.equalizeHist(image)
    ycrcb = cv2.cvtColor(image, cv2.COLOR_BGR2YCrCb)
    y, cr, cb = cv2.split(ycrcb)
    y = cv2.equalizeHist(y)
    merged = cv2.merge([y, cr, cb])
    return cv2.cvtColor(merged, cv2.COLOR_YCrCb2BGR)


# ---------- 对比度增强 ----------


def adjust_brightness_contrast(image: np.ndarray, alpha: float = 1.2, beta: int = 20) -> np.ndarray:
    """亮度与对比度调节：cv2.convertScaleAbs(image, alpha=alpha, beta=beta)。"""
    return cv2.convertScaleAbs(image, alpha=float(alpha), beta=int(beta))


def normalize_gray_range(image: np.ndarray) -> np.ndarray:
    """
    灰度范围归一化。
    先转灰度并做 2%~98% 分位拉伸，避免极少数黑白点让 min-max 归一化看起来没有效果；
    最后仍使用 cv2.normalize(image, None, 0, 255, cv2.NORM_MINMAX) 映射到 0~255。
    """
    gray = to_gray(image).astype(np.float32)
    low, high = np.percentile(gray, (2, 98))
    if high - low > 1:
        gray = np.clip(gray, low, high)
    return normalize_to_uint8(gray)


def clahe_enhance(image: np.ndarray, clip_limit: float = 2.0, tile_grid_size: int = 8) -> np.ndarray:
    """CLAHE 自适应增强：cv2.createCLAHE(...).apply(gray)。"""
    gray = to_gray(image)
    tile = max(2, int(tile_grid_size))
    clahe = cv2.createCLAHE(clipLimit=float(clip_limit), tileGridSize=(tile, tile))
    return clahe.apply(gray)


# ---------- 几何变换 ----------


def resize_image(image: np.ndarray, scale: float = 1.0) -> np.ndarray:
    """缩放：cv2.resize。"""
    h, w = image.shape[:2]
    new_w = max(1, int(w * float(scale)))
    new_h = max(1, int(h * float(scale)))
    interpolation = cv2.INTER_AREA if scale < 1.0 else cv2.INTER_CUBIC
    return cv2.resize(image, (new_w, new_h), interpolation=interpolation)


def rotate_image(image: np.ndarray, angle: float = 0.0, expand_canvas: bool = True) -> np.ndarray:
    """
    旋转：cv2.getRotationMatrix2D + cv2.warpAffine。
    默认扩展画布以避免裁切；expand_canvas=False 时保持原画布大小。
    """
    source = trim_constant_border(image) if expand_canvas else image
    h, w = source.shape[:2]
    center = (w / 2.0, h / 2.0)
    matrix = cv2.getRotationMatrix2D(center, float(angle), 1.0)

    if not expand_canvas:
        return cv2.warpAffine(
            source,
            matrix,
            (w, h),
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=0,
        )

    cos = abs(matrix[0, 0])
    sin = abs(matrix[0, 1])
    new_w = int((h * sin) + (w * cos))
    new_h = int((h * cos) + (w * sin))

    matrix[0, 2] += (new_w / 2.0) - center[0]
    matrix[1, 2] += (new_h / 2.0) - center[1]

    rotated = cv2.warpAffine(
        source,
        matrix,
        (new_w, new_h),
        flags=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=0,
    )
    return trim_constant_border(rotated)


def translate_image(image: np.ndarray, tx: int = 0, ty: int = 0) -> np.ndarray:
    """平移：cv2.warpAffine。"""
    h, w = image.shape[:2]
    matrix = np.float32([[1, 0, int(tx)], [0, 1, int(ty)]])
    return cv2.warpAffine(image, matrix, (w, h), borderMode=cv2.BORDER_CONSTANT, borderValue=0)


def flip_image(image: np.ndarray, flip_code: int = 1) -> np.ndarray:
    """翻转：cv2.flip(image, flip_code)。"""
    return cv2.flip(image, int(flip_code))


def affine_transform(image: np.ndarray) -> np.ndarray:
    """
    仿射变换展示功能。
    取图像三个固定点，构造一个轻微倾斜效果。
    """
    h, w = image.shape[:2]
    shift = max(8, int(min(h, w) * 0.10))
    src = np.float32([[0, 0], [w - 1, 0], [0, h - 1]])
    dst = np.float32([[shift, 0], [w - 1, shift], [0, h - 1 - shift]])
    matrix = cv2.getAffineTransform(src, dst)
    return cv2.warpAffine(image, matrix, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


# ---------- 图像加噪 ----------


def add_gaussian_noise(image: np.ndarray, mean: float = 0.0, sigma: float = 20.0) -> np.ndarray:
    """高斯噪声：np.random.normal(mean, sigma, image.shape)。"""
    noise = np.random.normal(float(mean), float(sigma), image.shape)
    result = image.astype(np.float32) + noise
    return np.clip(result, 0, 255).astype(np.uint8)


def add_salt_pepper_noise(image: np.ndarray, amount: float = 0.03) -> np.ndarray:
    """椒盐噪声：np.random.rand 生成随机矩阵后设置部分像素为 0 或 255。"""
    amount = float(np.clip(amount, 0.0, 1.0))
    result = image.copy()
    h, w = image.shape[:2]
    random_map = np.random.rand(h, w)
    pepper = random_map < amount / 2.0
    salt = random_map > 1.0 - amount / 2.0
    if image.ndim == 2:
        result[pepper] = 0
        result[salt] = 255
    else:
        result[pepper, :] = 0
        result[salt, :] = 255
    return result


def add_poisson_noise(image: np.ndarray) -> np.ndarray:
    """泊松噪声：np.random.poisson(image)。"""
    result = np.random.poisson(image.astype(np.float32))
    return np.clip(result, 0, 255).astype(np.uint8)


# ---------- 空域滤波 ----------


def mean_filter(image: np.ndarray, ksize: int = 3) -> np.ndarray:
    """均值滤波：cv2.blur(image, (ksize, ksize))。"""
    k = ensure_odd(ksize)
    return cv2.blur(image, (k, k))


def gaussian_filter(image: np.ndarray, ksize: int = 3, sigma_x: float = 0.0) -> np.ndarray:
    """高斯滤波：cv2.GaussianBlur(image, (ksize, ksize), sigmaX)。"""
    k = ensure_odd(ksize)
    return cv2.GaussianBlur(image, (k, k), float(sigma_x))


def median_filter(image: np.ndarray, ksize: int = 3) -> np.ndarray:
    """中值滤波：cv2.medianBlur(image, ksize)。"""
    k = ensure_odd(ksize)
    return cv2.medianBlur(image, k)


def bilateral_filter(image: np.ndarray, d: int = 7, sigma_color: float = 60.0, sigma_space: float = 60.0) -> np.ndarray:
    """双边滤波：cv2.bilateralFilter(image, d, sigmaColor, sigmaSpace)。"""
    return cv2.bilateralFilter(image, int(d), float(sigma_color), float(sigma_space))


def sharpen_filter(image: np.ndarray) -> np.ndarray:
    """锐化滤波：cv2.filter2D + 常用锐化核。"""
    kernel = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]], dtype=np.float32)
    return cv2.filter2D(image, -1, kernel)


# ---------- 频域滤波 ----------


def fft_spectrum(image: np.ndarray) -> np.ndarray:
    """显示 FFT 频谱图：np.fft.fft2 + np.fft.fftshift + log 幅度谱。"""
    gray = to_gray(image).astype(np.float32)
    f = np.fft.fft2(gray)
    fshift = np.fft.fftshift(f)
    spectrum = 20 * np.log(np.abs(fshift) + 1)
    return normalize_to_uint8(spectrum)


def _ideal_filter(image: np.ndarray, radius: int = 50, high_pass: bool = False) -> np.ndarray:
    gray = to_gray(image).astype(np.float32)
    rows, cols = gray.shape
    crow, ccol = rows // 2, cols // 2

    y, x = np.ogrid[:rows, :cols]
    distance_square = (y - crow) ** 2 + (x - ccol) ** 2
    mask = distance_square <= int(radius) ** 2
    mask = (~mask if high_pass else mask).astype(np.float32)

    f = np.fft.fft2(gray)
    fshift = np.fft.fftshift(f)
    filtered = fshift * mask
    ishift = np.fft.ifftshift(filtered)
    image_back = np.fft.ifft2(ishift)
    result = np.abs(image_back)
    return normalize_to_uint8(result)


def ideal_low_pass_filter(image: np.ndarray, radius: int = 50) -> np.ndarray:
    """理想低通滤波：中心圆形 mask 为 1，外部为 0。"""
    return _ideal_filter(image, radius=radius, high_pass=False)


def ideal_high_pass_filter(image: np.ndarray, radius: int = 50) -> np.ndarray:
    """理想高通滤波：中心圆形 mask 为 0，外部为 1。"""
    return _ideal_filter(image, radius=radius, high_pass=True)
