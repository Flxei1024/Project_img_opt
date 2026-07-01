"""
一键P图 Web应用 - Flask后端 (打包版)
适配 PyInstaller 单文件打包
"""

import os
import sys
import io
import json
import base64
import time
import tempfile
from flask import Flask, request, jsonify, send_file, render_template
from werkzeug.utils import secure_filename
from image_processor import beautifier

# ---- PyInstaller 打包路径处理 ----
if getattr(sys, 'frozen', False):
    # 运行在 PyInstaller 打包的 exe 中
    BASE_DIR = sys._MEIPASS
else:
    # 运行在开发环境中
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, 'templates'),
    static_folder=os.path.join(BASE_DIR, 'static'),
)

app.config['MAX_CONTENT_LENGTH'] = 32 * 1024 * 1024  # 32MB

# 使用系统临时目录存放上传文件
app.config['UPLOAD_FOLDER'] = os.path.join(tempfile.gettempdir(), 'img_opt_uploads')
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp', 'bmp', 'tiff', 'tif'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/info', methods=['GET'])
def get_info():
    return jsonify({
        'image_types': beautifier.get_image_types(),
        'steps': beautifier.get_steps_info(),
        'filters': beautifier.get_filters(),
    })


@app.route('/api/upload', methods=['POST'])
def upload_and_process():
    if 'file' not in request.files:
        return jsonify({'error': '未找到上传文件'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': '未选择文件'}), 400

    if not allowed_file(file.filename):
        return jsonify({'error': f'不支持的文件格式，支持: {", ".join(ALLOWED_EXTENSIONS)}'}), 400

    try:
        image_data = file.read()

        image_type = request.form.get('image_type', 'auto')
        filter_name = request.form.get('filter', 'none')

        steps_json = request.form.get('steps', '{}')
        try:
            custom_steps = json.loads(steps_json)
        except json.JSONDecodeError:
            custom_steps = {}

        type_config = beautifier.IMAGE_TYPES.get(image_type, beautifier.IMAGE_TYPES['default'])
        steps_config = type_config['default_steps'].copy()
        steps_config.update(custom_steps)

        start_time = time.time()
        result_img, detected_type, applied_filter = beautifier.process(
            image_data, image_type, steps_config, filter_name
        )
        elapsed = time.time() - start_time

        buffer = io.BytesIO()
        result_img.save(buffer, format='JPEG', quality=92, optimize=True)
        buffer.seek(0)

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


def create_app():
    """PyInstaller 入口工厂"""
    return app
