/**
 * TableBlock - Table display block
 */

import { BaseBlock } from './BaseBlock.js';

export class TableBlock extends BaseBlock {
    constructor(config = {}) {
        super({
            ...config,
            type: 'table',
            width: config.width || 300,
            height: config.height || 200
        });

        this.rows = config.rows || 3;
        this.cols = config.cols || 3;
        this.hasHeader = config.hasHeader !== false;
        this.data = config.data || this.generateEmptyData();
    }

    generateEmptyData() {
        const data = [];
        for (let r = 0; r < this.rows; r++) {
            const row = [];
            for (let c = 0; c < this.cols; c++) {
                if (r === 0 && this.hasHeader) {
                    row.push(`헤더 ${c + 1}`);
                } else {
                    row.push(`셀 ${r},${c}`);
                }
            }
            data.push(row);
        }
        return data;
    }

    createElement() {
        const element = super.createElement();
        element.appendChild(this.createTable());
        return element;
    }

    createTable() {
        const table = document.createElement('table');
        table.className = 'table-content';

        for (let r = 0; r < this.rows; r++) {
            const tr = document.createElement('tr');

            for (let c = 0; c < this.cols; c++) {
                const cell = (r === 0 && this.hasHeader)
                    ? document.createElement('th')
                    : document.createElement('td');

                const cellData = this.data[r]?.[c] || '';
                cell.textContent = cellData;
                cell.dataset.row = r;
                cell.dataset.col = c;

                tr.appendChild(cell);
            }

            table.appendChild(tr);
        }

        return table;
    }

    updateElement(element) {
        super.updateElement(element);
        element.innerHTML = '';
        element.appendChild(this.createTable());
    }

    /**
     * Update cell data
     */
    setCellData(row, col, value) {
        if (!this.data[row]) {
            this.data[row] = [];
        }
        this.data[row][col] = value;
    }

    /**
     * Get cell data
     */
    getCellData(row, col) {
        return this.data[row]?.[col] || '';
    }

    /**
     * Set table dimensions
     */
    setDimensions(rows, cols) {
        this.rows = rows;
        this.cols = cols;

        // Preserve existing data, add empty cells for new dimensions
        const newData = [];
        for (let r = 0; r < rows; r++) {
            const row = [];
            for (let c = 0; c < cols; c++) {
                row.push(this.data[r]?.[c] || '');
            }
            newData.push(row);
        }
        this.data = newData;
    }

    toJSON() {
        return {
            ...super.toJSON(),
            rows: this.rows,
            cols: this.cols,
            hasHeader: this.hasHeader,
            data: this.data
        };
    }

    static fromJSON(data) {
        return new TableBlock(data);
    }

    clone() {
        const data = this.toJSON();
        data.id = Date.now() + Math.random();
        data.x += 10;
        data.y += 10;
        return TableBlock.fromJSON(data);
    }
}
