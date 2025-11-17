/**
 * PropertyPanel - Property editing panel for selected blocks
 */

export class PropertyPanel {
    constructor(stateManager) {
        this.state = stateManager;
        this.element = document.getElementById('property-content');

        this.init();
    }

    init() {
        // Subscribe to selection changes
        this.state.on('selection-changed', (blockId) => {
            this.render(blockId);
        });

        // Initial render
        this.render(null);
    }

    /**
     * Render property panel for selected block
     */
    render(blockId) {
        if (!blockId) {
            this.element.innerHTML = '<p class="placeholder">블록을 선택하세요</p>';
            return;
        }

        const block = this.state.getBlocks().find(b => b.id === blockId);
        if (!block) {
            this.element.innerHTML = '<p class="placeholder">블록을 찾을 수 없습니다</p>';
            return;
        }

        this.element.innerHTML = this.createPropertyHTML(block);
        this.attachEventListeners(block);
    }

    /**
     * Create property HTML based on block type
     */
    createPropertyHTML(block) {
        let html = `
            <div class="property-group">
                <h4>📍 위치 및 크기</h4>
                <div class="property-row">
                    <label>X 위치</label>
                    <input type="number" id="prop-x" value="${block.x}" min="0">
                </div>
                <div class="property-row">
                    <label>Y 위치</label>
                    <input type="number" id="prop-y" value="${block.y}" min="0">
                </div>
                <div class="property-row">
                    <label>너비</label>
                    <input type="number" id="prop-width" value="${block.width}" min="10">
                </div>
                <div class="property-row">
                    <label>높이</label>
                    <input type="number" id="prop-height" value="${block.height}" min="10">
                </div>
            </div>
        `;

        // Type-specific properties
        if (block.type === 'text') {
            html += this.createTextProperties(block);
        } else if (block.type === 'data') {
            html += this.createDataProperties(block);
        } else if (block.type === 'image') {
            html += this.createImageProperties(block);
        } else if (block.type === 'table') {
            html += this.createTableProperties(block);
        } else if (block.type === 'chart') {
            html += this.createChartProperties(block);
        } else if (block.type === 'progress') {
            html += this.createProgressProperties(block);
        } else if (block.type === 'icon') {
            html += this.createIconProperties(block);
        }

        // Common style properties
        html += this.createStyleProperties(block);

        // Delete button
        html += `
            <button class="btn btn-delete" id="btn-delete-block">
                <i class="fas fa-trash"></i> 블록 삭제
            </button>
        `;

        return html;
    }

    createTextProperties(block) {
        return `
            <div class="property-group">
                <h4>📝 텍스트 내용</h4>
                <div class="property-row">
                    <label>내용</label>
                    <textarea id="prop-content">${block.content}</textarea>
                </div>
            </div>
        `;
    }

    createDataProperties(block) {
        // Available data fields from daily_report_launcher.py
        const availableFields = [
            '날짜',
            '학생이름',
            '출결',
            '시험점수',
            '과제1',
            '과제2',
            '과제3',
            '다음숙제',
            '선생님코멘트'
        ];

        // Generate options HTML
        const optionsHTML = availableFields.map(field => {
            const selected = block.dataField === field ? 'selected' : '';
            return `<option value="${field}" ${selected}>${field}</option>`;
        }).join('');

        return `
            <div class="property-group">
                <h4>💾 데이터 필드</h4>
                <div class="property-row">
                    <label>필드 이름</label>
                    <select id="prop-dataField">
                        <option value="">-- 필드 선택 --</option>
                        ${optionsHTML}
                    </select>
                </div>
                <p style="font-size: 0.85rem; color: var(--text-secondary); margin-top: 8px;">
                    💡 프리뷰에서 실제 데이터로 표시됩니다
                </p>
            </div>
        `;
    }

    createImageProperties(block) {
        return `
            <div class="property-group">
                <h4>🖼️ 이미지 설정</h4>
                <div class="property-row">
                    <label>이미지 업로드</label>
                    <button class="btn btn-primary" id="btn-upload-image">
                        <i class="fas fa-upload"></i> 이미지 선택
                    </button>
                </div>
                <div class="property-row">
                    <label>이미지 URL</label>
                    <input type="text" id="prop-imageUrl" value="${block.imageUrl || ''}"
                           placeholder="https://...">
                </div>
                <div class="property-row">
                    <label>맞춤 방식</label>
                    <select id="prop-objectFit">
                        <option value="contain" ${block.objectFit === 'contain' ? 'selected' : ''}>맞춤</option>
                        <option value="cover" ${block.objectFit === 'cover' ? 'selected' : ''}>채우기</option>
                        <option value="fill" ${block.objectFit === 'fill' ? 'selected' : ''}>늘리기</option>
                    </select>
                </div>
            </div>
        `;
    }

    createTableProperties(block) {
        return `
            <div class="property-group">
                <h4>📋 표 설정</h4>
                <div class="property-row">
                    <label>행 개수</label>
                    <input type="number" id="prop-rows" value="${block.rows}" min="1" max="20">
                </div>
                <div class="property-row">
                    <label>열 개수</label>
                    <input type="number" id="prop-cols" value="${block.cols}" min="1" max="10">
                </div>
                <div class="property-row">
                    <label>
                        <input type="checkbox" id="prop-hasHeader" ${block.hasHeader ? 'checked' : ''}>
                        헤더 행 사용
                    </label>
                </div>
            </div>
        `;
    }

    createChartProperties(block) {
        return `
            <div class="property-group">
                <h4>📊 차트 설정</h4>
                <div class="property-row">
                    <label>차트 유형</label>
                    <select id="prop-chartType">
                        <option value="bar" ${block.chartType === 'bar' ? 'selected' : ''}>막대 차트</option>
                        <option value="line" ${block.chartType === 'line' ? 'selected' : ''}>선 차트</option>
                        <option value="pie" ${block.chartType === 'pie' ? 'selected' : ''}>파이 차트</option>
                        <option value="doughnut" ${block.chartType === 'doughnut' ? 'selected' : ''}>도넛 차트</option>
                    </select>
                </div>
                <div class="property-row">
                    <label>차트 제목</label>
                    <input type="text" id="prop-chartTitle" value="${block.chartTitle || ''}">
                </div>
            </div>
        `;
    }

    createProgressProperties(block) {
        return `
            <div class="property-group">
                <h4>📈 진행바 설정</h4>
                <div class="property-row">
                    <label>현재 값</label>
                    <input type="number" id="prop-value" value="${block.value}" min="0">
                </div>
                <div class="property-row">
                    <label>최대 값</label>
                    <input type="number" id="prop-max" value="${block.max}" min="1">
                </div>
                <div class="property-row">
                    <label>레이블</label>
                    <input type="text" id="prop-label" value="${block.label || ''}">
                </div>
                <div class="property-row">
                    <label>바 색상</label>
                    <input type="color" id="prop-barColor" value="${block.barColor}">
                </div>
            </div>
        `;
    }

    createIconProperties(block) {
        return `
            <div class="property-group">
                <h4>⭐ 아이콘 설정</h4>
                <div class="property-row">
                    <label>아이콘 클래스</label>
                    <input type="text" id="prop-iconClass" value="${block.iconClass}"
                           placeholder="fas fa-star">
                    <small style="font-size: 0.75rem; color: var(--text-secondary);">
                        Font Awesome 클래스명
                    </small>
                </div>
                <div class="property-row">
                    <label>아이콘 크기</label>
                    <input type="text" id="prop-iconSize" value="${block.iconSize}">
                </div>
                <div class="property-row">
                    <label>아이콘 색상</label>
                    <input type="color" id="prop-iconColor" value="${block.iconColor}">
                </div>
            </div>
        `;
    }

    createStyleProperties(block) {
        return `
            <div class="property-group">
                <h4>🎨 스타일</h4>
                <div class="property-row">
                    <label>글꼴 크기</label>
                    <input type="text" id="prop-fontSize" value="${block.styles.fontSize}">
                </div>
                <div class="property-row">
                    <label>텍스트 색상</label>
                    <input type="color" id="prop-color" value="${block.styles.color}">
                </div>
                <div class="property-row">
                    <label>배경 색상</label>
                    <input type="color" id="prop-backgroundColor" value="${block.styles.backgroundColor}">
                </div>
                <div class="property-row">
                    <label>여백</label>
                    <input type="text" id="prop-padding" value="${block.styles.padding}">
                </div>
                <div class="property-row">
                    <label>모서리 둥글기</label>
                    <input type="text" id="prop-borderRadius" value="${block.styles.borderRadius}">
                </div>
                <div class="property-row">
                    <label>테두리 두께</label>
                    <input type="text" id="prop-borderWidth" value="${block.styles.borderWidth}">
                </div>
                <div class="property-row">
                    <label>테두리 색상</label>
                    <input type="color" id="prop-borderColor" value="${block.styles.borderColor}">
                </div>
                <div class="property-row">
                    <label>텍스트 정렬</label>
                    <div class="align-buttons">
                        <button class="align-btn ${block.styles.textAlign === 'left' ? 'active' : ''}" data-align="left">
                            <i class="fas fa-align-left"></i>
                        </button>
                        <button class="align-btn ${block.styles.textAlign === 'center' ? 'active' : ''}" data-align="center">
                            <i class="fas fa-align-center"></i>
                        </button>
                        <button class="align-btn ${block.styles.textAlign === 'right' ? 'active' : ''}" data-align="right">
                            <i class="fas fa-align-right"></i>
                        </button>
                    </div>
                </div>
                <div class="property-row">
                    <label>글꼴 굵기</label>
                    <div class="btn-group">
                        <button class="btn ${block.styles.fontWeight === 'normal' ? 'active' : ''}" data-weight="normal">보통</button>
                        <button class="btn ${block.styles.fontWeight === 'bold' ? 'active' : ''}" data-weight="bold">굵게</button>
                    </div>
                </div>
            </div>
        `;
    }

    /**
     * Attach event listeners to property inputs
     */
    attachEventListeners(block) {
        const blockId = block.id;

        // Position and size
        this.addInputListener('prop-x', (value) => {
            this.state.updateBlock(blockId, { x: parseInt(value) || 0 });
        });
        this.addInputListener('prop-y', (value) => {
            this.state.updateBlock(blockId, { y: parseInt(value) || 0 });
        });
        this.addInputListener('prop-width', (value) => {
            this.state.updateBlock(blockId, { width: parseInt(value) || 10 });
        });
        this.addInputListener('prop-height', (value) => {
            this.state.updateBlock(blockId, { height: parseInt(value) || 10 });
        });

        // Type-specific properties
        if (block.type === 'text') {
            this.addInputListener('prop-content', (value) => {
                this.state.updateBlock(blockId, { content: value });
            });
        } else if (block.type === 'data') {
            this.addInputListener('prop-dataField', (value) => {
                this.state.updateBlock(blockId, { dataField: value });
            });
        }

        // Styles
        const styleProps = ['fontSize', 'color', 'backgroundColor', 'padding', 'borderRadius', 'borderWidth', 'borderColor'];
        styleProps.forEach(prop => {
            this.addInputListener(`prop-${prop}`, (value) => {
                this.state.updateBlock(blockId, {
                    styles: { ...block.styles, [prop]: value }
                });
            });
        });

        // Text align buttons
        const alignButtons = this.element.querySelectorAll('.align-btn');
        alignButtons.forEach(btn => {
            btn.addEventListener('click', () => {
                const align = btn.dataset.align;
                this.state.updateBlock(blockId, {
                    styles: { ...block.styles, textAlign: align }
                });
            });
        });

        // Font weight buttons
        const weightButtons = this.element.querySelectorAll('[data-weight]');
        weightButtons.forEach(btn => {
            btn.addEventListener('click', () => {
                const weight = btn.dataset.weight;
                this.state.updateBlock(blockId, {
                    styles: { ...block.styles, fontWeight: weight }
                });
            });
        });

        // Delete button
        const deleteBtn = this.element.querySelector('#btn-delete-block');
        if (deleteBtn) {
            deleteBtn.addEventListener('click', () => {
                if (confirm('이 블록을 삭제하시겠습니까?')) {
                    this.state.deleteBlock(blockId);
                }
            });
        }

        // Image upload button
        const uploadBtn = this.element.querySelector('#btn-upload-image');
        if (uploadBtn) {
            uploadBtn.addEventListener('click', () => {
                const input = document.getElementById('image-input');
                input.onchange = async (e) => {
                    const file = e.target.files[0];
                    if (file) {
                        const reader = new FileReader();
                        reader.onload = (event) => {
                            this.state.updateBlock(blockId, { imageData: event.target.result });
                        };
                        reader.readAsDataURL(file);
                    }
                };
                input.click();
            });
        }
    }

    /**
     * Helper to add input listener
     */
    addInputListener(id, callback) {
        const element = this.element.querySelector(`#${id}`);
        if (element) {
            element.addEventListener('input', (e) => callback(e.target.value));
            element.addEventListener('change', (e) => callback(e.target.value));
        }
    }
}
