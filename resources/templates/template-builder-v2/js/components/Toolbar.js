/**
 * Toolbar - Top toolbar component
 */

import { saveTemplate, loadTemplate, exportHTML } from '../utils/fileHandler.js';

export class Toolbar {
    constructor(stateManager) {
        this.state = stateManager;

        this.init();
    }

    init() {
        // Save button
        document.getElementById('btn-save').addEventListener('click', () => {
            this.handleSave();
        });

        // Load button
        document.getElementById('btn-load').addEventListener('click', () => {
            this.handleLoad();
        });

        // Export button
        document.getElementById('btn-export').addEventListener('click', () => {
            this.handleExport();
        });

        // Preview toggle button
        document.getElementById('btn-preview-toggle').addEventListener('click', () => {
            this.handlePreviewToggle();
        });

        // Undo button
        document.getElementById('btn-undo').addEventListener('click', () => {
            this.state.undo();
        });

        // Redo button
        document.getElementById('btn-redo').addEventListener('click', () => {
            this.state.redo();
        });

        // Subscribe to history changes to enable/disable buttons
        this.state.on('history-changed', ({ canUndo, canRedo }) => {
            document.getElementById('btn-undo').disabled = !canUndo;
            document.getElementById('btn-redo').disabled = !canRedo;
        });

        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            // Ctrl+Z: Undo
            if (e.ctrlKey && e.key === 'z') {
                e.preventDefault();
                this.state.undo();
            }
            // Ctrl+Y or Ctrl+Shift+Z: Redo
            if (e.ctrlKey && (e.key === 'y' || (e.shiftKey && e.key === 'z'))) {
                e.preventDefault();
                this.state.redo();
            }
            // Ctrl+S: Save
            if (e.ctrlKey && e.key === 's') {
                e.preventDefault();
                this.handleSave();
            }
            // Delete: Delete selected block
            if (e.key === 'Delete') {
                const selectedBlock = this.state.getSelectedBlock();
                if (selectedBlock) {
                    this.state.deleteBlock(selectedBlock.id);
                }
            }
            // Ctrl+D: Duplicate selected block
            if (e.ctrlKey && e.key === 'd') {
                e.preventDefault();
                const selectedBlock = this.state.getSelectedBlock();
                if (selectedBlock) {
                    this.state.duplicateBlock(selectedBlock.id);
                }
            }
        });
    }

    handleSave() {
        const template = this.state.exportTemplate();
        saveTemplate(template);
    }

    handleLoad() {
        loadTemplate((template) => {
            if (confirm('템플릿을 불러오시겠습니까?\n현재 작업 내용은 사라집니다.')) {
                this.state.loadTemplate(template);
            }
        });
    }

    handleExport() {
        const template = this.state.exportTemplate();
        exportHTML(template);
    }

    handlePreviewToggle() {
        const previewModal = document.getElementById('preview-modal');
        previewModal.classList.toggle('hidden');

        if (!previewModal.classList.contains('hidden')) {
            // Trigger preview rendering
            this.state.emit('preview-opened');
        }
    }
}
