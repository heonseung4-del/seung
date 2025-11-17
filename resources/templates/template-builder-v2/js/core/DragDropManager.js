/**
 * DragDropManager - Handle dragging and resizing of blocks
 */

export class DragDropManager {
    constructor(stateManager, canvasElement) {
        console.log('🔧 DragDropManager 생성자 호출');
        console.log('  - stateManager:', stateManager);
        console.log('  - canvasElement:', canvasElement);

        this.state = stateManager;
        this.canvas = canvasElement;

        this.isDragging = false;
        this.isResizing = false;
        this.dragStartX = 0;
        this.dragStartY = 0;
        this.dragBlockId = null;
        this.originalX = 0;
        this.originalY = 0;
        this.originalWidth = 0;
        this.originalHeight = 0;

        this.init();
    }

    init() {
        console.log('🔧 DragDropManager.init() 호출');
        console.log('  - Canvas 엘리먼트:', this.canvas);

        if (!this.canvas) {
            console.error('❌ Canvas가 null입니다!');
            return;
        }

        this.canvas.addEventListener('mousedown', this.handleMouseDown.bind(this));
        document.addEventListener('mousemove', this.handleMouseMove.bind(this));
        document.addEventListener('mouseup', this.handleMouseUp.bind(this));

        console.log('✅ 이벤트 리스너 등록 완료');
        console.log('  - mousedown on canvas');
        console.log('  - mousemove on document');
        console.log('  - mouseup on document');
    }

    handleMouseDown(e) {
        console.log('🖱️ Mouse down:', e.target);

        // Find block element - check both target and its parents
        let blockElement = e.target;

        // If clicked element is not a block, traverse up the DOM tree
        while (blockElement && blockElement !== this.canvas) {
            if (blockElement.classList && blockElement.classList.contains('block')) {
                console.log('✅ Found block:', blockElement);
                break;
            }
            blockElement = blockElement.parentElement;
        }

        // If no block found, deselect all
        if (!blockElement || !blockElement.classList.contains('block')) {
            console.log('❌ No block found, deselecting');
            this.state.deselectAll();
            return;
        }

        const blockId = Number(blockElement.dataset.id);
        console.log('🔍 Block ID:', blockId, 'type:', typeof blockId);
        console.log('🔍 Available blocks:', this.state.getBlocks().map(b => ({ id: b.id, type: b.type, idType: typeof b.id })));

        const block = this.state.getBlocks().find(b => b.id === blockId);
        if (!block) {
            console.warn('⚠️ Block not found in state:', blockId);
            console.warn('⚠️ Available IDs:', this.state.getBlocks().map(b => b.id));
            return;
        }

        // Select the block
        this.state.selectBlock(blockId);
        console.log('✨ Block selected:', blockId);

        const rect = blockElement.getBoundingClientRect();
        const canvasRect = this.canvas.getBoundingClientRect();

        // Check if clicking on resize handle (bottom-right corner)
        const isNearBottomRight = (
            e.clientX > rect.right - 15 &&
            e.clientY > rect.bottom - 15
        );

        if (isNearBottomRight) {
            // Start resizing
            console.log('📏 Start resizing');
            this.isResizing = true;
            this.dragBlockId = blockId;
            this.dragStartX = e.clientX;
            this.dragStartY = e.clientY;
            this.originalWidth = block.width;
            this.originalHeight = block.height;
            e.preventDefault();
            e.stopPropagation();
        } else {
            // Start dragging
            console.log('🚀 Start dragging');
            this.isDragging = true;
            this.dragBlockId = blockId;
            this.dragStartX = e.clientX;
            this.dragStartY = e.clientY;
            this.originalX = block.x;
            this.originalY = block.y;
            e.preventDefault();
            e.stopPropagation();
        }
    }

    handleMouseMove(e) {
        if (!this.isDragging && !this.isResizing) return;

        const dx = e.clientX - this.dragStartX;
        const dy = e.clientY - this.dragStartY;

        if (this.isDragging) {
            // Update block position
            const newX = Math.max(0, this.originalX + dx);
            const newY = Math.max(0, this.originalY + dy);

            console.log(`📍 Moving to: (${newX}, ${newY})`);

            this.state.updateBlock(this.dragBlockId, {
                x: newX,
                y: newY
            });
        } else if (this.isResizing) {
            // Update block size
            const newWidth = Math.max(50, this.originalWidth + dx);
            const newHeight = Math.max(30, this.originalHeight + dy);

            console.log(`📐 Resizing to: ${newWidth}×${newHeight}`);

            this.state.updateBlock(this.dragBlockId, {
                width: newWidth,
                height: newHeight
            });
        }
    }

    handleMouseUp(e) {
        if (this.isDragging || this.isResizing) {
            this.isDragging = false;
            this.isResizing = false;
            this.dragBlockId = null;
        }
    }

    /**
     * Snap value to grid
     */
    snapToGrid(value, gridSize = 10) {
        return Math.round(value / gridSize) * gridSize;
    }

    /**
     * Check if block is within canvas bounds
     */
    isWithinBounds(block, canvas) {
        return (
            block.x >= 0 &&
            block.y >= 0 &&
            block.x + block.width <= canvas.width &&
            block.y + block.height <= canvas.height
        );
    }

    /**
     * Cleanup
     */
    destroy() {
        this.canvas.removeEventListener('mousedown', this.handleMouseDown);
        document.removeEventListener('mousemove', this.handleMouseMove);
        document.removeEventListener('mouseup', this.handleMouseUp);
    }
}
