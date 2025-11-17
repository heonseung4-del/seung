/**
 * PresetPanel - Preset template selection panel
 */

import { presets } from '../data/presets.js';

export class PresetPanel {
    constructor(stateManager, canvas) {
        this.state = stateManager;
        this.canvas = canvas;
        this.element = document.getElementById('preset-list');

        this.init();
    }

    init() {
        this.renderPresets();
        this.attachBlockPaletteListeners();
        this.attachCanvasSettingsListeners();
    }

    /**
     * Render preset buttons
     */
    renderPresets() {
        this.element.innerHTML = '';

        presets.forEach((preset, index) => {
            const button = document.createElement('button');
            button.className = 'preset-btn';
            button.innerHTML = `${preset.icon} ${preset.name}`;
            button.addEventListener('click', () => this.loadPreset(preset));
            this.element.appendChild(button);
        });
    }

    /**
     * Load a preset template
     */
    loadPreset(preset) {
        if (confirm(`"${preset.name}" 템플릿을 불러오시겠습니까?\n현재 작업 내용은 사라집니다.`)) {
            this.state.loadTemplate(preset.template);
        }
    }

    /**
     * Attach block palette listeners
     */
    attachBlockPaletteListeners() {
        const paletteButtons = document.querySelectorAll('.palette-btn');
        paletteButtons.forEach(btn => {
            btn.addEventListener('click', () => {
                const blockType = btn.dataset.blockType;
                this.canvas.addBlock(blockType);
            });
        });
    }

    /**
     * Attach canvas settings listeners
     */
    attachCanvasSettingsListeners() {
        const presetSelect = document.getElementById('canvas-size-preset');
        const widthInput = document.getElementById('canvas-width');
        const heightInput = document.getElementById('canvas-height');

        presetSelect.addEventListener('change', (e) => {
            const [width, height] = e.target.value.split(',').map(Number);
            widthInput.value = width;
            heightInput.value = height;
            this.state.setCanvasSize(width, height);
        });

        widthInput.addEventListener('change', (e) => {
            const width = parseInt(e.target.value) || 375;
            const height = parseInt(heightInput.value) || 800;
            this.state.setCanvasSize(width, height);
        });

        heightInput.addEventListener('change', (e) => {
            const width = parseInt(widthInput.value) || 375;
            const height = parseInt(e.target.value) || 800;
            this.state.setCanvasSize(width, height);
        });
    }
}
