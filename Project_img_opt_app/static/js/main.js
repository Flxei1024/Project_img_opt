/**
 * 一键P图 - 前端交互逻辑
 * 功能：上传即时预览 + 实时美化处理
 */

// ==================== 全局状态 ====================
const state = {
    imageType: 'default',
    steps: {},              // { stepKey: intensity(0-100) }
    uploadedFile: null,
    originalB64: null,      // 服务端返回的原图base64
    resultB64: null,        // 处理结果base64
    compareMode: 'side',    // 'side' | 'slider'
    isProcessing: false,
    autoPreview: true,      // 实时预览开关
    activeFilter: 'none',   // 当前选中的滤镜
    originalObjectURL: null,// 浏览器本地预览URL（上传后立即显示）
    debounceTimer: null,    // 防抖定时器
    pendingProcess: false,  // 是否有待处理请求（防抖期间标记）
};

// ==================== DOM 元素引用 ====================
const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => document.querySelectorAll(sel);

const dom = {
    uploadZone: $('#uploadZone'),
    uploadBtn: $('#uploadBtn'),
    fileInput: $('#fileInput'),
    previewArea: $('#previewArea'),
    originalImg: $('#originalImg'),
    resultImg: $('#resultImg'),
    resultWrapper: $('#resultWrapper'),
    resultPlaceholder: $('#resultPlaceholder'),
    sliderCompare: $('#sliderCompare'),
    sliderOriginal: $('#sliderOriginal'),
    sliderResult: $('#sliderResult'),
    compareSlider: $('#compareSlider'),
    typeSelector: $('#typeSelector'),
    stepsList: $('#stepsList'),
    filterGrid: $('#filterGrid'),
    processBtn: $('#processBtn'),
    resetBtn: $('#resetBtn'),
    downloadBtn: $('#downloadBtn'),
    reuploadBtn: $('#reuploadBtn'),
    toggleCompareMode: $('#toggleCompareMode'),
    autoPreviewToggle: $('#autoPreviewToggle'),
    processingStatus: $('#processingStatus'),
    processingTime: $('#processingTime'),
    detectedType: $('#detectedType'),
};

// ==================== 初始化 ====================
async function init() {
    await loadMetaInfo();
    setupEventListeners();
    updateProcessButton();
}

// ==================== API 调用 ====================
async function loadMetaInfo() {
    try {
        const resp = await fetch('/api/info');
        const data = await resp.json();
        state.imageTypes = data.image_types;
        state.stepsInfo = data.steps;
        state.filtersInfo = data.filters;
        renderTypeSelector();
        renderSteps();
        renderFilters();
        applyDefaults('default');
    } catch (err) {
        console.error('加载配置失败:', err);
        showToast('加载配置失败，请刷新页面重试', 'error');
    }
}

async function processImage() {
    if (!state.uploadedFile) return;

    state.isProcessing = true;
    state.pendingProcess = false;
    updateProcessingUI(true);

    const formData = new FormData();
    formData.append('file', state.uploadedFile);
    formData.append('image_type', state.imageType);
    formData.append('steps', JSON.stringify(state.steps));
    formData.append('filter', state.activeFilter);

    try {
        const resp = await fetch('/api/upload', {
            method: 'POST',
            body: formData,
        });

        const data = await resp.json();

        if (data.success) {
            // 首次处理时保存服务端原图
            if (!state.originalB64) {
                state.originalB64 = data.original;
                dom.originalImg.src = data.original;
                dom.sliderOriginal.src = data.original;
            }
            state.resultB64 = data.result;
            updateResultImage(data);
        } else {
            showToast(data.error || '处理失败', 'error');
        }
    } catch (err) {
        console.error('处理失败:', err);
        showToast('服务器连接失败，请检查网络', 'error');
    } finally {
        state.isProcessing = false;
        updateProcessingUI(false);

        // 如果防抖期间有新的待处理请求，立即再处理一次
        if (state.pendingProcess && state.autoPreview) {
            state.pendingProcess = false;
            processImage();
        }
    }
}

// ==================== 渲染函数 ====================
function renderTypeSelector() {
    const types = state.imageTypes;
    dom.typeSelector.innerHTML = Object.entries(types).map(([key, info]) => `
        <div class="type-card ${key === state.imageType ? 'active' : ''}"
             data-type="${key}" title="${info.description}">
            <span class="type-icon">${info.icon}</span>
            <span class="type-name">${info.name}</span>
        </div>
    `).join('');
}

function renderSteps() {
    const stepsInfo = state.stepsInfo;
    dom.stepsList.innerHTML = Object.entries(stepsInfo).map(([key, info]) => {
        const value = state.steps[key] || 0;
        const isActive = value > 0;
        return `
            <div class="step-item ${isActive ? 'active expanded' : ''} ${value === 0 ? 'disabled' : ''}"
                 data-step="${key}">
                <div class="step-header">
                    <div class="step-info">
                        <span class="step-icon">${info.icon}</span>
                        <span class="step-name">${info.name}</span>
                    </div>
                    <span class="step-value">${value}</span>
                    <div class="step-toggle"></div>
                </div>
                <div class="step-desc">${info.desc}</div>
                <div class="step-slider-container">
                    <input type="range" class="step-slider"
                           min="0" max="100" value="${value}" step="5"
                           data-step="${key}">
                </div>
            </div>
        `;
    }).join('');
}

function renderFilters() {
    const filters = state.filtersInfo;
    if (!filters) return;

    // "无滤镜"选项 + 所有滤镜
    const items = [
        { key: 'none', name: '无滤镜', icon: '🚫', desc: '不应用任何滤镜', category: '' },
        ...Object.entries(filters).map(([key, info]) => ({
            key, ...info
        }))
    ];

    dom.filterGrid.innerHTML = items.map(item => `
        <div class="filter-card ${state.activeFilter === item.key ? 'active' : ''}"
             data-filter="${item.key}" title="${item.desc || ''}">
            <span class="filter-icon">${item.icon}</span>
            <span class="filter-name">${item.name}</span>
        </div>
    `).join('');
}

// ==================== UI 状态更新 ====================
function updateStepUI(stepKey) {
    const item = dom.stepsList.querySelector(`[data-step="${stepKey}"]`);
    if (!item) return;

    const value = state.steps[stepKey] || 0;
    const slider = item.querySelector('.step-slider');
    const valueSpan = item.querySelector('.step-value');

    if (slider) slider.value = value;
    if (valueSpan) valueSpan.textContent = value;

    item.classList.toggle('active', value > 0);
    item.classList.toggle('disabled', value === 0);
    item.classList.toggle('expanded', value > 0);
}

function updateProcessingUI(processing) {
    // 迷你处理指示器
    const existing = document.querySelector('.processing-indicator');
    if (existing) existing.remove();

    if (processing) {
        dom.resultPlaceholder.classList.remove('hidden');
        dom.resultWrapper.classList.add('processing');

        // 在检测类型旁边显示处理中指示
        const indicator = document.createElement('span');
        indicator.className = 'processing-indicator';
        indicator.innerHTML = '<div class="spinner"></div>处理中...';
        dom.detectedType.after(indicator);
    } else {
        dom.resultPlaceholder.classList.add('hidden');
        dom.resultWrapper.classList.remove('processing');

        // 移除指示器
        const indicator = document.querySelector('.processing-indicator');
        if (indicator) indicator.remove();
    }
}

function updateProcessButton() {
    dom.processBtn.disabled = !state.uploadedFile || state.isProcessing;
}

function updateResultImage(data) {
    // 更新结果图像
    dom.resultImg.src = data.result;
    dom.sliderResult.src = data.result;

    // 更新元信息
    const typeName = state.imageTypes[data.detected_type]?.name || data.detected_type;
    let typeText = `📸 ${typeName}`;
    // 如果应用了滤镜，附加滤镜名
    if (data.applied_filter && data.applied_filter !== 'none' && state.filtersInfo) {
        const filterInfo = state.filtersInfo[data.applied_filter];
        if (filterInfo) {
            typeText += ` + ${filterInfo.icon} ${filterInfo.name}`;
        }
    }
    dom.detectedType.textContent = typeText;
    dom.processingTime.textContent = `⏱️ ${data.processing_time}s`;

    // 重置滑块对比位置
    dom.compareSlider.value = 50;
    const overlay = document.querySelector('.slider-overlay');
    if (overlay) overlay.style.width = '50%';
}

function applyDefaults(typeKey) {
    const typeInfo = state.imageTypes[typeKey];
    if (typeInfo && typeInfo.default_steps) {
        state.steps = { ...typeInfo.default_steps };
    }
    state.imageType = typeKey;
    renderSteps();
    updateTypeSelection();
}

function updateTypeSelection() {
    dom.typeSelector.querySelectorAll('.type-card').forEach(card => {
        card.classList.toggle('active', card.dataset.type === state.imageType);
    });
}

// ==================== 预览区控制 ====================
function showOriginalPreview() {
    // 切换到预览模式
    dom.uploadZone.style.display = 'none';
    dom.previewArea.style.display = 'block';

    // 设置本地预览原图
    if (state.originalObjectURL) {
        dom.originalImg.src = state.originalObjectURL;
        dom.sliderOriginal.src = state.originalObjectURL;
    }

    // 显示结果占位
    dom.resultImg.src = '';
    dom.resultPlaceholder.classList.remove('hidden');
    dom.processingTime.textContent = '';
    dom.detectedType.textContent = '';

    // 默认并排模式
    setCompareMode('side');
}

function setCompareMode(mode) {
    state.compareMode = mode;
    const compareContainer = document.querySelector('.compare-container');
    const sliderContainer = dom.sliderCompare;

    if (mode === 'side') {
        if (compareContainer) compareContainer.style.display = 'grid';
        sliderContainer.style.display = 'none';
    } else {
        if (compareContainer) compareContainer.style.display = 'none';
        sliderContainer.style.display = 'block';
    }
}

function resetAll() {
    // 清理本地预览URL
    if (state.originalObjectURL) {
        URL.revokeObjectURL(state.originalObjectURL);
        state.originalObjectURL = null;
    }

    state.uploadedFile = null;
    state.originalB64 = null;
    state.resultB64 = null;
    state.isProcessing = false;
    state.pendingProcess = false;
    state.activeFilter = 'none';

    clearTimeout(state.debounceTimer);

    dom.uploadZone.style.display = '';
    dom.previewArea.style.display = 'none';
    dom.originalImg.src = '';
    dom.resultImg.src = '';
    dom.sliderOriginal.src = '';
    dom.sliderResult.src = '';
    dom.fileInput.value = '';

    // 清理指示器
    const indicator = document.querySelector('.processing-indicator');
    if (indicator) indicator.remove();

    applyDefaults('default');
    updateProcessButton();
}

// ==================== 实时预览逻辑 ====================

/**
 * 计划自动处理（带防抖）
 * 当用户调整参数时调用，400ms防抖后自动触发处理
 */
function scheduleAutoProcess() {
    if (!state.autoPreview || !state.uploadedFile) return;

    // 如果正在处理中，标记有待处理请求
    if (state.isProcessing) {
        state.pendingProcess = true;
        return;
    }

    // 清除之前的定时器，重新计时
    clearTimeout(state.debounceTimer);
    state.debounceTimer = setTimeout(() => {
        processImage();
    }, 400);
}

/**
 * 立即处理（不防抖）
 * 用于上传后首次处理、手动点击处理按钮
 */
function processImmediately() {
    if (!state.uploadedFile) return;
    if (state.isProcessing) return;

    clearTimeout(state.debounceTimer);
    state.pendingProcess = false;
    processImage();
}

// ==================== 事件处理 ====================
function setupEventListeners() {
    // --- 上传相关 ---
    dom.uploadZone.addEventListener('click', () => dom.fileInput.click());
    dom.uploadBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        dom.fileInput.click();
    });

    dom.fileInput.addEventListener('change', handleFileSelect);

    // 拖拽上传
    dom.uploadZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dom.uploadZone.classList.add('drag-over');
    });
    dom.uploadZone.addEventListener('dragleave', () => {
        dom.uploadZone.classList.remove('drag-over');
    });
    dom.uploadZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dom.uploadZone.classList.remove('drag-over');
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleFile(files[0]);
        }
    });

    // 全局粘贴
    document.addEventListener('paste', (e) => {
        const items = e.clipboardData?.items;
        if (!items) return;
        for (const item of items) {
            if (item.type.startsWith('image/')) {
                e.preventDefault();
                handleFile(item.getAsFile());
                return;
            }
        }
    });

    // --- 图像类型选择 ---
    dom.typeSelector.addEventListener('click', (e) => {
        const card = e.target.closest('.type-card');
        if (!card) return;
        const typeKey = card.dataset.type;
        applyDefaults(typeKey);
        showToast(`已切换至「${state.imageTypes[typeKey].name}」模式`, 'info');
        // 切换类型后自动重新处理
        scheduleAutoProcess();
    });

    // --- 美化步骤交互（事件委托）---
    dom.stepsList.addEventListener('click', (e) => {
        const item = e.target.closest('.step-item');
        if (!item) return;

        const stepKey = item.dataset.step;
        const toggle = e.target.closest('.step-toggle');

        if (toggle) {
            toggleStep(stepKey);
            scheduleAutoProcess();
        } else if (e.target.closest('.step-header')) {
            item.classList.toggle('expanded');
        }
    });

    // 滑块变化（拖拽过程中实时更新UI，松手后触发处理）
    dom.stepsList.addEventListener('input', (e) => {
        if (e.target.classList.contains('step-slider')) {
            const stepKey = e.target.dataset.step;
            const value = parseInt(e.target.value);
            state.steps[stepKey] = value;
            updateStepUI(stepKey);
            // 拖拽滑块时也实时预览
            scheduleAutoProcess();
        }
    });

    // --- 实时预览开关 ---
    dom.autoPreviewToggle.addEventListener('change', () => {
        state.autoPreview = dom.autoPreviewToggle.checked;
        if (state.autoPreview) {
            showToast('实时预览已开启', 'info');
            // 立即处理一次，同步当前参数
            scheduleAutoProcess();
        } else {
            showToast('实时预览已关闭，需手动点击美化按钮', 'info');
        }
    });

    // --- 滤镜选择 ---
    dom.filterGrid.addEventListener('click', (e) => {
        const card = e.target.closest('.filter-card');
        if (!card) return;
        const filterKey = card.dataset.filter;
        state.activeFilter = filterKey;
        renderFilters();
        const filterName = filterKey === 'none' ? '无滤镜' :
            (state.filtersInfo[filterKey]?.name || filterKey);
        showToast(`已选择滤镜：${filterName}`, 'info');
        scheduleAutoProcess();
    });

    // --- 手动处理按钮 ---
    dom.processBtn.addEventListener('click', () => {
        showToast('正在处理...', 'info');
        processImmediately();
    });

    // --- 重置按钮 ---
    dom.resetBtn.addEventListener('click', () => {
        applyDefaults(state.imageType);
        showToast('已恢复默认设置', 'info');
        scheduleAutoProcess();
    });

    // --- 重新上传 ---
    dom.reuploadBtn.addEventListener('click', resetAll);

    // --- 下载 ---
    dom.downloadBtn.addEventListener('click', () => {
        if (!state.resultB64) {
            showToast('请先处理图像', 'error');
            return;
        }
        const link = document.createElement('a');
        link.href = state.resultB64;
        link.download = `beautified_${Date.now()}.jpg`;
        link.click();
        showToast('下载成功！', 'success');
    });

    // --- 切换对比模式 ---
    dom.toggleCompareMode.addEventListener('click', () => {
        const next = state.compareMode === 'side' ? 'slider' : 'side';
        setCompareMode(next);
        showToast(
            next === 'slider' ? '已切换至滑块对比模式' : '已切换至并排对比模式',
            'info'
        );
    });

    // --- 滑块对比控制 ---
    dom.compareSlider.addEventListener('input', () => {
        const val = dom.compareSlider.value;
        const overlay = document.querySelector('.slider-overlay');
        if (overlay) {
            overlay.style.width = val + '%';
        }
    });
}

// ==================== 文件处理 ====================
function handleFileSelect(e) {
    const file = e.target.files[0];
    if (file) handleFile(file);
}

function handleFile(file) {
    if (!file.type.startsWith('image/')) {
        showToast('请选择图片文件', 'error');
        return;
    }

    const maxSize = 32 * 1024 * 1024;
    if (file.size > maxSize) {
        showToast('文件大小超过32MB限制', 'error');
        return;
    }

    // 清理旧的本地URL
    if (state.originalObjectURL) {
        URL.revokeObjectURL(state.originalObjectURL);
    }

    // 保存文件引用
    state.uploadedFile = file;
    state.originalB64 = null;  // 重置，让服务端重新返回
    state.resultB64 = null;

    // 创建本地预览URL
    state.originalObjectURL = URL.createObjectURL(file);

    // ★ 立即显示原图
    showOriginalPreview();
    updateProcessButton();

    showToast(`已选择: ${file.name} (${formatSize(file.size)})`, 'success');

    // ★ 自动触发首次处理
    processImmediately();
}

// ==================== 步骤开关 ====================
function toggleStep(stepKey) {
    const current = state.steps[stepKey] || 0;
    if (current > 0) {
        state.steps[stepKey] = 0;
    } else {
        const defaultVal = state.imageTypes[state.imageType]?.default_steps?.[stepKey] || 50;
        state.steps[stepKey] = defaultVal;
    }
    updateStepUI(stepKey);
}

// ==================== 工具函数 ====================
function formatSize(bytes) {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
}

function showToast(message, type = 'info') {
    const existing = document.querySelector('.toast');
    if (existing) existing.remove();

    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;
    document.body.appendChild(toast);

    setTimeout(() => toast.remove(), 3000);
}

// ==================== 启动 ====================
document.addEventListener('DOMContentLoaded', init);
