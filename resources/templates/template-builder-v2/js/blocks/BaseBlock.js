/**
 * BaseBlock - Base class for all block types
 */

export class BaseBlock {
    constructor(config = {}) {
        // Generate a unique ID using timestamp and counter
        this.id = config.id || BaseBlock.generateId();
        this.type = config.type || 'base';
        this.x = config.x || 0;
        this.y = config.y || 0;
        this.width = config.width || 200;
        this.height = config.height || 40;

        this.styles = {
            fontSize: config.styles?.fontSize || '16px',
            color: config.styles?.color || '#000000',
            backgroundColor: config.styles?.backgroundColor || 'transparent',
            padding: config.styles?.padding || '8px',
            borderRadius: config.styles?.borderRadius || '0px',
            borderWidth: config.styles?.borderWidth || '0px',
            borderColor: config.styles?.borderColor || '#000000',
            borderStyle: config.styles?.borderStyle || 'solid',
            textAlign: config.styles?.textAlign || 'left',
            fontWeight: config.styles?.fontWeight || 'normal',
            fontFamily: config.styles?.fontFamily || 'inherit'
        };
    }

    /**
     * Create DOM element for this block
     */
    createElement() {
        const element = document.createElement('div');
        element.className = `block ${this.type}-block`;
        element.dataset.id = this.id;
        element.dataset.type = this.type;

        this.updateElement(element);

        return element;
    }

    /**
     * Update DOM element with current properties
     */
    updateElement(element) {
        // Position and size
        element.style.left = `${this.x}px`;
        element.style.top = `${this.y}px`;
        element.style.width = `${this.width}px`;
        element.style.height = `${this.height}px`;

        // Styles
        element.style.fontSize = this.styles.fontSize;
        element.style.color = this.styles.color;
        element.style.backgroundColor = this.styles.backgroundColor;
        element.style.padding = this.styles.padding;
        element.style.borderRadius = this.styles.borderRadius;
        element.style.border = `${this.styles.borderWidth} ${this.styles.borderStyle} ${this.styles.borderColor}`;
        element.style.textAlign = this.styles.textAlign;
        element.style.fontWeight = this.styles.fontWeight;
        element.style.fontFamily = this.styles.fontFamily;
    }

    /**
     * Convert block to JSON for saving
     */
    toJSON() {
        return {
            id: this.id,
            type: this.type,
            x: this.x,
            y: this.y,
            width: this.width,
            height: this.height,
            styles: { ...this.styles }
        };
    }

    /**
     * Create block from JSON data
     */
    static fromJSON(data) {
        return new BaseBlock(data);
    }

    /**
     * Clone this block
     */
    clone() {
        const data = this.toJSON();
        data.id = BaseBlock.generateId();
        data.x += 10;
        data.y += 10;
        return BaseBlock.fromJSON(data);
    }

    /**
     * Generate a unique ID for blocks
     */
    static generateId() {
        // Use a counter to ensure uniqueness
        if (!BaseBlock._idCounter) {
            BaseBlock._idCounter = 1;
        }
        return BaseBlock._idCounter++;
    }

    /**
     * Get display name for this block type
     */
    getTypeName() {
        const typeNames = {
            'text': '텍스트',
            'data': '데이터',
            'box': '박스',
            'image': '이미지',
            'table': '표',
            'chart': '차트',
            'progress': '진행바',
            'icon': '아이콘'
        };
        return typeNames[this.type] || this.type;
    }

    /**
     * Validate block properties
     */
    validate() {
        const errors = [];

        if (this.x < 0) errors.push('X position cannot be negative');
        if (this.y < 0) errors.push('Y position cannot be negative');
        if (this.width < 10) errors.push('Width must be at least 10px');
        if (this.height < 10) errors.push('Height must be at least 10px');

        return {
            valid: errors.length === 0,
            errors
        };
    }
}
