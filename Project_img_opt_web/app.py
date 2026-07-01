"""
一键P图 Web应用 - Flask后端
提供图像上传、处理和下载API
"""

import os
import io
import json
import base64
import time
from flask import Flask, request, jsonify, send_file, render_template
from werkzeug.utils import secure_filename
from image_processor import beautifier

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, 'templates'),
    static_folder=os.path.join(BASE_DIR, 'static'),
)
app.config['MAX_CONTENT_LENGTH'] = 32 * 1024 * 1024  # 32MB上限
app.config['UPLOAD_FOLDER'] = os.path.join(BASE_DIR, 'uploads')

# 确保上传目录存在
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp', 'bmp', 'tiff', 'tif'}


def allowed_file(filename):
    """检查文件扩展名是否允许"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/')
def index():
    """主页"""
    return render_template('index.html')


@app.route('/api/info', methods=['GET'])
def get_info():
    """获取图像类型和美化步骤的元信息"""
    return jsonify({
        'image_types': beautifier.get_image_types(),
        'steps': beautifier.get_steps_info(),
        'filters': beautifier.get_filters(),
    })


@app.route('/api/upload', methods=['POST'])
def upload_and_process():
    """
    上传图像并处理
    参数:
        - file: 图像文件
        - image_type: 图像类型 (可选, 默认auto)
        - steps: JSON格式的步骤配置 (可选, 默认使用类型默认配置)
        - filter: 滤镜名称 (可选, 默认 'none' 不应用滤镜)
    """
    if 'file' not in request.files:
        return jsonify({'error': '未找到上传文件'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': '未选择文件'}), 400

    if not allowed_file(file.filename):
        return jsonify({'error': f'不支持的文件格式，支持: {", ".join(ALLOWED_EXTENSIONS)}'}), 400

    try:
        # 读取图像数据
        image_data = file.read()

        # 获取参数
        image_type = request.form.get('image_type', 'auto')
        filter_name = request.form.get('filter', 'none')

        # 解析步骤配置
        steps_json = request.form.get('steps', '{}')
        try:
            custom_steps = json.loads(steps_json)
        except json.JSONDecodeError:
            custom_steps = {}

        # 获取类型默认配置，然后用自定义配置覆盖
        type_config = beautifier.IMAGE_TYPES.get(image_type, beautifier.IMAGE_TYPES['default'])
        steps_config = type_config['default_steps'].copy()
        steps_config.update(custom_steps)

        # 处理图像
        start_time = time.time()
        result_img, detected_type, applied_filter = beautifier.process(
            image_data, image_type, steps_config, filter_name
        )
        elapsed = time.time() - start_time

        # 将处理结果转为base64
        buffer = io.BytesIO()
        result_img.save(buffer, format='JPEG', quality=92, optimize=True)
        buffer.seek(0)

        # 同时保存原始图像用于对比
        from PIL import Image
        original_img = Image.open(io.BytesIO(image_data))
        orig_buffer = io.BytesIO()
        original_img.save(orig_buffer, format='JPEG', quality=92, optimize=True)
        orig_buffer.seek(0)

        result_b64 = base64.b64encode(buffer.read()).decode('utf-8')
        original_b64 = base64.b64encode(orig_buffer.read()).decode('utf-8')

        return jsonify({
            'success': True,
            'detected_type': detected_type,
            'applied_filter': applied_filter,
            'original': f'data:image/jpeg;base64,{original_b64}',
            'result': f'data:image/jpeg;base64,{result_b64}',
            'processing_time': round(elapsed, 2),
            'applied_steps': steps_config,
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'处理失败: {str(e)}'}), 500


@app.route('/api/preview', methods=['POST'])
def preview():
    """
    预览单个步骤效果
    参数与upload相同，但返回中间处理结果
    """
    if 'file' not in request.files:
        return jsonify({'error': '未找到上传文件'}), 400

    file = request.files['file']
    if not allowed_file(file.filename):
        return jsonify({'error': '不支持的文件格式'}), 400

    try:
        image_data = file.read()
        image_type = request.form.get('image_type', 'auto')
        steps_json = request.form.get('steps', '{}')
        try:
            custom_steps = json.loads(steps_json)
        except json.JSONDecodeError:
            custom_steps = {}

        type_config = beautifier.IMAGE_TYPES.get(image_type, beautifier.IMAGE_TYPES['default'])
        steps_config = type_config['default_steps'].copy()
        steps_config.update(custom_steps)

        filter_name = request.form.get('filter', 'none')
        result_img, detected_type, _ = beautifier.process(
            image_data, image_type, steps_config, filter_name
        )

        buffer = io.BytesIO()
        result_img.save(buffer, format='JPEG', quality=90, optimize=True)
        buffer.seek(0)

        return send_file(buffer, mimetype='image/jpeg')

    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
