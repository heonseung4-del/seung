/**
 * ChartBlock - Chart display block using Chart.js
 */

import { BaseBlock } from './BaseBlock.js';

export class ChartBlock extends BaseBlock {
    constructor(config = {}) {
        super({
            ...config,
            type: 'chart',
            width: config.width || 300,
            height: config.height || 250
        });

        this.chartType = config.chartType || 'bar'; // bar, line, pie, doughnut
        this.chartTitle = config.chartTitle || '차트';
        this.labels = config.labels || ['항목1', '항목2', '항목3'];
        this.datasets = config.datasets || [{
            label: '데이터',
            data: [65, 59, 80],
            backgroundColor: 'rgba(54, 162, 235, 0.5)',
            borderColor: 'rgba(54, 162, 235, 1)',
            borderWidth: 1
        }];

        this.chartInstance = null;
    }

    createElement() {
        const element = super.createElement();

        const canvas = document.createElement('canvas');
        canvas.id = `chart-${this.id}`;
        element.appendChild(canvas);

        // Create chart after element is added to DOM
        setTimeout(() => this.createChart(canvas), 0);

        return element;
    }

    createChart(canvas) {
        // Destroy existing chart if any
        if (this.chartInstance) {
            this.chartInstance.destroy();
        }

        // Check if Chart.js is loaded
        if (typeof Chart === 'undefined') {
            console.error('Chart.js is not loaded');
            return;
        }

        const ctx = canvas.getContext('2d');
        this.chartInstance = new Chart(ctx, {
            type: this.chartType,
            data: {
                labels: this.labels,
                datasets: this.datasets
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    title: {
                        display: !!this.chartTitle,
                        text: this.chartTitle
                    },
                    legend: {
                        display: true,
                        position: 'top'
                    }
                },
                scales: this.chartType === 'pie' || this.chartType === 'doughnut' ? {} : {
                    y: {
                        beginAtZero: true
                    }
                }
            }
        });
    }

    updateElement(element) {
        super.updateElement(element);

        const canvas = element.querySelector('canvas');
        if (canvas) {
            this.createChart(canvas);
        }
    }

    /**
     * Update chart data
     */
    updateChartData(labels, data) {
        this.labels = labels;
        if (this.datasets[0]) {
            this.datasets[0].data = data;
        }

        if (this.chartInstance) {
            this.chartInstance.data.labels = labels;
            this.chartInstance.data.datasets[0].data = data;
            this.chartInstance.update();
        }
    }

    /**
     * Change chart type
     */
    setChartType(type) {
        this.chartType = type;

        if (this.chartInstance) {
            this.chartInstance.config.type = type;
            this.chartInstance.update();
        }
    }

    toJSON() {
        return {
            ...super.toJSON(),
            chartType: this.chartType,
            chartTitle: this.chartTitle,
            labels: this.labels,
            datasets: this.datasets
        };
    }

    static fromJSON(data) {
        return new ChartBlock(data);
    }

    clone() {
        const data = this.toJSON();
        data.id = Date.now() + Math.random();
        data.x += 10;
        data.y += 10;
        return ChartBlock.fromJSON(data);
    }

    /**
     * Destroy chart instance (cleanup)
     */
    destroy() {
        if (this.chartInstance) {
            this.chartInstance.destroy();
            this.chartInstance = null;
        }
    }
}
