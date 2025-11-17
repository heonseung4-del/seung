/**
 * IconBlock - Icon display block using Font Awesome
 */

import { BaseBlock } from './BaseBlock.js';

export class IconBlock extends BaseBlock {
    constructor(config = {}) {
        super({
            ...config,
            type: 'icon',
            width: config.width || 60,
            height: config.height || 60
        });

        this.iconClass = config.iconClass || 'fas fa-star';
        this.iconColor = config.iconColor || '#0d6efd';
        this.iconSize = config.iconSize || '32px';
    }

    createElement() {
        const element = super.createElement();

        const icon = document.createElement('i');
        icon.className = this.iconClass;
        icon.style.fontSize = this.iconSize;
        icon.style.color = this.iconColor;

        element.appendChild(icon);

        return element;
    }

    updateElement(element) {
        super.updateElement(element);

        element.innerHTML = '';

        const icon = document.createElement('i');
        icon.className = this.iconClass;
        icon.style.fontSize = this.iconSize;
        icon.style.color = this.iconColor;

        element.appendChild(icon);
    }

    /**
     * Set icon
     */
    setIcon(iconClass) {
        this.iconClass = iconClass;
    }

    toJSON() {
        return {
            ...super.toJSON(),
            iconClass: this.iconClass,
            iconColor: this.iconColor,
            iconSize: this.iconSize
        };
    }

    static fromJSON(data) {
        return new IconBlock(data);
    }

    clone() {
        const data = this.toJSON();
        data.id = Date.now() + Math.random();
        data.x += 10;
        data.y += 10;
        return IconBlock.fromJSON(data);
    }
}
