/**
 * TextBlock - Static text display block
 */

import { BaseBlock } from './BaseBlock.js';

export class TextBlock extends BaseBlock {
    constructor(config = {}) {
        super({
            ...config,
            type: 'text'
        });

        this.content = config.content || '텍스트';
    }

    createElement() {
        const element = super.createElement();
        element.textContent = this.content;
        return element;
    }

    updateElement(element) {
        super.updateElement(element);
        element.textContent = this.content;
    }

    toJSON() {
        return {
            ...super.toJSON(),
            content: this.content
        };
    }

    static fromJSON(data) {
        return new TextBlock(data);
    }

    clone() {
        const data = this.toJSON();
        data.id = Date.now() + Math.random();
        data.x += 10;
        data.y += 10;
        return TextBlock.fromJSON(data);
    }
}
