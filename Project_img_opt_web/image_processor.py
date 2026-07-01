"""
图像美化处理模块 - Image Beautification Processor
提供10个可组合的美化步骤，支持不同图像类型的策略配置
"""

import numpy as np
from PIL import Image, ImageFilter, ImageEnhance, ImageOps
from scipy import ndimage
from typing import List, Dict, Tuple, Optional
import io


class ImageBeautifier:
    """图像美化引擎"""

    # 图像类型定义及对应的默认美化步骤配置
    IMAGE_TYPES = {
        'portrait': {
            'name': '人物',
            'icon': '👤',
            'description': '适合人像照片，重点优化肤色和面部细节',
            'default_steps': {
                'white_balance': 70,    # 白平衡强度
                'exposure': 60,         # 曝光优化强度
                'contrast': 50,         # 对比度增强强度
                'color_enhance': 40,    # 色彩增强强度
                'sharpen': 30,          # 锐化强度
                'denoise': 60,          # 降噪强度
                'skin_smooth': 70,      # 人像美颜强度
                'sky_enhance': 0,       # 天空增强强度 (人物照不需要)
                'vignette': 50,         # 暗角强度
                'color_grading': 30,    # 色彩分级强度
            }
        },
        'landscape': {
            'name': '风景',
            'icon': '🏔️',
            'description': '适合自然风光，重点增强天空、绿植和层次感',
            'default_steps': {
                'white_balance': 80,
                'exposure': 60,
                'contrast': 70,
                'color_enhance': 70,
                'sharpen': 60,
                'denoise': 40,
                'skin_smooth': 0,
                'sky_enhance': 75,
                'vignette': 40,
                'color_grading': 60,
            }
        },
        'animal': {
            'name': '动物',
            'icon': '🐾',
            'description': '适合动物照片，突出毛发细节和自然色彩',
            'default_steps': {
                'white_balance': 70,
                'exposure': 55,
                'contrast': 55,
                'color_enhance': 45,
                'sharpen': 70,
                'denoise': 50,
                'skin_smooth': 0,
                'sky_enhance': 0,
                'vignette': 35,
                'color_grading': 20,
            }
        },
        'flower': {
            'name': '花卉',
            'icon': '🌺',
            'description': '适合花卉植物，突出花瓣色彩和纹理细节',
            'default_steps': {
                'white_balance': 60,
                'exposure': 50,
                'contrast': 55,
                'color_enhance': 80,
                'sharpen': 70,
                'denoise': 35,
                'skin_smooth': 0,
                'sky_enhance': 0,
                'vignette': 55,
                'color_grading': 40,
            }
        },
        'architecture': {
            'name': '建筑',
            'icon': '🏛️',
            'description': '适合建筑摄影，强化几何线条和透视感',
            'default_steps': {
                'white_balance': 60,
                'exposure': 55,
                'contrast': 75,
                'color_enhance': 35,
                'sharpen': 80,
                'denoise': 30,
                'skin_smooth': 0,
                'sky_enhance': 50,
                'vignette': 45,
                'color_grading': 25,
            }
        },
        'food': {
            'name': '食物',
            'icon': '🍽️',
            'description': '适合美食摄影，增强暖色调和食欲感',
            'default_steps': {
                'white_balance': 65,
                'exposure': 60,
                'contrast': 50,
                'color_enhance': 75,
                'sharpen': 65,
                'denoise': 35,
                'skin_smooth': 0,
                'sky_enhance': 0,
                'vignette': 50,
                'color_grading': 75,    # 暖色调
            }
        },
        'night': {
            'name': '夜景',
            'icon': '🌃',
            'description': '适合夜间拍摄，重点降噪和提升暗部细节',
            'default_steps': {
                'white_balance': 50,
                'exposure': 75,
                'contrast': 65,
                'color_enhance': 45,
                'sharpen': 40,
                'denoise': 90,
                'skin_smooth': 0,
                'sky_enhance': 0,
                'vignette': 20,
                'color_grading': 40,
            }
        },
        'default': {
            'name': '智能通用',
            'icon': '✨',
            'description': '自动识别场景，应用通用美化方案',
            'default_steps': {
                'white_balance': 65,
                'exposure': 55,
                'contrast': 60,
                'color_enhance': 50,
                'sharpen': 50,
                'denoise': 40,
                'skin_smooth': 0,
                'sky_enhance': 30,
                'vignette': 35,
                'color_grading': 35,
            }
        }
    }

    # 美化步骤定义
    STEPS_INFO = {
        'white_balance':    {'name': '自动白平衡',   'icon': '🎨', 'desc': '修正色偏，还原真实色彩'},
        'exposure':         {'name': '自动曝光',     'icon': '☀️', 'desc': '优化画面亮度分布'},
        'contrast':         {'name': '对比度增强',   'icon': '◐',  'desc': '提升画面层次和立体感'},
        'color_enhance':    {'name': '色彩增强',     'icon': '🌈', 'desc': '提升色彩饱和度和鲜艳度'},
        'sharpen':          {'name': '智能锐化',     'icon': '🔍', 'desc': '增强边缘和纹理细节'},
        'denoise':          {'name': '智能降噪',     'icon': '🧹', 'desc': '减少噪点，保留细节'},
        'skin_smooth':      {'name': '人像美颜',     'icon': '💆', 'desc': '皮肤柔化，面部提亮'},
        'sky_enhance':      {'name': '天空增强',     'icon': '☁️', 'desc': '增强天空蓝色和云层层次'},
        'vignette':         {'name': '暗角效果',     'icon': '🔲', 'desc': '添加边缘暗角，突出主体'},
        'color_grading':    {'name': '色彩分级',     'icon': '🎬', 'desc': '调整整体色调氛围'},
    }

    # 滤镜定义
    FILTERS = {
        'vintage_film': {
            'name': '复古胶片', 'icon': '📷',
            'desc': '暖黄色调，轻微褪色，模拟胶片质感',
            'category': '复古',
        },
        'japanese_fresh': {
            'name': '日系清新', 'icon': '🌸',
            'desc': '高亮低饱和，清新通透的日系风格',
            'category': '清新',
        },
        'classic_bw': {
            'name': '黑白经典', 'icon': '🖤',
            'desc': '丰富层次的黑白影调，突出光影结构',
            'category': '经典',
        },
        'cinematic': {
            'name': '电影质感', 'icon': '🎬',
            'desc': '青橙色调，模拟好莱坞电影色彩',
            'category': '风格',
        },
        'golden_hour': {
            'name': '暖阳午后', 'icon': '🌅',
            'desc': '温暖金色阳光，黄昏般的柔美光影',
            'category': '氛围',
        },
        'cool_blue': {
            'name': '冷调蓝系', 'icon': '❄️',
            'desc': '清冷蓝调，干净利落的现代风格',
            'category': '风格',
        },
        'faded_memory': {
            'name': '褪色记忆', 'icon': '📖',
            'desc': '低饱和褪色感，怀旧老照片氛围',
            'category': '复古',
        },
        'vivid_pop': {
            'name': '鲜艳浓郁', 'icon': '🎨',
            'desc': '高饱和高对比，色彩冲击力强',
            'category': '鲜艳',
        },
        'moody_dark': {
            'name': '暗调情绪', 'icon': '🌑',
            'desc': '深沉暗调，电影感低调情绪风格',
            'category': '氛围',
        },
        'fresh_green': {
            'name': '清新绿调', 'icon': '🌿',
            'desc': '增强自然绿色，清新森林系风格',
            'category': '清新',
        },
    }

    def __init__(self):
        pass

    @staticmethod
    def get_image_types():
        """获取所有图像类型信息"""
        return {k: {
            'name': v['name'],
            'icon': v['icon'],
            'description': v['description'],
            'default_steps': v['default_steps']
        } for k, v in ImageBeautifier.IMAGE_TYPES.items()}

    @staticmethod
    def get_steps_info():
        """获取所有美化步骤信息"""
        return ImageBeautifier.STEPS_INFO

    @staticmethod
    def get_filters():
        """获取所有滤镜信息"""
        return ImageBeautifier.FILTERS

    @staticmethod
    def pil_to_numpy(img: Image.Image) -> np.ndarray:
        """PIL Image 转 numpy array (RGB, float32, 0-1)"""
        if img.mode == 'RGBA':
            img = img.convert('RGB')
        elif img.mode == 'L':
            img = img.convert('RGB')
        elif img.mode != 'RGB':
            img = img.convert('RGB')
        arr = np.array(img, dtype=np.float32) / 255.0
        return arr

    @staticmethod
    def numpy_to_pil(arr: np.ndarray) -> Image.Image:
        """numpy array 转 PIL Image"""
        arr = np.clip(arr, 0.0, 1.0)
        arr = (arr * 255).astype(np.uint8)
        return Image.fromarray(arr, 'RGB')

    # ==================== 美化步骤实现 ====================

    def step_white_balance(self, img_arr: np.ndarray, strength: float) -> np.ndarray:
        """
        自动白平衡 - 基于灰度世界假设
        通过缩放各通道使均值接近，消除色偏
        """
        if strength <= 0:
            return img_arr

        # 灰度世界算法：各通道均值应相等
        means = np.mean(img_arr, axis=(0, 1))
        gray_mean = np.mean(means)

        # 计算各通道增益
        gains = np.ones(3)
        for i in range(3):
            if means[i] > 0.01:
                gains[i] = gray_mean / means[i]

        # 限制增益范围，避免过度校正
        gains = np.clip(gains, 0.6, 1.8)

        # 应用增益，按强度插值
        result = img_arr.copy()
        for i in range(3):
            adjusted = img_arr[:, :, i] * gains[i]
            result[:, :, i] = (1 - strength) * img_arr[:, :, i] + strength * adjusted

        return result

    def step_exposure(self, img_arr: np.ndarray, strength: float) -> np.ndarray:
        """
        自动曝光优化 - 基于亮度直方图的Gamma校正
        """
        if strength <= 0:
            return img_arr

        # 计算感知亮度 (ITU-R BT.601)
        luminance = 0.299 * img_arr[:, :, 0] + 0.587 * img_arr[:, :, 1] + 0.114 * img_arr[:, :, 2]

        # 目标亮度：中灰 (0.5)
        median_lum = np.median(luminance)

        if median_lum < 0.01:
            return img_arr

        # 计算gamma值
        # median < 0.5 → gamma < 1 → 提亮
        # median > 0.5 → gamma > 1 → 压暗
        target = 0.5
        gamma = np.log(target) / np.log(max(median_lum, 0.001))
        gamma = np.clip(gamma, 0.5, 2.0)

        # 应用gamma校正
        adjusted = np.power(img_arr, gamma)
        result = (1 - strength) * img_arr + strength * adjusted

        return result

    def step_contrast(self, img_arr: np.ndarray, strength: float) -> np.ndarray:
        """
        对比度增强 - S曲线调整
        """
        if strength <= 0:
            return img_arr

        # 使用sigmoid曲线增强对比度
        # centered at 0.5
        x = (img_arr - 0.5) * (1 + strength * 3)
        result = 1.0 / (1.0 + np.exp(-x))
        result = np.clip(result, 0.0, 1.0)
        result = (1 - strength * 0.5) * img_arr + (strength * 0.5) * result

        return result

    def step_color_enhance(self, img_arr: np.ndarray, strength: float) -> np.ndarray:
        """
        色彩增强 - HSV空间饱和度提升
        """
        if strength <= 0:
            return img_arr

        # 转换到HSV
        img_pil = self.numpy_to_pil(img_arr)
        enhancer = ImageEnhance.Color(img_pil)
        factor = 1.0 + strength * 0.8  # 0.8倍饱和度上限
        enhanced = enhancer.enhance(factor)
        enhanced_arr = self.pil_to_numpy(enhanced)

        # 按强度混合
        result = (1 - strength) * img_arr + strength * enhanced_arr
        return result

    def step_sharpen(self, img_arr: np.ndarray, strength: float) -> np.ndarray:
        """
        智能锐化 - Unsharp Mask算法
        """
        if strength <= 0:
            return img_arr

        img_pil = self.numpy_to_pil(img_arr)
        img_np = (img_arr * 255).astype(np.uint8)

        # 应用于每个通道
        result_np = np.zeros_like(img_np)
        for c in range(3):
            channel = img_np[:, :, c].astype(np.float32)

            # 高斯模糊
            blurred = ndimage.gaussian_filter(channel, sigma=1.5)

            # Unsharp mask: original + amount * (original - blurred)
            mask = channel - blurred
            sharpened = channel + strength * 2.5 * mask

            sharpened = np.clip(sharpened, 0, 255)
            result_np[:, :, c] = sharpened

        result_arr = result_np.astype(np.float32) / 255.0
        result = (1 - strength) * img_arr + strength * result_arr
        return result

    def step_denoise(self, img_arr: np.ndarray, strength: float) -> np.ndarray:
        """
        智能降噪 - YCbCr空间分离降噪，杜绝伪色
        亮度通道适度降噪，色度通道保守处理，避免颜色渗出
        """
        if strength <= 0:
            return img_arr

        # ---- 1. RGB → YCbCr ----
        r, g, b = img_arr[:, :, 0], img_arr[:, :, 1], img_arr[:, :, 2]

        # ITU-R BT.601 标准矩阵
        y  =  0.29900 * r + 0.58700 * g + 0.11400 * b
        cb = -0.16874 * r - 0.33126 * g + 0.50000 * b + 0.5
        cr =  0.50000 * r - 0.41869 * g - 0.08131 * b + 0.5

        # ---- 2. 亮度通道：适度降噪（人眼对亮度噪声敏感） ----
        luma_sigma = strength * 1.5
        y_blurred = ndimage.gaussian_filter(y, sigma=max(0.5, luma_sigma))

        # ---- 3. 色度通道：极为保守的降噪（核心！防止伪色） ----
        # 色度通道的高斯模糊是伪色的根源 → 仅使用 25% 强度
        chroma_strength = strength * 0.25
        if chroma_strength > 0.001:
            chroma_sigma = max(0.3, chroma_strength * 0.8)
            cb_blurred = ndimage.gaussian_filter(cb, sigma=chroma_sigma)
            cr_blurred = ndimage.gaussian_filter(cr, sigma=chroma_sigma)
        else:
            cb_blurred = cb
            cr_blurred = cr

        # ---- 4. 混合 ----
        y_out  = (1.0 - strength) * y  + strength * y_blurred
        cb_out = (1.0 - chroma_strength) * cb + chroma_strength * cb_blurred
        cr_out = (1.0 - chroma_strength) * cr + chroma_strength * cr_blurred

        # ---- 5. YCbCr → RGB ----
        r_out = y_out + 1.40200 * (cr_out - 0.5)
        g_out = y_out - 0.34414 * (cb_out - 0.5) - 0.71414 * (cr_out - 0.5)
        b_out = y_out + 1.77200 * (cb_out - 0.5)

        result = np.stack([
            np.clip(r_out, 0.0, 1.0),
            np.clip(g_out, 0.0, 1.0),
            np.clip(b_out, 0.0, 1.0),
        ], axis=-1)

        return result

    def step_skin_smooth(self, img_arr: np.ndarray, strength: float) -> np.ndarray:
        """
        人像美颜 - 肤色检测 + 双边滤波柔化
        """
        if strength <= 0:
            return img_arr

        # 肤色检测 (在RGB空间中)
        r, g, b = img_arr[:, :, 0], img_arr[:, :, 1], img_arr[:, :, 2]

        # 肤色范围检测 (简化版，适用于常见肤色)
        skin_mask = (
            (r > 0.35) & (g > 0.2) & (b > 0.15) &
            (r > g) & (g > b) &
            ((r - g) > 0.05) & ((r - b) > 0.1) &
            (r < 0.95) & (g < 0.85)
        ).astype(np.float32)

        # 对肤色区域进行高斯模糊
        img_np = (img_arr * 255).astype(np.uint8)
        sigma = strength * 4.0
        blurred_np = np.zeros_like(img_np)

        for c in range(3):
            blurred_np[:, :, c] = ndimage.gaussian_filter(
                img_np[:, :, c].astype(np.float32), sigma=sigma
            )

        blurred_arr = blurred_np.astype(np.float32) / 255.0

        # 肤色区域：应用模糊 + 轻微提亮
        skin_mask_3ch = np.stack([skin_mask] * 3, axis=-1)
        brighten = np.clip(blurred_arr * 1.05, 0.0, 1.0)

        # 按肤色遮罩混合
        result = img_arr.copy()
        result = result * (1 - skin_mask_3ch * strength) + brighten * skin_mask_3ch * strength

        return result

    def step_sky_enhance(self, img_arr: np.ndarray, strength: float) -> np.ndarray:
        """
        天空增强 - 检测图像上方蓝色区域并增强
        """
        if strength <= 0:
            return img_arr

        h, w = img_arr.shape[:2]

        # 只处理图像上方60%区域 (天空通常在上方)
        sky_region = img_arr[:int(h * 0.6), :, :]

        r, g, b = sky_region[:, :, 0], sky_region[:, :, 1], sky_region[:, :, 2]

        # 检测蓝色天空区域
        sky_mask = (
            (b > 0.3) & (b > r) & (b > g * 0.85) &
            ((b - r) > 0.05) & ((b - g) > 0.02)
        ).astype(np.float32)

        # 增强蓝色通道 + 轻微压暗
        enhanced = sky_region.copy()
        enhanced[:, :, 2] = np.clip(enhanced[:, :, 2] * 1.15, 0.0, 1.0)  # 增强蓝色
        enhanced = np.clip(enhanced * 0.95, 0.0, 1.0)  # 轻微压暗增加层次

        # 按遮罩混合
        sky_mask_3ch = np.stack([sky_mask] * 3, axis=-1)
        result = img_arr.copy()
        result[:int(h * 0.6), :, :] = (
            result[:int(h * 0.6), :, :] * (1 - sky_mask_3ch * strength) +
            enhanced * sky_mask_3ch * strength
        )

        return result

    def step_vignette(self, img_arr: np.ndarray, strength: float) -> np.ndarray:
        """
        暗角效果 - 径向渐变边缘压暗
        """
        if strength <= 0:
            return img_arr

        h, w = img_arr.shape[:2]

        # 创建径向渐变
        y, x = np.ogrid[:h, :w]
        cx, cy = w / 2, h / 2

        # 椭圆距离
        dist = np.sqrt(((x - cx) / (w / 2)) ** 2 + ((y - cy) / (h / 2)) ** 2)

        # 暗角遮罩：中心亮，边缘暗
        vignette_mask = 1.0 - np.clip((dist - 0.4) / 0.6, 0.0, 1.0) * strength * 0.5
        vignette_mask = vignette_mask[:, :, np.newaxis]

        # 应用暗角
        result = img_arr * vignette_mask

        return result

    def step_color_grading(self, img_arr: np.ndarray, strength: float) -> np.ndarray:
        """
        色彩分级 - 暖色调/电影色调调整
        """
        if strength <= 0:
            return img_arr

        # 冷暖色调偏移
        # 暖色调：增强红、减弱蓝
        # 冷色调：减弱红、增强蓝
        # 这里使用微暖色调作为默认

        result = img_arr.copy()

        # 对阴影加暖 (提升红色，降低蓝色)
        luminance = 0.299 * img_arr[:, :, 0] + 0.587 * img_arr[:, :, 1] + 0.114 * img_arr[:, :, 2]

        # 在阴影区域加暖色调
        shadow_mask = np.clip(1.0 - luminance * 1.5, 0.0, 1.0)
        highlight_mask = np.clip((luminance - 0.5) * 2, 0.0, 0.6)

        # 阴影偏暖，高光偏冷
        warm_amount = strength * 0.08
        cool_amount = strength * 0.04

        for c in range(3):
            warm_shift = shadow_mask * (warm_amount if c == 0 else (-warm_amount * 0.3 if c == 2 else 0))
            cool_shift = highlight_mask * (cool_amount if c == 2 else (-cool_amount * 0.3 if c == 0 else 0))
            result[:, :, c] = np.clip(result[:, :, c] + warm_shift + cool_shift, 0.0, 1.0)

        # 增加整体对比度的微妙调整
        result = np.clip(result, 0.0, 1.0)

        return result

    # ==================== 滤镜实现 ====================

    def _luminance(self, img_arr: np.ndarray) -> np.ndarray:
        """计算感知亮度图"""
        return 0.299 * img_arr[:, :, 0] + 0.587 * img_arr[:, :, 1] + 0.114 * img_arr[:, :, 2]

    def _lift_blacks(self, img_arr: np.ndarray, amount: float) -> np.ndarray:
        """提升黑位（褪色/淡化效果）"""
        lum = self._luminance(img_arr)
        lift = amount * 0.15 * (1.0 - lum[:, :, np.newaxis])
        return np.clip(img_arr + lift, 0.0, 1.0)

    def _crush_blacks(self, img_arr: np.ndarray, amount: float) -> np.ndarray:
        """压暗黑位（增加对比度和暗调感）"""
        result = img_arr.copy()
        gamma = 1.0 + amount * 0.8
        result = np.power(np.clip(result, 0.0, 1.0), gamma)
        return np.clip(result, 0.0, 1.0)

    def _color_tint(self, img_arr: np.ndarray, r_mul: float, g_mul: float, b_mul: float) -> np.ndarray:
        """全局色调乘法偏移"""
        result = img_arr.copy()
        result[:, :, 0] = np.clip(result[:, :, 0] * r_mul, 0.0, 1.0)
        result[:, :, 1] = np.clip(result[:, :, 1] * g_mul, 0.0, 1.0)
        result[:, :, 2] = np.clip(result[:, :, 2] * b_mul, 0.0, 1.0)
        return result

    def _split_toning(self, img_arr: np.ndarray,
                      shadow_rgb: Tuple[float, float, float],
                      highlight_rgb: Tuple[float, float, float],
                      strength: float) -> np.ndarray:
        """分离色调：阴影和高光分别上色"""
        lum = self._luminance(img_arr)
        # 阴影遮罩 (暗部)
        shadow_mask = np.clip(1.0 - lum * 2.0, 0.0, 1.0)[:, :, np.newaxis]
        # 高光遮罩 (亮部)
        highlight_mask = np.clip((lum - 0.5) * 2.0, 0.0, 1.0)[:, :, np.newaxis]

        result = img_arr.copy()
        shadow_tint = np.array(shadow_rgb, dtype=np.float32).reshape(1, 1, 3)
        highlight_tint = np.array(highlight_rgb, dtype=np.float32).reshape(1, 1, 3)

        result = result * (1.0 - shadow_mask * strength * 0.5) + \
                 (result * shadow_tint) * (shadow_mask * strength * 0.5)
        result = result * (1.0 - highlight_mask * strength * 0.4) + \
                 (result * highlight_tint) * (highlight_mask * strength * 0.4)

        return np.clip(result, 0.0, 1.0)

    # --- 滤镜1: 复古胶片 ---
    def apply_filter_vintage_film(self, img_arr: np.ndarray) -> np.ndarray:
        """复古胶片 - 暖黄色调 + 褪色 + 柔和对比"""
        # 暖色调：增红减蓝
        result = self._color_tint(img_arr, 1.08, 1.02, 0.88)
        # 轻微提升黑位（褪色感）
        result = self._lift_blacks(result, 0.4)
        # 降低整体饱和度
        from PIL import ImageEnhance
        pil_img = self.numpy_to_pil(result)
        enhancer = ImageEnhance.Color(pil_img)
        pil_img = enhancer.enhance(0.75)
        result = self.pil_to_numpy(pil_img)
        # 暖色阴影分离色调
        result = self._split_toning(result, (0.15, 0.08, 0.0), (0.05, 0.03, -0.03), 0.6)
        # 轻微暗角
        result = self.step_vignette(result, 0.3)
        return result

    # --- 滤镜2: 日系清新 ---
    def apply_filter_japanese_fresh(self, img_arr: np.ndarray) -> np.ndarray:
        """日系清新 - 过曝 + 低饱和 + 青蓝高光"""
        # 整体提亮
        result = np.power(np.clip(img_arr, 0.0, 1.0), 0.85)
        # 降低对比度：提升黑位
        result = self._lift_blacks(result, 0.5)
        # 降低饱和度
        from PIL import ImageEnhance
        pil_img = self.numpy_to_pil(result)
        enhancer = ImageEnhance.Color(pil_img)
        pil_img = enhancer.enhance(0.6)
        result = self.pil_to_numpy(pil_img)
        # 冷调高光 (青蓝色)
        result = self._split_toning(result, (0.0, 0.0, 0.02), (-0.03, 0.0, 0.06), 0.5)
        # 轻微蓝色偏移
        result = self._color_tint(result, 0.97, 1.0, 1.04)
        return result

    # --- 滤镜3: 黑白经典 ---
    def apply_filter_classic_bw(self, img_arr: np.ndarray) -> np.ndarray:
        """黑白经典 - 通道混合 + 高对比 + 暖色微染"""
        lum = self._luminance(img_arr)
        # 增加对比度
        lum = (lum - 0.5) * 1.4 + 0.5
        lum = np.clip(lum, 0.0, 1.0)
        # 增加暗部细节: S曲线
        lum = np.power(np.clip(lum, 0.0, 1.0), 1.1)
        # 轻微暖色染色 (硒色调)
        r = np.clip(lum * 1.04, 0.0, 1.0)
        g = lum
        b = np.clip(lum * 0.94, 0.0, 1.0)
        result = np.stack([r, g, b], axis=-1)
        # 暗角
        result = self.step_vignette(result, 0.4)
        return result

    # --- 滤镜4: 电影质感 ---
    def apply_filter_cinematic(self, img_arr: np.ndarray) -> np.ndarray:
        """电影质感 - 青橙调色 + 高对比 + 暗角"""
        # 分离色调：阴影青色，高光橙色
        result = self._split_toning(img_arr, (0.0, 0.06, 0.12), (0.10, 0.04, -0.08), 0.8)
        # 增强对比度
        result = (result - 0.5) * 1.25 + 0.5
        result = np.clip(result, 0.0, 1.0)
        # 微降饱和度
        from PIL import ImageEnhance
        pil_img = self.numpy_to_pil(result)
        enhancer = ImageEnhance.Color(pil_img)
        pil_img = enhancer.enhance(0.85)
        result = self.pil_to_numpy(pil_img)
        # 压暗黑位
        result = self._crush_blacks(result, 0.3)
        # 强暗角
        result = self.step_vignette(result, 0.6)
        return result

    # --- 滤镜5: 暖阳午后 ---
    def apply_filter_golden_hour(self, img_arr: np.ndarray) -> np.ndarray:
        """暖阳午后 - 金色暖调 + 柔光 + 低对比"""
        # 强暖色调
        result = self._color_tint(img_arr, 1.10, 1.03, 0.80)
        # 提升高光（模拟过曝阳光）
        lum = self._luminance(result)
        highlight_boost = np.clip(lum - 0.55, 0.0, 0.3)[:, :, np.newaxis]
        result = np.clip(result + highlight_boost * 0.3, 0.0, 1.0)
        # 暖色高光
        result = self._split_toning(result, (0.08, 0.04, -0.05), (0.12, 0.08, -0.08), 0.7)
        # 柔化（轻微模糊混合模拟柔光）
        from scipy import ndimage
        soft = np.zeros_like(result)
        for c in range(3):
            soft[:, :, c] = ndimage.gaussian_filter(result[:, :, c], sigma=3.0)
        result = result * 0.85 + soft * 0.15
        return result

    # --- 滤镜6: 冷调蓝系 ---
    def apply_filter_cool_blue(self, img_arr: np.ndarray) -> np.ndarray:
        """冷调蓝系 - 蓝调偏移 + 高清晰 + 降饱和"""
        # 蓝色色调偏移
        result = self._color_tint(img_arr, 0.92, 0.98, 1.08)
        # 分离色调：阴影深蓝，高光清冷
        result = self._split_toning(result, (-0.04, -0.02, 0.10), (-0.02, 0.0, 0.06), 0.7)
        # 轻微增加对比度
        result = (result - 0.5) * 1.15 + 0.5
        result = np.clip(result, 0.0, 1.0)
        # 微降饱和度
        from PIL import ImageEnhance
        pil_img = self.numpy_to_pil(result)
        enhancer = ImageEnhance.Color(pil_img)
        pil_img = enhancer.enhance(0.8)
        result = self.pil_to_numpy(pil_img)
        return result

    # --- 滤镜7: 褪色记忆 ---
    def apply_filter_faded_memory(self, img_arr: np.ndarray) -> np.ndarray:
        """褪色记忆 - 大幅度黑位提升 + 低饱和 + 暖色褪色"""
        # 强褪色：大幅提升黑位
        result = self._lift_blacks(img_arr, 0.8)
        # 降低对比度
        result = (result - 0.5) * 0.7 + 0.5
        result = np.clip(result, 0.0, 1.0)
        # 大幅降低饱和度
        from PIL import ImageEnhance
        pil_img = self.numpy_to_pil(result)
        enhancer = ImageEnhance.Color(pil_img)
        pil_img = enhancer.enhance(0.4)
        result = self.pil_to_numpy(pil_img)
        # 暖黄褪色色调
        result = self._color_tint(result, 1.06, 1.01, 0.90)
        # 轻微暗角
        result = self.step_vignette(result, 0.3)
        return result

    # --- 滤镜8: 鲜艳浓郁 ---
    def apply_filter_vivid_pop(self, img_arr: np.ndarray) -> np.ndarray:
        """鲜艳浓郁 - 高饱和 + 高对比 + 锐利感"""
        # 大幅提升饱和度
        from PIL import ImageEnhance
        pil_img = self.numpy_to_pil(img_arr)
        enhancer = ImageEnhance.Color(pil_img)
        pil_img = enhancer.enhance(1.5)
        result = self.pil_to_numpy(pil_img)
        # 增强对比度
        result = (result - 0.5) * 1.4 + 0.5
        result = np.clip(result, 0.0, 1.0)
        # 轻微压暗黑位增强冲击力
        result = self._crush_blacks(result, 0.2)
        # 轻微暖色调增强
        result = self._color_tint(result, 1.03, 1.0, 0.95)
        return result

    # --- 滤镜9: 暗调情绪 ---
    def apply_filter_moody_dark(self, img_arr: np.ndarray) -> np.ndarray:
        """暗调情绪 - 压暗 + 去饱和 + 冷色阴影"""
        # 整体压暗
        result = np.power(np.clip(img_arr, 0.0, 1.0), 1.6)
        # 压暗黑位
        result = self._crush_blacks(result, 0.5)
        # 大幅降饱和
        from PIL import ImageEnhance
        pil_img = self.numpy_to_pil(result)
        enhancer = ImageEnhance.Color(pil_img)
        pil_img = enhancer.enhance(0.5)
        result = self.pil_to_numpy(pil_img)
        # 冷色阴影 (深蓝/墨绿倾向)
        result = self._split_toning(result, (-0.05, -0.02, 0.06), (0.03, 0.0, -0.04), 0.7)
        # 强暗角
        result = self.step_vignette(result, 0.7)
        return result

    # --- 滤镜10: 清新绿调 ---
    def apply_filter_fresh_green(self, img_arr: np.ndarray) -> np.ndarray:
        """清新绿调 - 绿色增强 + 明亮 + 自然清新"""
        # 绿色通道增强
        result = self._color_tint(img_arr, 0.95, 1.10, 0.97)
        # 整体提亮
        result = np.power(np.clip(result, 0.0, 1.0), 0.9)
        # 提升黑位增加空气感
        result = self._lift_blacks(result, 0.3)
        # 暖色高光
        result = self._split_toning(result, (0.0, 0.02, 0.0), (0.04, 0.02, -0.02), 0.4)
        # 轻微增加饱和度（绿色部分）
        from PIL import ImageEnhance
        pil_img = self.numpy_to_pil(result)
        enhancer = ImageEnhance.Color(pil_img)
        pil_img = enhancer.enhance(1.1)
        result = self.pil_to_numpy(pil_img)
        return result

    def apply_filter(self, img_arr: np.ndarray, filter_name: str) -> np.ndarray:
        """应用指定滤镜"""
        filter_methods = {
            'vintage_film': self.apply_filter_vintage_film,
            'japanese_fresh': self.apply_filter_japanese_fresh,
            'classic_bw': self.apply_filter_classic_bw,
            'cinematic': self.apply_filter_cinematic,
            'golden_hour': self.apply_filter_golden_hour,
            'cool_blue': self.apply_filter_cool_blue,
            'faded_memory': self.apply_filter_faded_memory,
            'vivid_pop': self.apply_filter_vivid_pop,
            'moody_dark': self.apply_filter_moody_dark,
            'fresh_green': self.apply_filter_fresh_green,
        }
        fn = filter_methods.get(filter_name)
        if fn:
            return fn(img_arr)
        return img_arr

    # ==================== 处理流程 ====================

    def auto_detect_image_type(self, img_arr: np.ndarray) -> str:
        """
        自动检测图像类型
        基于色彩分布、亮度等特征进行启发式判断
        """
        h, w = img_arr.shape[:2]
        r, g, b = img_arr[:, :, 0], img_arr[:, :, 1], img_arr[:, :, 2]

        luminance = 0.299 * r + 0.587 * g + 0.114 * b
        mean_lum = np.mean(luminance)

        # 检测肤色比例 (用于判断是否为人像)
        skin_mask = (
            (r > 0.35) & (g > 0.2) & (b > 0.15) &
            (r > g) & (g > b) &
            ((r - g) > 0.05) & ((r - b) > 0.1) &
            (r < 0.95) & (g < 0.85)
        )
        skin_ratio = np.mean(skin_mask)

        # 检测天空比例 (上方蓝色区域)
        sky_region = img_arr[:int(h * 0.5), :, :]
        sky_r, sky_g, sky_b = sky_region[:, :, 0], sky_region[:, :, 1], sky_region[:, :, 2]
        sky_mask = (
            (sky_b > 0.35) & (sky_b > sky_r) & (sky_b > sky_g * 0.9)
        )
        sky_ratio = np.mean(sky_mask)

        # 检测暖色调比例 (食物特征)
        warm_mask = (r > g) & (r > b) & (r > 0.4) & (g > 0.25)
        warm_ratio = np.mean(warm_mask)

        # 检测绿色比例 (风景/自然)
        green_mask = (g > r) & (g > b) & (g > 0.25) & ((g - r) > 0.05)
        green_ratio = np.mean(green_mask)

        # 边缘检测 (建筑特征 - 强边缘)
        edge_h = np.abs(np.diff(luminance[:min(h, 200), :min(w, 200)], axis=1))
        edge_v = np.abs(np.diff(luminance[:min(h, 200), :min(w, 200)], axis=0))
        edge_strength = np.mean(edge_h) + np.mean(edge_v)

        # 判断逻辑
        if mean_lum < 0.2:
            return 'night'
        elif skin_ratio > 0.15:
            return 'portrait'
        elif sky_ratio > 0.2 and green_ratio > 0.1:
            return 'landscape'
        elif sky_ratio > 0.15:
            return 'landscape'
        elif warm_ratio > 0.5 and green_ratio < 0.1 and skin_ratio < 0.1:
            return 'food'
        elif edge_strength > 0.08:
            return 'architecture'
        elif green_ratio > 0.15:
            return 'landscape'
        elif skin_ratio > 0.05:
            return 'animal'  # 少量肤色可能是动物
        else:
            return 'default'

    def process(self, image_data: bytes, image_type: str,
                steps_config: Dict[str, int],
                filter_name: str = 'none') -> Tuple[Image.Image, str, str]:
        """
        主处理流程
        :param image_data: 原始图像二进制数据
        :param image_type: 图像类型
        :param steps_config: 各步骤强度配置 {step_name: intensity(0-100)}
        :param filter_name: 滤镜名称 ('none' 表示不应用滤镜)
        :return: (处理后的PIL Image, 检测到的图像类型, 应用的滤镜名称)
        """
        # 加载图像
        img = Image.open(io.BytesIO(image_data))

        # 限制最大尺寸，避免处理过慢
        max_dim = 2048
        if max(img.size) > max_dim:
            ratio = max_dim / max(img.size)
            new_size = (int(img.size[0] * ratio), int(img.size[1] * ratio))
            img = img.resize(new_size, Image.LANCZOS)

        # 转换为numpy数组
        img_arr = self.pil_to_numpy(img)

        # 自动检测图像类型 (如果未指定)
        detected_type = image_type
        if image_type == 'auto' or image_type not in self.IMAGE_TYPES:
            detected_type = self.auto_detect_image_type(img_arr)

        # 步骤映射函数
        step_functions = {
            'white_balance': self.step_white_balance,
            'exposure': self.step_exposure,
            'contrast': self.step_contrast,
            'color_enhance': self.step_color_enhance,
            'sharpen': self.step_sharpen,
            'denoise': self.step_denoise,
            'skin_smooth': self.step_skin_smooth,
            'sky_enhance': self.step_sky_enhance,
            'vignette': self.step_vignette,
            'color_grading': self.step_color_grading,
        }

        # 按顺序应用美化步骤
        step_order = [
            'white_balance',    # 1. 先修正色彩
            'denoise',          # 2. 降噪 (在锐化前)
            'exposure',         # 3. 调整曝光
            'contrast',         # 4. 增强对比度
            'color_enhance',    # 5. 增强色彩
            'skin_smooth',      # 6. 美颜 (在锐化前)
            'sky_enhance',      # 7. 天空增强
            'color_grading',    # 8. 色彩分级
            'sharpen',          # 9. 锐化 (最后进行)
            'vignette',         # 10. 暗角 (最上层效果)
        ]

        for step_name in step_order:
            intensity = steps_config.get(step_name, 0) / 100.0  # 转换为0-1范围
            if intensity > 0:
                step_fn = step_functions[step_name]
                img_arr = step_fn(img_arr, intensity)

        # 应用滤镜（在美化步骤之后）
        applied_filter = 'none'
        if filter_name and filter_name != 'none' and filter_name in self.FILTERS:
            img_arr = self.apply_filter(img_arr, filter_name)
            applied_filter = filter_name

        # 转换回PIL Image
        result_img = self.numpy_to_pil(img_arr)

        return result_img, detected_type, applied_filter


# 全局单例
beautifier = ImageBeautifier()
