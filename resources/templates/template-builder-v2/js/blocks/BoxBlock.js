/**
 * BoxBlock - Container/background box block
 */

import { BaseBlock } from './BaseBlock.js';

export class BoxBlock extends BaseBlock {
    constructor(config = {}) {
        super({
            ...config,
            type: 'box',
            width: config.width || 300,
            height: config.height || 150
        });

        // Boxes typically have visible backgrounds
        if (!config.styles?.backgroundColor) {
            this.styles.backgroundColor = '#f8f9fa';
        }
        if (!config.styles?.borderWidth) {
            this.styles.borderWidth = '1px';
        }
        if (!config.styles?.borderColor) {
            this.styles.borderColor = '#dee2e6';
        }
        if (!config.styles?.borderRadius) {
            this.styles.borderRadius = '8px';
        }
    }

    createElement() {
        const element = super.createElement();
        // Box blocks are just visual containers
        return element;
    }

    static fromJSON(data) {
        return new BoxBlock(data);
    }

    clone() {
        const data = this.toJSON();
        data.id = Date.now() + Math.random();
        data.x += 10;
        data.y += 10;
        return BoxBlock.fromJSON(data);
    }
}
