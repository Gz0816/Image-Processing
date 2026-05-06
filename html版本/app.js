"use strict";

const els = {
  imageInput: document.getElementById("imageInput"),
  sampleBtn: document.getElementById("sampleBtn"),
  resetBtn: document.getElementById("resetBtn"),
  downloadBtn: document.getElementById("downloadBtn"),
  sourceMode: document.getElementById("sourceMode"),
  originalCanvas: document.getElementById("originalCanvas"),
  resultCanvas: document.getElementById("resultCanvas"),
  histCanvas: document.getElementById("histCanvas"),
  spectrumCanvas: document.getElementById("spectrumCanvas"),
  status: document.getElementById("status"),
  methodText: document.getElementById("methodText"),
  grayBtn: document.getElementById("grayBtn"),
  equalizeBtn: document.getElementById("equalizeBtn"),
  brightness: document.getElementById("brightness"),
  brightnessValue: document.getElementById("brightnessValue"),
  contrast: document.getElementById("contrast"),
  contrastValue: document.getElementById("contrastValue"),
  contrastBtn: document.getElementById("contrastBtn"),
  stretchBtn: document.getElementById("stretchBtn"),
  rotate: document.getElementById("rotate"),
  rotateValue: document.getElementById("rotateValue"),
  scale: document.getElementById("scale"),
  scaleValue: document.getElementById("scaleValue"),
  translateX: document.getElementById("translateX"),
  translateY: document.getElementById("translateY"),
  flipX: document.getElementById("flipX"),
  flipY: document.getElementById("flipY"),
  geoBtn: document.getElementById("geoBtn"),
  noiseType: document.getElementById("noiseType"),
  noiseProb: document.getElementById("noiseProb"),
  noiseProbValue: document.getElementById("noiseProbValue"),
  noiseAmount: document.getElementById("noiseAmount"),
  noiseAmountValue: document.getElementById("noiseAmountValue"),
  noiseBtn: document.getElementById("noiseBtn"),
  spatialType: document.getElementById("spatialType"),
  kernelSize: document.getElementById("kernelSize"),
  spatialBtn: document.getElementById("spatialBtn"),
  frequencyType: document.getElementById("frequencyType"),
  cutoff: document.getElementById("cutoff"),
  cutoffValue: document.getElementById("cutoffValue"),
  fftSize: document.getElementById("fftSize"),
  frequencyBtn: document.getElementById("frequencyBtn")
};

const ctx = {
  original: els.originalCanvas.getContext("2d", { willReadFrequently: true }),
  result: els.resultCanvas.getContext("2d", { willReadFrequently: true }),
  hist: els.histCanvas.getContext("2d"),
  spectrum: els.spectrumCanvas.getContext("2d")
};

const state = {
  originalImageData: null,
  currentImageData: null,
  fileName: "processed-image"
};

function clamp(value) {
  return Math.max(0, Math.min(255, Math.round(value)));
}

function setStatus(text) {
  els.status.textContent = text;
}

function setMethod(text) {
  els.methodText.textContent = text;
}

function copyImageData(imageData) {
  return new ImageData(new Uint8ClampedArray(imageData.data), imageData.width, imageData.height);
}

function ensureImage() {
  if (!state.originalImageData || !state.currentImageData) {
    setStatus("还没有图像。请先上传图片，或点击“生成测试图”。");
    return false;
  }
  return true;
}

function getSourceImageData() {
  if (!ensureImage()) {
    return null;
  }
  return copyImageData(els.sourceMode.value === "original" ? state.originalImageData : state.currentImageData);
}

function putImageDataToCanvas(canvas, context, imageData) {
  canvas.width = imageData.width;
  canvas.height = imageData.height;
  context.putImageData(imageData, 0, 0);
}

function commitResult(imageData, message) {
  state.currentImageData = copyImageData(imageData);
  putImageDataToCanvas(els.resultCanvas, ctx.result, state.currentImageData);
  drawHistogram(state.currentImageData);
  setStatus(message);
}

function imageDataToCanvas(imageData) {
  const canvas = document.createElement("canvas");
  canvas.width = imageData.width;
  canvas.height = imageData.height;
  canvas.getContext("2d").putImageData(imageData, 0, 0);
  return canvas;
}

function loadImageFromElement(image, name) {
  const maxSide = 1400;
  let { width, height } = image;
  const ratio = Math.min(1, maxSide / Math.max(width, height));
  width = Math.max(1, Math.round(width * ratio));
  height = Math.max(1, Math.round(height * ratio));

  els.originalCanvas.width = width;
  els.originalCanvas.height = height;
  ctx.original.clearRect(0, 0, width, height);
  ctx.original.drawImage(image, 0, 0, width, height);

  state.originalImageData = ctx.original.getImageData(0, 0, width, height);
  state.currentImageData = copyImageData(state.originalImageData);
  state.fileName = name.replace(/\.[^.]+$/, "") || "processed-image";
  putImageDataToCanvas(els.resultCanvas, ctx.result, state.currentImageData);
  clearSpectrum();
  drawHistogram(state.currentImageData);
  setMethod("图像上传后先读入 Canvas，通过 getImageData 取得 RGBA 像素数组，后续所有处理都在像素数组或 Canvas 变换矩阵上完成。");
  setStatus(`已载入 ${name}，尺寸 ${width} × ${height}。可以从左侧选择功能继续处理。`);
}

function createSampleImage() {
  const canvas = document.createElement("canvas");
  canvas.width = 640;
  canvas.height = 420;
  const c = canvas.getContext("2d");

  const grad = c.createLinearGradient(0, 0, canvas.width, canvas.height);
  grad.addColorStop(0, "#232323");
  grad.addColorStop(0.45, "#8ec6ba");
  grad.addColorStop(1, "#f2b36d");
  c.fillStyle = grad;
  c.fillRect(0, 0, canvas.width, canvas.height);

  c.fillStyle = "rgba(255, 255, 255, 0.72)";
  c.fillRect(70, 72, 190, 130);
  c.fillStyle = "rgba(13, 99, 91, 0.86)";
  c.beginPath();
  c.arc(410, 164, 92, 0, Math.PI * 2);
  c.fill();
  c.fillStyle = "rgba(193, 72, 54, 0.82)";
  c.fillRect(290, 260, 225, 82);

  c.strokeStyle = "rgba(255, 255, 255, 0.85)";
  c.lineWidth = 10;
  c.beginPath();
  c.moveTo(68, 340);
  c.bezierCurveTo(178, 230, 316, 420, 540, 248);
  c.stroke();

  c.fillStyle = "#1f2326";
  c.font = "bold 42px Microsoft YaHei, sans-serif";
  c.fillText("DIP", 112, 154);

  const imageData = c.getImageData(0, 0, canvas.width, canvas.height);
  state.originalImageData = copyImageData(imageData);
  state.currentImageData = copyImageData(imageData);
  state.fileName = "sample-dip";
  putImageDataToCanvas(els.originalCanvas, ctx.original, state.originalImageData);
  putImageDataToCanvas(els.resultCanvas, ctx.result, state.currentImageData);
  clearSpectrum();
  drawHistogram(state.currentImageData);
  setMethod("测试图包含渐变、文字、几何区域和曲线，便于观察灰度分布、对比度增强、几何变换和滤波效果。");
  setStatus("已生成测试图，尺寸 640 × 420。");
}

function toGrayImageData(imageData) {
  const output = copyImageData(imageData);
  const data = output.data;
  for (let i = 0; i < data.length; i += 4) {
    const gray = clamp(0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2]);
    data[i] = gray;
    data[i + 1] = gray;
    data[i + 2] = gray;
  }
  return output;
}

function grayscaleValues(imageData) {
  const values = new Uint8ClampedArray(imageData.width * imageData.height);
  const data = imageData.data;
  for (let i = 0, p = 0; i < data.length; i += 4, p += 1) {
    values[p] = clamp(0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2]);
  }
  return values;
}

function calculateHistogram(imageData) {
  const hist = new Uint32Array(256);
  const values = grayscaleValues(imageData);
  for (const gray of values) {
    hist[gray] += 1;
  }
  return hist;
}

function drawHistogram(imageData) {
  const hist = calculateHistogram(imageData);
  const c = ctx.hist;
  const width = els.histCanvas.width;
  const height = els.histCanvas.height;
  c.clearRect(0, 0, width, height);
  c.fillStyle = "#fffdf8";
  c.fillRect(0, 0, width, height);

  c.strokeStyle = "#d8d1c4";
  c.lineWidth = 1;
  for (let x = 0; x <= 8; x += 1) {
    const px = (x / 8) * width;
    c.beginPath();
    c.moveTo(px, 0);
    c.lineTo(px, height);
    c.stroke();
  }

  const max = Math.max(...hist);
  const barWidth = width / 256;
  c.fillStyle = "#127c72";
  for (let i = 0; i < 256; i += 1) {
    const barHeight = max === 0 ? 0 : (hist[i] / max) * (height - 24);
    c.fillRect(i * barWidth, height - barHeight, Math.ceil(barWidth), barHeight);
  }

  c.fillStyle = "#626a70";
  c.font = "12px Microsoft YaHei, sans-serif";
  c.fillText("0", 8, height - 8);
  c.fillText("128", width / 2 - 12, height - 8);
  c.fillText("255", width - 30, height - 8);
}

function clearSpectrum() {
  const c = ctx.spectrum;
  const width = els.spectrumCanvas.width;
  const height = els.spectrumCanvas.height;
  c.clearRect(0, 0, width, height);
  c.fillStyle = "#fffdf8";
  c.fillRect(0, 0, width, height);
  c.fillStyle = "#626a70";
  c.font = "14px Microsoft YaHei, sans-serif";
  c.fillText("频域滤波后显示频谱", 58, 130);
}

function equalizeHistogram(imageData) {
  const gray = grayscaleValues(imageData);
  const hist = new Uint32Array(256);
  for (const value of gray) {
    hist[value] += 1;
  }

  const cdf = new Uint32Array(256);
  cdf[0] = hist[0];
  for (let i = 1; i < 256; i += 1) {
    cdf[i] = cdf[i - 1] + hist[i];
  }

  let cdfMin = 0;
  for (let i = 0; i < 256; i += 1) {
    if (cdf[i] !== 0) {
      cdfMin = cdf[i];
      break;
    }
  }

  const total = gray.length;
  const output = new ImageData(imageData.width, imageData.height);
  const out = output.data;
  for (let i = 0; i < gray.length; i += 1) {
    const denominator = Math.max(1, total - cdfMin);
    const value = clamp(((cdf[gray[i]] - cdfMin) / denominator) * 255);
    const j = i * 4;
    out[j] = value;
    out[j + 1] = value;
    out[j + 2] = value;
    out[j + 3] = imageData.data[j + 3];
  }
  return output;
}

function enhanceContrast(imageData, brightness, contrast) {
  const grayImage = toGrayImageData(imageData);
  const data = grayImage.data;
  for (let i = 0; i < data.length; i += 4) {
    const value = clamp(contrast * (data[i] - 128) + 128 + brightness);
    data[i] = value;
    data[i + 1] = value;
    data[i + 2] = value;
  }
  return grayImage;
}

function stretchContrast(imageData) {
  const gray = grayscaleValues(imageData);
  let min = 255;
  let max = 0;
  for (const value of gray) {
    if (value < min) min = value;
    if (value > max) max = value;
  }

  const output = new ImageData(imageData.width, imageData.height);
  const out = output.data;
  const range = Math.max(1, max - min);
  for (let i = 0; i < gray.length; i += 1) {
    const value = clamp(((gray[i] - min) / range) * 255);
    const j = i * 4;
    out[j] = value;
    out[j + 1] = value;
    out[j + 2] = value;
    out[j + 3] = imageData.data[j + 3];
  }
  return output;
}

function applyGeometry(imageData) {
  const angle = Number(els.rotate.value) * Math.PI / 180;
  const scale = Number(els.scale.value);
  const tx = Number(els.translateX.value) || 0;
  const ty = Number(els.translateY.value) || 0;
  const flipX = els.flipX.checked ? -1 : 1;
  const flipY = els.flipY.checked ? -1 : 1;
  const sourceCanvas = imageDataToCanvas(imageData);
  const outputCanvas = document.createElement("canvas");
  outputCanvas.width = imageData.width;
  outputCanvas.height = imageData.height;
  const outCtx = outputCanvas.getContext("2d");
  outCtx.fillStyle = "#ffffff";
  outCtx.fillRect(0, 0, outputCanvas.width, outputCanvas.height);
  outCtx.translate(outputCanvas.width / 2 + tx, outputCanvas.height / 2 + ty);
  outCtx.rotate(angle);
  outCtx.scale(scale * flipX, scale * flipY);
  outCtx.drawImage(sourceCanvas, -imageData.width / 2, -imageData.height / 2);
  return outCtx.getImageData(0, 0, outputCanvas.width, outputCanvas.height);
}

function gaussianRandom() {
  let u = 0;
  let v = 0;
  while (u === 0) u = Math.random();
  while (v === 0) v = Math.random();
  return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
}

function addNoise(imageData) {
  const output = copyImageData(imageData);
  const data = output.data;
  const type = els.noiseType.value;
  const probability = Number(els.noiseProb.value);
  const amount = Number(els.noiseAmount.value);

  for (let i = 0; i < data.length; i += 4) {
    if (Math.random() > probability) {
      continue;
    }

    if (type === "saltpepper") {
      const value = Math.random() < 0.5 ? 0 : 255;
      data[i] = value;
      data[i + 1] = value;
      data[i + 2] = value;
      continue;
    }

    const noise = type === "gaussian"
      ? gaussianRandom() * amount
      : (Math.random() * 2 - 1) * amount;

    data[i] = clamp(data[i] + noise);
    data[i + 1] = clamp(data[i + 1] + noise);
    data[i + 2] = clamp(data[i + 2] + noise);
  }
  return output;
}

function getPixel(data, width, height, x, y, channel) {
  const nx = Math.max(0, Math.min(width - 1, x));
  const ny = Math.max(0, Math.min(height - 1, y));
  return data[(ny * width + nx) * 4 + channel];
}

function convolve(imageData, kernel) {
  const { width, height, data } = imageData;
  const output = new ImageData(width, height);
  const out = output.data;
  const size = Math.sqrt(kernel.length);
  const radius = Math.floor(size / 2);

  for (let y = 0; y < height; y += 1) {
    for (let x = 0; x < width; x += 1) {
      const outIndex = (y * width + x) * 4;
      for (let channel = 0; channel < 3; channel += 1) {
        let sum = 0;
        for (let ky = -radius; ky <= radius; ky += 1) {
          for (let kx = -radius; kx <= radius; kx += 1) {
            const kernelIndex = (ky + radius) * size + (kx + radius);
            sum += getPixel(data, width, height, x + kx, y + ky, channel) * kernel[kernelIndex];
          }
        }
        out[outIndex + channel] = clamp(sum);
      }
      out[outIndex + 3] = data[outIndex + 3];
    }
  }
  return output;
}

function medianFilter(imageData, size) {
  const { width, height, data } = imageData;
  const output = new ImageData(width, height);
  const out = output.data;
  const radius = Math.floor(size / 2);

  for (let y = 0; y < height; y += 1) {
    for (let x = 0; x < width; x += 1) {
      const outIndex = (y * width + x) * 4;
      for (let channel = 0; channel < 3; channel += 1) {
        const values = [];
        for (let ky = -radius; ky <= radius; ky += 1) {
          for (let kx = -radius; kx <= radius; kx += 1) {
            values.push(getPixel(data, width, height, x + kx, y + ky, channel));
          }
        }
        values.sort((a, b) => a - b);
        out[outIndex + channel] = values[Math.floor(values.length / 2)];
      }
      out[outIndex + 3] = data[outIndex + 3];
    }
  }
  return output;
}

function meanKernel(size) {
  return Array(size * size).fill(1 / (size * size));
}

function gaussianKernel(size) {
  const sigma = size / 2.2;
  const radius = Math.floor(size / 2);
  const kernel = [];
  let sum = 0;
  for (let y = -radius; y <= radius; y += 1) {
    for (let x = -radius; x <= radius; x += 1) {
      const value = Math.exp(-(x * x + y * y) / (2 * sigma * sigma));
      kernel.push(value);
      sum += value;
    }
  }
  return kernel.map((value) => value / sum);
}

function applySpatialFilter(imageData) {
  const type = els.spatialType.value;
  const size = Number(els.kernelSize.value);
  if (type === "median") {
    return medianFilter(imageData, size);
  }
  if (type === "mean") {
    return convolve(imageData, meanKernel(size));
  }
  if (type === "gaussian") {
    return convolve(imageData, gaussianKernel(size));
  }
  return convolve(imageData, [
    0, -1, 0,
    -1, 5, -1,
    0, -1, 0
  ]);
}

function resizeToGrayArray(imageData, size) {
  const sourceCanvas = imageDataToCanvas(imageData);
  const small = document.createElement("canvas");
  small.width = size;
  small.height = size;
  const smallCtx = small.getContext("2d", { willReadFrequently: true });
  smallCtx.drawImage(sourceCanvas, 0, 0, size, size);
  const resized = smallCtx.getImageData(0, 0, size, size);
  return grayscaleValues(resized);
}

function fft1d(real, imag, inverse = false) {
  const n = real.length;
  for (let i = 1, j = 0; i < n; i += 1) {
    let bit = n >> 1;
    for (; j & bit; bit >>= 1) {
      j ^= bit;
    }
    j ^= bit;
    if (i < j) {
      [real[i], real[j]] = [real[j], real[i]];
      [imag[i], imag[j]] = [imag[j], imag[i]];
    }
  }

  for (let len = 2; len <= n; len <<= 1) {
    const angle = (inverse ? 2 : -2) * Math.PI / len;
    const wLenReal = Math.cos(angle);
    const wLenImag = Math.sin(angle);
    for (let i = 0; i < n; i += len) {
      let wReal = 1;
      let wImag = 0;
      for (let j = 0; j < len / 2; j += 1) {
        const uReal = real[i + j];
        const uImag = imag[i + j];
        const vReal = real[i + j + len / 2] * wReal - imag[i + j + len / 2] * wImag;
        const vImag = real[i + j + len / 2] * wImag + imag[i + j + len / 2] * wReal;

        real[i + j] = uReal + vReal;
        imag[i + j] = uImag + vImag;
        real[i + j + len / 2] = uReal - vReal;
        imag[i + j + len / 2] = uImag - vImag;

        const nextReal = wReal * wLenReal - wImag * wLenImag;
        wImag = wReal * wLenImag + wImag * wLenReal;
        wReal = nextReal;
      }
    }
  }

  if (inverse) {
    for (let i = 0; i < n; i += 1) {
      real[i] /= n;
      imag[i] /= n;
    }
  }
}

function fft2d(real, imag, size, inverse = false) {
  const rowReal = new Float64Array(size);
  const rowImag = new Float64Array(size);

  for (let y = 0; y < size; y += 1) {
    const offset = y * size;
    for (let x = 0; x < size; x += 1) {
      rowReal[x] = real[offset + x];
      rowImag[x] = imag[offset + x];
    }
    fft1d(rowReal, rowImag, inverse);
    for (let x = 0; x < size; x += 1) {
      real[offset + x] = rowReal[x];
      imag[offset + x] = rowImag[x];
    }
  }

  const colReal = new Float64Array(size);
  const colImag = new Float64Array(size);
  for (let x = 0; x < size; x += 1) {
    for (let y = 0; y < size; y += 1) {
      const index = y * size + x;
      colReal[y] = real[index];
      colImag[y] = imag[index];
    }
    fft1d(colReal, colImag, inverse);
    for (let y = 0; y < size; y += 1) {
      const index = y * size + x;
      real[index] = colReal[y];
      imag[index] = colImag[y];
    }
  }
}

function drawSpectrum(real, imag, size) {
  els.spectrumCanvas.width = size;
  els.spectrumCanvas.height = size;
  const output = ctx.spectrum.createImageData(size, size);
  let max = 0;
  const magnitude = new Float64Array(size * size);
  for (let i = 0; i < real.length; i += 1) {
    const value = Math.log(1 + Math.hypot(real[i], imag[i]));
    magnitude[i] = value;
    if (value > max) max = value;
  }
  for (let i = 0; i < magnitude.length; i += 1) {
    const value = clamp((magnitude[i] / Math.max(1, max)) * 255);
    const j = i * 4;
    output.data[j] = value;
    output.data[j + 1] = value;
    output.data[j + 2] = value;
    output.data[j + 3] = 255;
  }
  ctx.spectrum.putImageData(output, 0, 0);
}

function applyFrequencyFilter(imageData) {
  const size = Number(els.fftSize.value);
  const cutoff = Number(els.cutoff.value);
  const type = els.frequencyType.value;
  const gray = resizeToGrayArray(imageData, size);
  const real = new Float64Array(size * size);
  const imag = new Float64Array(size * size);

  for (let y = 0; y < size; y += 1) {
    for (let x = 0; x < size; x += 1) {
      const index = y * size + x;
      real[index] = gray[index] * ((x + y) % 2 === 0 ? 1 : -1);
    }
  }

  fft2d(real, imag, size, false);
  drawSpectrum(real, imag, size);

  const center = size / 2;
  for (let y = 0; y < size; y += 1) {
    for (let x = 0; x < size; x += 1) {
      const radius = Math.hypot(x - center, y - center);
      const keep = type === "lowpass" ? radius <= cutoff : radius >= cutoff;
      if (!keep) {
        const index = y * size + x;
        real[index] = 0;
        imag[index] = 0;
      }
    }
  }

  fft2d(real, imag, size, true);
  const output = new ImageData(size, size);
  for (let y = 0; y < size; y += 1) {
    for (let x = 0; x < size; x += 1) {
      const index = y * size + x;
      const sign = (x + y) % 2 === 0 ? 1 : -1;
      const value = clamp(real[index] * sign);
      const j = index * 4;
      output.data[j] = value;
      output.data[j + 1] = value;
      output.data[j + 2] = value;
      output.data[j + 3] = 255;
    }
  }
  return output;
}

function bindRange(input, output, formatter) {
  const update = () => {
    output.textContent = formatter(input.value);
  };
  input.addEventListener("input", update);
  update();
}

els.imageInput.addEventListener("change", (event) => {
  const file = event.target.files[0];
  if (!file) return;
  const image = new Image();
  image.onload = () => loadImageFromElement(image, file.name);
  image.src = URL.createObjectURL(file);
});

els.sampleBtn.addEventListener("click", createSampleImage);

els.resetBtn.addEventListener("click", () => {
  if (!ensureImage()) return;
  state.currentImageData = copyImageData(state.originalImageData);
  putImageDataToCanvas(els.resultCanvas, ctx.result, state.currentImageData);
  drawHistogram(state.currentImageData);
  clearSpectrum();
  setMethod("重置会把处理结果恢复为原始图像，便于重新选择参数进行实验。");
  setStatus("已恢复到原始图像。");
});

els.downloadBtn.addEventListener("click", () => {
  if (!ensureImage()) return;
  const link = document.createElement("a");
  link.download = `${state.fileName}-result.png`;
  link.href = els.resultCanvas.toDataURL("image/png");
  link.click();
});

els.grayBtn.addEventListener("click", () => {
  const source = getSourceImageData();
  if (!source) return;
  commitResult(toGrayImageData(source), "已完成灰度化。");
  setMethod("灰度化使用 Gray = 0.299R + 0.587G + 0.114B，这种加权方式符合人眼对绿色更敏感、对蓝色较不敏感的视觉特性。");
});

els.equalizeBtn.addEventListener("click", () => {
  const source = getSourceImageData();
  if (!source) return;
  commitResult(equalizeHistogram(source), "已完成直方图均衡化。");
  setMethod("直方图均衡化先统计灰度直方图，再计算累计分布函数 CDF，把原灰度映射为 round((CDF - CDFmin) / (像素总数 - CDFmin) × 255)，从而扩展灰度动态范围。");
});

els.contrastBtn.addEventListener("click", () => {
  const source = getSourceImageData();
  if (!source) return;
  const brightness = Number(els.brightness.value);
  const contrast = Number(els.contrast.value);
  commitResult(enhanceContrast(source, brightness, contrast), "已完成亮度/对比度增强。");
  setMethod("参数增强先转灰度，再用 newGray = contrast × (gray - 128) + 128 + brightness 调整。contrast 控制灰度离 128 的距离，brightness 控制整体明暗偏移。");
});

els.stretchBtn.addEventListener("click", () => {
  const source = getSourceImageData();
  if (!source) return;
  commitResult(stretchContrast(source), "已完成线性对比度拉伸。");
  setMethod("线性拉伸先找到图像最小灰度 min 与最大灰度 max，再用 (gray - min) / (max - min) × 255 映射到完整 0-255 范围。");
});

els.geoBtn.addEventListener("click", () => {
  const source = getSourceImageData();
  if (!source) return;
  commitResult(applyGeometry(source), "已完成几何变换。");
  setMethod("几何变换使用 Canvas 变换矩阵完成：先把坐标原点移动到图像中心，再依次进行平移、旋转、缩放和翻转，最后把源图绘制回输出画布。");
});

els.noiseBtn.addEventListener("click", () => {
  const source = getSourceImageData();
  if (!source) return;
  const typeName = els.noiseType.selectedOptions[0].textContent;
  commitResult(addNoise(source), `已添加${typeName}。`);
  setMethod("加噪时按概率选择像素：椒盐噪声把像素随机置为 0 或 255；高斯噪声使用 Box-Muller 方法生成正态随机数；均匀噪声在指定强度范围内随机扰动像素值。");
});

els.spatialBtn.addEventListener("click", () => {
  const source = getSourceImageData();
  if (!source) return;
  const typeName = els.spatialType.selectedOptions[0].textContent;
  commitResult(applySpatialFilter(source), `已完成${typeName}。`);
  setMethod("空域滤波直接在像素邻域上运算：均值/高斯/锐化使用卷积模板，中值滤波对邻域像素排序后取中位数，对椒盐噪声尤其有效。");
});

els.frequencyBtn.addEventListener("click", () => {
  const source = getSourceImageData();
  if (!source) return;
  setStatus("正在进行二维 FFT 频域滤波，256 × 256 时可能需要稍等。");
  window.setTimeout(() => {
    const result = applyFrequencyFilter(source);
    const typeName = els.frequencyType.selectedOptions[0].textContent;
    commitResult(result, `已完成${typeName}，输出为 FFT 尺寸的灰度结果。`);
    setMethod("频域滤波先把图像缩放为 2 的幂尺寸并转灰度，乘以 (-1)^(x+y) 把低频移到频谱中心；随后做二维 FFT，根据截止半径保留低频或高频，再通过逆 FFT 重建图像。");
  }, 20);
});

bindRange(els.brightness, els.brightnessValue, (value) => value);
bindRange(els.contrast, els.contrastValue, (value) => Number(value).toFixed(2));
bindRange(els.rotate, els.rotateValue, (value) => `${value}°`);
bindRange(els.scale, els.scaleValue, (value) => Number(value).toFixed(2));
bindRange(els.noiseProb, els.noiseProbValue, (value) => Number(value).toFixed(2));
bindRange(els.noiseAmount, els.noiseAmountValue, (value) => value);
bindRange(els.cutoff, els.cutoffValue, (value) => value);

clearSpectrum();
drawHistogram(new ImageData(1, 1));
