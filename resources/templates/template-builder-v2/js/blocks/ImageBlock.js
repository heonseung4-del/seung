/**
 * ImageBlock - Image display block
 */

import { BaseBlock } from './BaseBlock.js';

export class ImageBlock extends BaseBlock {
    constructor(config = {}) {
        super({
            ...config,
            type: 'image',
            width: config.width || 150,
            height: config.height || 150
        });

        this.imageData = config.imageData || null; // Base64 encoded image
        this.imageUrl = config.imageUrl || null;   // External URL
        this.altText = config.altText || '이미지';
        this.objectFit = config.objectFit || 'contain'; // contain, cover, fill
    }

    createElement() {
        const element = super.createElement();

        if (this.imageData || this.imageUrl) {
            const img = document.createElement('img');
            img.src = this.imageData || this.imageUrl;
            img.alt = this.altText;
            img.style.width = '100%';
            img.style.height = '100%';
            img.style.objectFit = this.objectFit;
            element.appendChild(img);
        } else {
            element.classList.add('empty');
        }

        return element;
    }

    updateElement(element) {
        super.updateElement(element);

        // Clear previous content
        element.innerHTML = '';
        element.classList.remove('empty');

        if (this.imageData || this.imageUrl) {
            const img = document.createElement('img');
            img.src = this.imageData || this.imageUrl;
            img.alt = this.altText;
            img.style.width = '100%';
            img.style.height = '100%';
            img.style.objectFit = this.objectFit;
            element.appendChild(img);
        } else {
            element.classList.add('empty');
        }
    }

    /**
     * Set image from File object
     */
    async setImageFromFile(file) {
        return new Promise((resolve, reject) => {
            const reader = new FileReader();
            reader.onload = (e) => {
                this.imageData = e.target.result;
                resolve(this.imageData);
            };
            reader.onerror = reject;
            reader.readAsDataURL(file);
        });
    }

    toJSON() {
        return {
            ...super.toJSON(),
            imageData: this.imageData,
            imageUrl: this.imageUrl,
            altText: this.altText,
            objectFit: this.objectFit
        };
    }

    static fromJSON(data) {
        return new ImageBlock(data);
    }

    clone() {
        const data = this.toJSON();
        data.id = Date.now() + Math.random();
        data.x += 10;
        data.y += 10;
        return ImageBlock.fromJSON(data);
    }
}
