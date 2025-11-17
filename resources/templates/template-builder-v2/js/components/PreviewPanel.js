/**
 * PreviewPanel - Real-time preview panel with sample data
 */

import { TextBlock } from '../blocks/TextBlock.js';
import { DataBlock } from '../blocks/DataBlock.js';
import { BoxBlock } from '../blocks/BoxBlock.js';
import { ImageBlock } from '../blocks/ImageBlock.js';
import { TableBlock } from '../blocks/TableBlock.js';
import { ChartBlock } from '../blocks/ChartBlock.js';
import { ProgressBlock } from '../blocks/ProgressBlock.js';
import { IconBlock } from '../blocks/IconBlock.js';

export class PreviewPanel {
    constructor(stateManager) {
        this.state = stateManager;
        this.modal = document.getElementById('preview-modal');
        this.inputsContainer = document.getElementById('sample-data-inputs');
        this.previewArea = document.getElementById('preview-area');

        this.init();
    }

    init() {
        // Close button
        document.getElementById('btn-close-preview').addEventListener('click', () => {
            this.modal.classList.add('hidden');
        });

        // Listen for preview open
        this.state.on('preview-opened', () => {
            this.renderSampleInputs();
            this.renderPreview();
        });

        // Listen for preview data changes
        this.state.on('preview-data-changed', () => {
            this.renderPreview();
        });

        // Listen for blocks changes while in preview mode
        this.state.on('blocks-changed', () => {
            if (!this.modal.classList.contains('hidden')) {
                this.renderPreview();
            }
        });
    }

    /**
     * Render sample data inputs
     */
    renderSampleInputs() {
        this.inputsContainer.innerHTML = '';

        const previewData = this.state.getPreviewData();

        Object.keys(previewData).forEach(key => {
            const group = document.createElement('div');
            group.className = 'sample-input-group';

            const label = document.createElement('label');
            label.textContent = key;

            const input = document.createElement('input');
            input.type = 'text';
            input.value = previewData[key];
            input.addEventListener('input', (e) => {
                this.state.updatePreviewData(key, e.target.value);
            });

            group.appendChild(label);
            group.appendChild(input);
            this.inputsContainer.appendChild(group);
        });

        // Add button to add new field
        const addBtn = document.createElement('button');
        addBtn.className = 'btn btn-primary';
        addBtn.innerHTML = '<i class="fas fa-plus"></i> 필드 추가';
        addBtn.addEventListener('click', () => {
            const fieldName = prompt('새 데이터 필드 이름:');
            if (fieldName) {
                this.state.updatePreviewData(fieldName, '값');
                this.renderSampleInputs();
            }
        });
        this.inputsContainer.appendChild(addBtn);
    }

    /**
     * Render preview with actual data
     */
    renderPreview() {
        this.previewArea.innerHTML = '';

        const canvas = this.state.getCanvas();
        const blocks = this.state.getBlocks();
        const previewData = this.state.getPreviewData();

        // Create preview container
        const container = document.createElement('div');
        container.className = 'mobile-report';
        container.style.width = `${canvas.width}px`;
        container.style.height = `${canvas.height}px`;
        container.style.position = 'relative';

        // Render each block with preview data
        blocks.forEach(blockData => {
            const block = this.createBlockInstance(blockData);
            if (!block) return;

            let element;

            // For data blocks, use renderWithData if available
            if (block.type === 'data' && block.renderWithData) {
                element = block.renderWithData(previewData);
            } else {
                element = block.createElement();

                // Replace data field placeholders in content
                if (block.type === 'data' && block.dataField) {
                    const value = previewData[block.dataField] || `{${block.dataField}}`;
                    element.textContent = value;
                }
            }

            // Remove editor-specific classes
            element.classList.remove('selected', 'block');
            element.style.position = 'absolute';

            container.appendChild(element);
        });

        this.previewArea.appendChild(container);
    }

    /**
     * Create block instance from data
     */
    createBlockInstance(data) {
        const blockTypes = {
            'text': TextBlock,
            'data': DataBlock,
            'box': BoxBlock,
            'image': ImageBlock,
            'table': TableBlock,
            'chart': ChartBlock,
            'progress': ProgressBlock,
            'icon': IconBlock
        };

        const BlockClass = blockTypes[data.type];
        if (!BlockClass) return null;

        return BlockClass.fromJSON(data);
    }
}
