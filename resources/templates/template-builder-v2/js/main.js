/**
 * Main App Entry Point
 */

import { stateManager } from './core/StateManager.js';
import { DragDropManager } from './core/DragDropManager.js';
import { Canvas } from './components/Canvas.js';
import { PropertyPanel } from './components/PropertyPanel.js';
import { PresetPanel } from './components/PresetPanel.js';
import { Toolbar } from './components/Toolbar.js';
import { PreviewPanel } from './components/PreviewPanel.js';

class TemplateBuilderApp {
    constructor() {
        this.state = stateManager;
        this.components = {};

        this.init();
    }

    init() {
        console.log('🚀 Template Builder v2 초기화 중...');

        // Initialize components
        this.components.canvas = new Canvas(this.state);
        console.log('✅ Canvas 초기화 완료');

        this.components.propertyPanel = new PropertyPanel(this.state);
        console.log('✅ PropertyPanel 초기화 완료');

        this.components.toolbar = new Toolbar(this.state);
        console.log('✅ Toolbar 초기화 완료');

        this.components.previewPanel = new PreviewPanel(this.state);
        console.log('✅ PreviewPanel 초기화 완료');

        this.components.presetPanel = new PresetPanel(this.state, this.components.canvas);
        console.log('✅ PresetPanel 초기화 완료');

        // Initialize drag and drop
        const canvasElement = document.getElementById('canvas');
        console.log('🎯 Canvas 엘리먼트:', canvasElement);

        if (!canvasElement) {
            console.error('❌ Canvas 엘리먼트를 찾을 수 없습니다!');
            return;
        }

        this.components.dragDropManager = new DragDropManager(this.state, canvasElement);
        console.log('✅ DragDropManager 초기화 완료:', this.components.dragDropManager);

        // Add welcome message
        this.showWelcome();

        console.log('✅ Template Builder v2 준비 완료!');
        console.log('📦 모든 컴포넌트:', this.components);
    }

    showWelcome() {
        // Check if this is first visit
        const hasVisited = localStorage.getItem('templateBuilderVisited');

        if (!hasVisited) {
            setTimeout(() => {
                alert(`🎉 Template Builder v2에 오신 것을 환영합니다!

📝 사용 방법:
1. 왼쪽에서 프리셋을 선택하거나 블록을 추가하세요
2. 블록을 클릭하여 선택하고 드래그하여 이동하세요
3. 오른쪽 패널에서 속성을 편집하세요
4. 👁️ 프리뷰 버튼으로 실제 데이터 미리보기
5. 💾 저장 버튼으로 템플릿 저장

⌨️ 단축키:
- Ctrl+Z: 실행 취소
- Ctrl+Y: 다시 실행
- Ctrl+S: 저장
- Ctrl+D: 블록 복제
- Delete: 블록 삭제

즐거운 디자인 되세요! 😊`);

                localStorage.setItem('templateBuilderVisited', 'true');
            }, 500);
        }
    }
}

// Initialize app when DOM is loaded
console.log('📄 main.js 로드됨');

document.addEventListener('DOMContentLoaded', () => {
    console.log('📄 DOMContentLoaded 이벤트 발생');
    window.app = new TemplateBuilderApp();
    console.log('📄 TemplateBuilderApp 인스턴스 생성 완료:', window.app);
});

// Expose to window for debugging
window.stateManager = stateManager;
console.log('📄 stateManager를 window에 노출:', stateManager);
