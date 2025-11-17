/**
 * DataBlock - Dynamic data field block
 */

import { BaseBlock } from './BaseBlock.js';

export class DataBlock extends BaseBlock {
    constructor(config = {}) {
        super({
            ...config,
            type: 'data'
        });

        this.content = config.content || '데이터 필드';
        this.dataField = config.dataField || '필드명';
    }

    createElement() {
        const element = super.createElement();
        element.textContent = `{${this.dataField}}`;
        return element;
    }

    updateElement(element) {
        super.updateElement(element);
        element.textContent = `{${this.dataField}}`;
    }

    /**
     * Render with actual data (for preview)
     */
    renderWithData(data) {
        const element = this.createElement();
        const value = data[this.dataField] || `{${this.dataField}}`;
        element.textContent = value;
        return element;
    }

    toJSON() {
        return {
            ...super.toJSON(),
            content: this.content,
            dataField: this.dataField
        };
    }

    static fromJSON(data) {
        return new DataBlock(data);
    }

    clone() {
        const data = this.toJSON();
        data.id = Date.now() + Math.random();
        data.x += 10;
        data.y += 10;
        return DataBlock.fromJSON(data);
    }
}
