/**
 * Canvas - Main canvas component for displaying and editing blocks
 */

import { TextBlock } from '../blocks/TextBlock.js';
import { DataBlock } from '../blocks/DataBlock.js';
import { BoxBlock } from '../blocks/BoxBlock.js';
import { ImageBlock } from '../blocks/ImageBlock.js';
import { TableBlock } from '../blocks/TableBlock.js';
import { ChartBlock } from '../blocks/ChartBlock.js';
import { ProgressBlock } from '../blocks/ProgressBlock.js';
import { IconBlock } from '../blocks/IconBlock.js';

export class Canvas {
    constructor(stateManager) {
        this.state = stateManager;
        this.element = document.getElementById('canvas');
        this.blockElements = new Map(); // blockId -> DOM element

        this.init();
    }

    init() {
        // Subscribe to state changes
        this.state.on('blocks-changed', () => this.render());
        this.state.on('selection-changed', (blockId) => this.updateSelection(blockId));
        this.state.on('canvas-changed', (canvas) => this.updateCanvasSize(canvas));

        // Initial render
        this.updateCanvasSize(this.state.getCanvas());
        this.render();
    }

    /**
     * Update canvas size
     */
    updateCanvasSize(canvas) {
        this.element.style.width = `${canvas.width}px`;
        this.element.style.height = `${canvas.height}px`;
    }

    /**
     * Render all blocks
     */
    render() {
        // Clear existing blocks
        this.element.innerHTML = '';
        this.blockElements.clear();

        const blocks = this.state.getBlocks();

        // Create block instances and render
        blocks.forEach(blockData => {
            const block = this.createBlockInstance(blockData);
            if (!block) return;

            const element = block.createElement();
            this.element.appendChild(element);
            this.blockElements.set(block.id, element);

            // Update selection state
            if (blockData.id === this.state.state.selectedBlockId) {
                element.classList.add('selected');
            }
        });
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
        if (!BlockClass) {
            console.error(`Unknown block type: ${data.type}`);
            return null;
        }

        return BlockClass.fromJSON(data);
    }

    /**
     * Update selection highlighting
     */
    updateSelection(selectedBlockId) {
        // Remove all selections
        this.blockElements.forEach(element => {
            element.classList.remove('selected');
        });

        // Add selection to selected block
        if (selectedBlockId && this.blockElements.has(selectedBlockId)) {
            const element = this.blockElements.get(selectedBlockId);
            element.classList.add('selected');
        }
    }

    /**
     * Add a new block to canvas
     */
    addBlock(type, position = null) {
        const defaultPositions = {
            text: { x: 20, y: 20, width: 200, height: 40 },
            data: { x: 20, y: 80, width: 200, height: 40 },
            box: { x: 20, y: 140, width: 300, height: 150 },
            image: { x: 20, y: 20, width: 150, height: 150 },
            table: { x: 20, y: 20, width: 300, height: 200 },
            chart: { x: 20, y: 20, width: 300, height: 250 },
            progress: { x: 20, y: 20, width: 250, height: 50 },
            icon: { x: 20, y: 20, width: 60, height: 60 }
        };

        const config = position || defaultPositions[type] || { x: 20, y: 20 };
        config.type = type;

        const block = this.createBlockInstance(config);
        if (block) {
            this.state.addBlock(block.toJSON());
        }
    }

    /**
     * Get block element by ID
     */
    getBlockElement(blockId) {
        return this.blockElements.get(blockId);
    }

    /**
     * Clear canvas
     */
    clear() {
        this.state.setState({ blocks: [], selectedBlockId: null });
    }

    /**
     * Export canvas as image (optional feature)
     */
    async exportAsImage() {
        // This would require html2canvas library
        console.log('Export as image feature - requires html2canvas');
    }
}
