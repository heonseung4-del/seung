/**
 * StateManager - 애플리케이션 상태 관리
 * 옵저버 패턴을 사용하여 상태 변경 시 자동으로 UI 업데이트
 */

export class StateManager {
    constructor() {
        this.state = {
            // Canvas settings
            canvas: {
                width: 375,
                height: 800
            },

            // All blocks in the canvas
            blocks: [],

            // Currently selected block ID
            selectedBlockId: null,

            // Preview mode
            previewMode: false,
            previewData: {
                '학생이름': '홍길동',
                '날짜': '2024-03-15',
                '시험점수': '95',
                '과제평가': 'A+',
                '출석률': '100%',
                '숙제완료': '5/5',
                '선생님코멘트': '매우 우수합니다!'
            },

            // History for undo/redo
            history: [],
            historyIndex: -1,
            maxHistory: 50
        };

        // Event listeners
        this.listeners = new Map();

        // Auto-save timer
        this.autoSaveTimer = null;
    }

    /**
     * Get current state (immutable)
     */
    getState() {
        return JSON.parse(JSON.stringify(this.state));
    }

    /**
     * Update state and notify listeners
     */
    setState(updates) {
        const oldState = this.getState();
        Object.assign(this.state, updates);

        // Emit general state change
        this.emit('state-changed', this.state);

        // Emit specific events based on what changed
        if (updates.blocks !== undefined) {
            this.emit('blocks-changed', this.state.blocks);
        }
        if (updates.selectedBlockId !== undefined) {
            this.emit('selection-changed', this.state.selectedBlockId);
        }
        if (updates.canvas !== undefined) {
            this.emit('canvas-changed', this.state.canvas);
        }
        if (updates.previewMode !== undefined) {
            this.emit('preview-mode-changed', this.state.previewMode);
        }

        // Add to history (except for selection changes)
        if (updates.blocks !== undefined || updates.canvas !== undefined) {
            this.addToHistory();
        }
    }

    /**
     * Get canvas settings
     */
    getCanvas() {
        return { ...this.state.canvas };
    }

    /**
     * Update canvas size
     */
    setCanvasSize(width, height) {
        this.setState({
            canvas: { width, height }
        });
    }

    /**
     * Get all blocks
     */
    getBlocks() {
        return [...this.state.blocks];
    }

    /**
     * Add a new block
     */
    addBlock(block) {
        const blocks = [...this.state.blocks, block];
        this.setState({ blocks });
        this.selectBlock(block.id);
    }

    /**
     * Update a block
     */
    updateBlock(blockId, updates) {
        const blocks = this.state.blocks.map(block =>
            block.id === blockId ? { ...block, ...updates } : block
        );
        this.setState({ blocks });
    }

    /**
     * Delete a block
     */
    deleteBlock(blockId) {
        const blocks = this.state.blocks.filter(block => block.id !== blockId);
        this.setState({
            blocks,
            selectedBlockId: null
        });
    }

    /**
     * Get selected block
     */
    getSelectedBlock() {
        return this.state.blocks.find(block => block.id === this.state.selectedBlockId);
    }

    /**
     * Select a block
     */
    selectBlock(blockId) {
        this.setState({ selectedBlockId: blockId });
    }

    /**
     * Deselect all blocks
     */
    deselectAll() {
        this.setState({ selectedBlockId: null });
    }

    /**
     * Duplicate a block
     */
    duplicateBlock(blockId) {
        const block = this.state.blocks.find(b => b.id === blockId);
        if (!block) return;

        const newBlock = {
            ...JSON.parse(JSON.stringify(block)),
            id: Date.now(),
            x: block.x + 10,
            y: block.y + 10
        };

        this.addBlock(newBlock);
    }

    /**
     * Load template from JSON
     */
    loadTemplate(templateData) {
        this.setState({
            canvas: templateData.canvas || { width: 375, height: 800 },
            blocks: templateData.blocks || [],
            selectedBlockId: null
        });

        // Clear history
        this.state.history = [];
        this.state.historyIndex = -1;
    }

    /**
     * Export template to JSON
     */
    exportTemplate() {
        return {
            canvas: this.state.canvas,
            blocks: this.state.blocks
        };
    }

    /**
     * Add to history for undo/redo
     */
    addToHistory() {
        const snapshot = {
            canvas: { ...this.state.canvas },
            blocks: JSON.parse(JSON.stringify(this.state.blocks))
        };

        // Remove any history after current index
        this.state.history = this.state.history.slice(0, this.state.historyIndex + 1);

        // Add new snapshot
        this.state.history.push(snapshot);

        // Limit history size
        if (this.state.history.length > this.state.maxHistory) {
            this.state.history.shift();
        } else {
            this.state.historyIndex++;
        }

        this.emit('history-changed', {
            canUndo: this.canUndo(),
            canRedo: this.canRedo()
        });
    }

    /**
     * Undo
     */
    undo() {
        if (!this.canUndo()) return;

        this.state.historyIndex--;
        const snapshot = this.state.history[this.state.historyIndex];

        this.state.canvas = { ...snapshot.canvas };
        this.state.blocks = JSON.parse(JSON.stringify(snapshot.blocks));
        this.state.selectedBlockId = null;

        this.emit('state-changed', this.state);
        this.emit('blocks-changed', this.state.blocks);
        this.emit('canvas-changed', this.state.canvas);
        this.emit('selection-changed', null);
        this.emit('history-changed', {
            canUndo: this.canUndo(),
            canRedo: this.canRedo()
        });
    }

    /**
     * Redo
     */
    redo() {
        if (!this.canRedo()) return;

        this.state.historyIndex++;
        const snapshot = this.state.history[this.state.historyIndex];

        this.state.canvas = { ...snapshot.canvas };
        this.state.blocks = JSON.parse(JSON.stringify(snapshot.blocks));
        this.state.selectedBlockId = null;

        this.emit('state-changed', this.state);
        this.emit('blocks-changed', this.state.blocks);
        this.emit('canvas-changed', this.state.canvas);
        this.emit('selection-changed', null);
        this.emit('history-changed', {
            canUndo: this.canUndo(),
            canRedo: this.canRedo()
        });
    }

    /**
     * Can undo?
     */
    canUndo() {
        return this.state.historyIndex > 0;
    }

    /**
     * Can redo?
     */
    canRedo() {
        return this.state.historyIndex < this.state.history.length - 1;
    }

    /**
     * Subscribe to events
     */
    on(event, callback) {
        if (!this.listeners.has(event)) {
            this.listeners.set(event, []);
        }
        this.listeners.get(event).push(callback);
    }

    /**
     * Unsubscribe from events
     */
    off(event, callback) {
        if (!this.listeners.has(event)) return;
        const callbacks = this.listeners.get(event);
        const index = callbacks.indexOf(callback);
        if (index > -1) {
            callbacks.splice(index, 1);
        }
    }

    /**
     * Emit an event
     */
    emit(event, data) {
        if (!this.listeners.has(event)) return;
        const callbacks = this.listeners.get(event);
        callbacks.forEach(callback => {
            try {
                callback(data);
            } catch (error) {
                console.error(`Error in event listener for ${event}:`, error);
            }
        });
    }

    /**
     * Toggle preview mode
     */
    togglePreviewMode() {
        this.setState({ previewMode: !this.state.previewMode });
    }

    /**
     * Update preview data
     */
    updatePreviewData(key, value) {
        const previewData = { ...this.state.previewData, [key]: value };
        this.setState({ previewData });
        this.emit('preview-data-changed', previewData);
    }

    /**
     * Get preview data
     */
    getPreviewData() {
        return { ...this.state.previewData };
    }
}

// Create singleton instance
export const stateManager = new StateManager();
