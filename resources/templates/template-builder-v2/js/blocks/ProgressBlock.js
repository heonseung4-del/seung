/**
 * ProgressBlock - Progress bar display block
 */

import { BaseBlock } from './BaseBlock.js';

export class ProgressBlock extends BaseBlock {
    constructor(config = {}) {
        super({
            ...config,
            type: 'progress',
            width: config.width || 250,
            height: config.height || 50
        });

        this.value = config.value || 0;
        this.max = config.max || 100;
        this.showLabel = config.showLabel !== false;
        this.label = config.label || '';
        this.barColor = config.barColor || '#0d6efd';
        this.backgroundColor = config.backgroundColor || '#e9ecef';
        this.showPercentage = config.showPercentage !== false;
    }

    createElement() {
        const element = super.createElement();
        element.innerHTML = this.createProgressHTML();
        return element;
    }

    createProgressHTML() {
        const percentage = Math.round((this.value / this.max) * 100);

        return `
            ${this.label ? `<div class="progress-label">${this.label}</div>` : ''}
            <div class="progress-container" style="background-color: ${this.backgroundColor}">
                <div class="progress-bar" style="width: ${percentage}%; background-color: ${this.barColor}">
                    ${this.showPercentage ? `${percentage}%` : ''}
                </div>
            </div>
        `;
    }

    updateElement(element) {
        super.updateElement(element);
        element.innerHTML = this.createProgressHTML();
    }

    /**
     * Set progress value
     */
    setValue(value) {
        this.value = Math.max(0, Math.min(this.max, value));
    }

    /**
     * Get percentage
     */
    getPercentage() {
        return Math.round((this.value / this.max) * 100);
    }

    toJSON() {
        return {
            ...super.toJSON(),
            value: this.value,
            max: this.max,
            showLabel: this.showLabel,
            label: this.label,
            barColor: this.barColor,
            backgroundColor: this.backgroundColor,
            showPercentage: this.showPercentage
        };
    }

    static fromJSON(data) {
        return new ProgressBlock(data);
    }

    clone() {
        const data = this.toJSON();
        data.id = Date.now() + Math.random();
        data.x += 10;
        data.y += 10;
        return ProgressBlock.fromJSON(data);
    }
}
