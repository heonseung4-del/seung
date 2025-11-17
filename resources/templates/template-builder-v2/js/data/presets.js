/**
 * Preset Templates - Beautiful pre-defined templates
 */

export const presets = [
    {
        name: '✨ 프리미엄 리포트',
        icon: '⭐',
        template: {
            canvas: { width: 375, height: 900 },
            blocks: [
                // Gradient Header Background
                {
                    id: 1,
                    type: 'box',
                    x: 0,
                    y: 0,
                    width: 375,
                    height: 120,
                    styles: {
                        fontSize: '16px',
                        color: '#ffffff',
                        backgroundColor: '#667eea',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'normal'
                    }
                },
                // Title
                {
                    id: 2,
                    type: 'text',
                    x: 20,
                    y: 35,
                    width: 335,
                    height: 50,
                    content: '⭐ 일일 학습 리포트',
                    styles: {
                        fontSize: '28px',
                        color: '#ffffff',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold',
                        fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif'
                    }
                },
                // Student Info Card
                {
                    id: 3,
                    type: 'box',
                    x: 15,
                    y: 140,
                    width: 345,
                    height: 100,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: '#ffffff',
                        padding: '20px',
                        borderRadius: '16px',
                        borderWidth: '0px',
                        borderColor: '#dee2e6',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                // Student Name Label
                {
                    id: 4,
                    type: 'text',
                    x: 35,
                    y: 155,
                    width: 80,
                    height: 30,
                    content: '👤 학생',
                    styles: {
                        fontSize: '14px',
                        color: '#8b95a5',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: '600'
                    }
                },
                // Student Name Data
                {
                    id: 5,
                    type: 'data',
                    x: 35,
                    y: 185,
                    width: 150,
                    height: 35,
                    dataField: '학생이름',
                    styles: {
                        fontSize: '20px',
                        color: '#2d3748',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'bold'
                    }
                },
                // Date Label
                {
                    id: 6,
                    type: 'text',
                    x: 210,
                    y: 155,
                    width: 80,
                    height: 30,
                    content: '📅 날짜',
                    styles: {
                        fontSize: '14px',
                        color: '#8b95a5',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: '600'
                    }
                },
                // Date Data
                {
                    id: 7,
                    type: 'data',
                    x: 210,
                    y: 185,
                    width: 130,
                    height: 35,
                    dataField: '날짜',
                    styles: {
                        fontSize: '16px',
                        color: '#2d3748',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: '600'
                    }
                },
                // Score Section
                {
                    id: 8,
                    type: 'box',
                    x: 15,
                    y: 260,
                    width: 345,
                    height: 140,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: '#f0f4ff',
                        padding: '20px',
                        borderRadius: '16px',
                        borderWidth: '0px',
                        borderColor: '#dee2e6',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 9,
                    type: 'text',
                    x: 35,
                    y: 275,
                    width: 305,
                    height: 35,
                    content: '🎯 시험 점수',
                    styles: {
                        fontSize: '18px',
                        color: '#4c51bf',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold'
                    }
                },
                {
                    id: 10,
                    type: 'data',
                    x: 35,
                    y: 315,
                    width: 305,
                    height: 65,
                    dataField: '시험점수',
                    styles: {
                        fontSize: '48px',
                        color: '#667eea',
                        backgroundColor: 'transparent',
                        padding: '10px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold'
                    }
                },
                // Homework Progress
                {
                    id: 11,
                    type: 'box',
                    x: 15,
                    y: 420,
                    width: 345,
                    height: 110,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: '#ffffff',
                        padding: '20px',
                        borderRadius: '16px',
                        borderWidth: '0px',
                        borderColor: '#dee2e6',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 12,
                    type: 'text',
                    x: 35,
                    y: 435,
                    width: 200,
                    height: 30,
                    content: '✅ 숙제 완료율',
                    styles: {
                        fontSize: '18px',
                        color: '#2d3748',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'bold'
                    }
                },
                {
                    id: 13,
                    type: 'progress',
                    x: 35,
                    y: 475,
                    width: 305,
                    height: 35,
                    value: 85,
                    max: 100,
                    label: '',
                    barColor: '#48bb78',
                    backgroundColor: '#e2e8f0',
                    showPercentage: true,
                    styles: {
                        fontSize: '14px',
                        color: '#ffffff',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '8px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: '600'
                    }
                },
                // Teacher Comment
                {
                    id: 14,
                    type: 'box',
                    x: 15,
                    y: 550,
                    width: 345,
                    height: 160,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: '#fffbeb',
                        padding: '20px',
                        borderRadius: '16px',
                        borderWidth: '2px',
                        borderColor: '#fbbf24',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 15,
                    type: 'text',
                    x: 35,
                    y: 565,
                    width: 250,
                    height: 35,
                    content: '💬 선생님 코멘트',
                    styles: {
                        fontSize: '18px',
                        color: '#d97706',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'bold'
                    }
                },
                {
                    id: 16,
                    type: 'data',
                    x: 35,
                    y: 605,
                    width: 305,
                    height: 90,
                    dataField: '선생님코멘트',
                    styles: {
                        fontSize: '15px',
                        color: '#78350f',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal',
                        fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif'
                    }
                },
                // Footer
                {
                    id: 17,
                    type: 'text',
                    x: 20,
                    y: 730,
                    width: 335,
                    height: 30,
                    content: '오늘도 열심히 공부한 당신, 최고예요! 🌟',
                    styles: {
                        fontSize: '14px',
                        color: '#8b95a5',
                        backgroundColor: 'transparent',
                        padding: '10px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'normal',
                        fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif'
                    }
                }
            ]
        }
    },
    {
        name: '📊 상세 분석',
        icon: '📊',
        template: {
            canvas: { width: 375, height: 1100 },
            blocks: [
                // Header
                {
                    id: 101,
                    type: 'box',
                    x: 0,
                    y: 0,
                    width: 375,
                    height: 100,
                    styles: {
                        fontSize: '16px',
                        color: '#ffffff',
                        backgroundColor: '#1a365d',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 102,
                    type: 'text',
                    x: 20,
                    y: 30,
                    width: 335,
                    height: 40,
                    content: '📊 학습 분석 리포트',
                    styles: {
                        fontSize: '26px',
                        color: '#ffffff',
                        backgroundColor: 'transparent',
                        padding: '10px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold'
                    }
                },
                // Student Info
                {
                    id: 103,
                    type: 'box',
                    x: 15,
                    y: 120,
                    width: 345,
                    height: 80,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: '#ffffff',
                        padding: '15px',
                        borderRadius: '12px',
                        borderWidth: '1px',
                        borderColor: '#e2e8f0',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 104,
                    type: 'text',
                    x: 30,
                    y: 130,
                    width: 100,
                    height: 25,
                    content: '학생 이름',
                    styles: {
                        fontSize: '13px',
                        color: '#718096',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: '600'
                    }
                },
                {
                    id: 105,
                    type: 'data',
                    x: 30,
                    y: 155,
                    width: 150,
                    height: 30,
                    dataField: '학생이름',
                    styles: {
                        fontSize: '18px',
                        color: '#1a202c',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'bold'
                    }
                },
                {
                    id: 106,
                    type: 'text',
                    x: 210,
                    y: 130,
                    width: 80,
                    height: 25,
                    content: '분석 날짜',
                    styles: {
                        fontSize: '13px',
                        color: '#718096',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: '600'
                    }
                },
                {
                    id: 107,
                    type: 'data',
                    x: 210,
                    y: 155,
                    width: 130,
                    height: 30,
                    dataField: '날짜',
                    styles: {
                        fontSize: '15px',
                        color: '#1a202c',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: '600'
                    }
                },
                // Chart Section
                {
                    id: 108,
                    type: 'box',
                    x: 15,
                    y: 220,
                    width: 345,
                    height: 280,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: '#ffffff',
                        padding: '20px',
                        borderRadius: '12px',
                        borderWidth: '1px',
                        borderColor: '#e2e8f0',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 109,
                    type: 'text',
                    x: 35,
                    y: 235,
                    width: 200,
                    height: 30,
                    content: '📈 과목별 성적',
                    styles: {
                        fontSize: '18px',
                        color: '#2d3748',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'bold'
                    }
                },
                {
                    id: 110,
                    type: 'chart',
                    x: 35,
                    y: 270,
                    width: 305,
                    height: 210,
                    chartType: 'bar',
                    chartTitle: '',
                    labels: ['국어', '영어', '수학', '과학', '사회'],
                    datasets: [{
                        label: '점수',
                        data: [85, 92, 78, 88, 90],
                        backgroundColor: [
                            'rgba(99, 102, 241, 0.8)',
                            'rgba(34, 197, 94, 0.8)',
                            'rgba(251, 146, 60, 0.8)',
                            'rgba(236, 72, 153, 0.8)',
                            'rgba(14, 165, 233, 0.8)'
                        ],
                        borderColor: [
                            'rgb(99, 102, 241)',
                            'rgb(34, 197, 94)',
                            'rgb(251, 146, 60)',
                            'rgb(236, 72, 153)',
                            'rgb(14, 165, 233)'
                        ],
                        borderWidth: 2
                    }],
                    styles: {
                        fontSize: '14px',
                        color: '#000000',
                        backgroundColor: 'transparent',
                        padding: '10px',
                        borderRadius: '8px',
                        borderWidth: '0px',
                        borderColor: '#dee2e6',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                // Overall Score
                {
                    id: 111,
                    type: 'box',
                    x: 15,
                    y: 520,
                    width: 345,
                    height: 100,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: '#eef2ff',
                        padding: '20px',
                        borderRadius: '12px',
                        borderWidth: '0px',
                        borderColor: '#e2e8f0',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 112,
                    type: 'text',
                    x: 35,
                    y: 535,
                    width: 305,
                    height: 25,
                    content: '전체 평균',
                    styles: {
                        fontSize: '16px',
                        color: '#4f46e5',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: '600'
                    }
                },
                {
                    id: 113,
                    type: 'data',
                    x: 35,
                    y: 565,
                    width: 305,
                    height: 40,
                    dataField: '평균점수',
                    styles: {
                        fontSize: '36px',
                        color: '#4f46e5',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold'
                    }
                },
                // Comments
                {
                    id: 114,
                    type: 'box',
                    x: 15,
                    y: 640,
                    width: 345,
                    height: 140,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: '#ffffff',
                        padding: '20px',
                        borderRadius: '12px',
                        borderWidth: '1px',
                        borderColor: '#e2e8f0',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 115,
                    type: 'text',
                    x: 35,
                    y: 655,
                    width: 200,
                    height: 30,
                    content: '💭 종합 평가',
                    styles: {
                        fontSize: '18px',
                        color: '#2d3748',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'bold'
                    }
                },
                {
                    id: 116,
                    type: 'data',
                    x: 35,
                    y: 690,
                    width: 305,
                    height: 75,
                    dataField: '종합평가',
                    styles: {
                        fontSize: '14px',
                        color: '#4a5568',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                }
            ]
        }
    },
    {
        name: '🎨 그라데이션',
        icon: '🎨',
        template: {
            canvas: { width: 375, height: 800 },
            blocks: [
                // Gradient Background
                {
                    id: 201,
                    type: 'box',
                    x: 0,
                    y: 0,
                    width: 375,
                    height: 800,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: '#764ba2',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                // Content Card
                {
                    id: 202,
                    type: 'box',
                    x: 20,
                    y: 120,
                    width: 335,
                    height: 600,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: 'rgba(255, 255, 255, 0.95)',
                        padding: '30px',
                        borderRadius: '24px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                // Title
                {
                    id: 203,
                    type: 'text',
                    x: 50,
                    y: 40,
                    width: 275,
                    height: 60,
                    content: '✨\n학습 리포트',
                    styles: {
                        fontSize: '32px',
                        color: '#ffffff',
                        backgroundColor: 'transparent',
                        padding: '10px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold'
                    }
                },
                // Student Info
                {
                    id: 204,
                    type: 'text',
                    x: 50,
                    y: 150,
                    width: 100,
                    height: 30,
                    content: '학생',
                    styles: {
                        fontSize: '15px',
                        color: '#9ca3af',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: '600'
                    }
                },
                {
                    id: 205,
                    type: 'data',
                    x: 50,
                    y: 180,
                    width: 275,
                    height: 40,
                    dataField: '학생이름',
                    styles: {
                        fontSize: '24px',
                        color: '#764ba2',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'bold'
                    }
                },
                // Divider
                {
                    id: 206,
                    type: 'box',
                    x: 50,
                    y: 235,
                    width: 275,
                    height: 2,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: '#e5e7eb',
                        padding: '0px',
                        borderRadius: '1px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                // Score
                {
                    id: 207,
                    type: 'text',
                    x: 50,
                    y: 260,
                    width: 275,
                    height: 30,
                    content: '총점',
                    styles: {
                        fontSize: '16px',
                        color: '#9ca3af',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: '600'
                    }
                },
                {
                    id: 208,
                    type: 'data',
                    x: 50,
                    y: 295,
                    width: 275,
                    height: 70,
                    dataField: '총점',
                    styles: {
                        fontSize: '56px',
                        color: '#764ba2',
                        backgroundColor: 'transparent',
                        padding: '10px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold'
                    }
                },
                // Progress
                {
                    id: 209,
                    type: 'text',
                    x: 50,
                    y: 400,
                    width: 275,
                    height: 30,
                    content: '학습 진도',
                    styles: {
                        fontSize: '16px',
                        color: '#6b7280',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: '600'
                    }
                },
                {
                    id: 210,
                    type: 'progress',
                    x: 50,
                    y: 435,
                    width: 275,
                    height: 30,
                    value: 75,
                    max: 100,
                    label: '',
                    barColor: '#667eea',
                    backgroundColor: '#e5e7eb',
                    showPercentage: true,
                    styles: {
                        fontSize: '13px',
                        color: '#ffffff',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '15px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: '600'
                    }
                },
                // Comment
                {
                    id: 211,
                    type: 'text',
                    x: 50,
                    y: 490,
                    width: 275,
                    height: 30,
                    content: '선생님 한마디',
                    styles: {
                        fontSize: '16px',
                        color: '#6b7280',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: '600'
                    }
                },
                {
                    id: 212,
                    type: 'data',
                    x: 50,
                    y: 525,
                    width: 275,
                    height: 100,
                    dataField: '코멘트',
                    styles: {
                        fontSize: '14px',
                        color: '#4b5563',
                        backgroundColor: '#f9fafb',
                        padding: '15px',
                        borderRadius: '12px',
                        borderWidth: '1px',
                        borderColor: '#e5e7eb',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                }
            ]
        }
    },
    {
        name: '🌙 다크 모드',
        icon: '🌙',
        template: {
            canvas: { width: 375, height: 850 },
            blocks: [
                // Dark Background
                {
                    id: 301,
                    type: 'box',
                    x: 0,
                    y: 0,
                    width: 375,
                    height: 850,
                    styles: {
                        fontSize: '16px',
                        color: '#ffffff',
                        backgroundColor: '#1a202c',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                // Header
                {
                    id: 302,
                    type: 'text',
                    x: 20,
                    y: 40,
                    width: 335,
                    height: 50,
                    content: '🌙 학습 리포트',
                    styles: {
                        fontSize: '28px',
                        color: '#ffffff',
                        backgroundColor: 'transparent',
                        padding: '10px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold'
                    }
                },
                // Student Card
                {
                    id: 303,
                    type: 'box',
                    x: 15,
                    y: 110,
                    width: 345,
                    height: 90,
                    styles: {
                        fontSize: '16px',
                        color: '#ffffff',
                        backgroundColor: '#2d3748',
                        padding: '20px',
                        borderRadius: '16px',
                        borderWidth: '1px',
                        borderColor: '#4a5568',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 304,
                    type: 'text',
                    x: 35,
                    y: 125,
                    width: 100,
                    height: 25,
                    content: '👤 학생',
                    styles: {
                        fontSize: '14px',
                        color: '#a0aec0',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: '600'
                    }
                },
                {
                    id: 305,
                    type: 'data',
                    x: 35,
                    y: 150,
                    width: 200,
                    height: 35,
                    dataField: '학생이름',
                    styles: {
                        fontSize: '22px',
                        color: '#ffffff',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'bold'
                    }
                },
                // Stats Grid
                {
                    id: 306,
                    type: 'box',
                    x: 15,
                    y: 220,
                    width: 165,
                    height: 120,
                    styles: {
                        fontSize: '16px',
                        color: '#ffffff',
                        backgroundColor: '#2d3748',
                        padding: '20px',
                        borderRadius: '16px',
                        borderWidth: '1px',
                        borderColor: '#4a5568',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 307,
                    type: 'text',
                    x: 35,
                    y: 235,
                    width: 125,
                    height: 25,
                    content: '📝 출석률',
                    styles: {
                        fontSize: '14px',
                        color: '#a0aec0',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: '600'
                    }
                },
                {
                    id: 308,
                    type: 'data',
                    x: 35,
                    y: 265,
                    width: 125,
                    height: 55,
                    dataField: '출석률',
                    styles: {
                        fontSize: '36px',
                        color: '#48bb78',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold'
                    }
                },
                {
                    id: 309,
                    type: 'box',
                    x: 195,
                    y: 220,
                    width: 165,
                    height: 120,
                    styles: {
                        fontSize: '16px',
                        color: '#ffffff',
                        backgroundColor: '#2d3748',
                        padding: '20px',
                        borderRadius: '16px',
                        borderWidth: '1px',
                        borderColor: '#4a5568',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 310,
                    type: 'text',
                    x: 215,
                    y: 235,
                    width: 125,
                    height: 25,
                    content: '📊 평균',
                    styles: {
                        fontSize: '14px',
                        color: '#a0aec0',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: '600'
                    }
                },
                {
                    id: 311,
                    type: 'data',
                    x: 215,
                    y: 265,
                    width: 125,
                    height: 55,
                    dataField: '평균점수',
                    styles: {
                        fontSize: '36px',
                        color: '#667eea',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold'
                    }
                },
                // Progress Section
                {
                    id: 312,
                    type: 'box',
                    x: 15,
                    y: 360,
                    width: 345,
                    height: 110,
                    styles: {
                        fontSize: '16px',
                        color: '#ffffff',
                        backgroundColor: '#2d3748',
                        padding: '20px',
                        borderRadius: '16px',
                        borderWidth: '1px',
                        borderColor: '#4a5568',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 313,
                    type: 'text',
                    x: 35,
                    y: 375,
                    width: 200,
                    height: 30,
                    content: '📚 학습 진행도',
                    styles: {
                        fontSize: '17px',
                        color: '#e2e8f0',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'bold'
                    }
                },
                {
                    id: 314,
                    type: 'progress',
                    x: 35,
                    y: 415,
                    width: 305,
                    height: 35,
                    value: 68,
                    max: 100,
                    label: '',
                    barColor: '#667eea',
                    backgroundColor: '#1a202c',
                    showPercentage: true,
                    styles: {
                        fontSize: '14px',
                        color: '#ffffff',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '8px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: '600'
                    }
                },
                // Comment Section
                {
                    id: 315,
                    type: 'box',
                    x: 15,
                    y: 490,
                    width: 345,
                    height: 150,
                    styles: {
                        fontSize: '16px',
                        color: '#ffffff',
                        backgroundColor: '#2d3748',
                        padding: '20px',
                        borderRadius: '16px',
                        borderWidth: '1px',
                        borderColor: '#4a5568',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 316,
                    type: 'text',
                    x: 35,
                    y: 505,
                    width: 200,
                    height: 30,
                    content: '💬 선생님 메시지',
                    styles: {
                        fontSize: '17px',
                        color: '#e2e8f0',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'bold'
                    }
                },
                {
                    id: 317,
                    type: 'data',
                    x: 35,
                    y: 545,
                    width: 305,
                    height: 80,
                    dataField: '선생님메시지',
                    styles: {
                        fontSize: '14px',
                        color: '#cbd5e0',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                // Footer
                {
                    id: 318,
                    type: 'text',
                    x: 20,
                    y: 660,
                    width: 335,
                    height: 30,
                    content: '항상 응원합니다! 💪',
                    styles: {
                        fontSize: '15px',
                        color: '#718096',
                        backgroundColor: 'transparent',
                        padding: '10px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'normal'
                    }
                }
            ]
        }
    },
    {
        name: '🍑 파스텔',
        icon: '🍑',
        template: {
            canvas: { width: 375, height: 750 },
            blocks: [
                // Pastel Background
                {
                    id: 401,
                    type: 'box',
                    x: 0,
                    y: 0,
                    width: 375,
                    height: 750,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: '#fff5f7',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                // Cute Header
                {
                    id: 402,
                    type: 'box',
                    x: 15,
                    y: 30,
                    width: 345,
                    height: 80,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: '#ffd1dc',
                        padding: '20px',
                        borderRadius: '20px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 403,
                    type: 'text',
                    x: 35,
                    y: 55,
                    width: 305,
                    height: 30,
                    content: '🍑 오늘의 학습',
                    styles: {
                        fontSize: '26px',
                        color: '#ff6b9d',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold'
                    }
                },
                // Student Info
                {
                    id: 404,
                    type: 'box',
                    x: 15,
                    y: 130,
                    width: 345,
                    height: 80,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: '#ffffff',
                        padding: '20px',
                        borderRadius: '20px',
                        borderWidth: '2px',
                        borderColor: '#ffe4e9',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 405,
                    type: 'text',
                    x: 35,
                    y: 145,
                    width: 100,
                    height: 25,
                    content: '💕 이름',
                    styles: {
                        fontSize: '14px',
                        color: '#ff8fab',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: '600'
                    }
                },
                {
                    id: 406,
                    type: 'data',
                    x: 35,
                    y: 170,
                    width: 150,
                    height: 30,
                    dataField: '학생이름',
                    styles: {
                        fontSize: '20px',
                        color: '#e94e87',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'bold'
                    }
                },
                // Score Card
                {
                    id: 407,
                    type: 'box',
                    x: 15,
                    y: 230,
                    width: 345,
                    height: 130,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: '#fffbf0',
                        padding: '25px',
                        borderRadius: '20px',
                        borderWidth: '2px',
                        borderColor: '#fff0d4',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 408,
                    type: 'text',
                    x: 40,
                    y: 250,
                    width: 295,
                    height: 30,
                    content: '⭐ 오늘의 점수',
                    styles: {
                        fontSize: '18px',
                        color: '#ffaa00',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold'
                    }
                },
                {
                    id: 409,
                    type: 'data',
                    x: 40,
                    y: 290,
                    width: 295,
                    height: 50,
                    dataField: '점수',
                    styles: {
                        fontSize: '44px',
                        color: '#ff8c00',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold'
                    }
                },
                // Homework
                {
                    id: 410,
                    type: 'box',
                    x: 15,
                    y: 380,
                    width: 345,
                    height: 100,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: '#e6f7ff',
                        padding: '20px',
                        borderRadius: '20px',
                        borderWidth: '2px',
                        borderColor: '#bae7ff',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 411,
                    type: 'text',
                    x: 35,
                    y: 395,
                    width: 200,
                    height: 30,
                    content: '📚 숙제 완료',
                    styles: {
                        fontSize: '17px',
                        color: '#1890ff',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'bold'
                    }
                },
                {
                    id: 412,
                    type: 'progress',
                    x: 35,
                    y: 435,
                    width: 305,
                    height: 30,
                    value: 90,
                    max: 100,
                    label: '',
                    barColor: '#52c41a',
                    backgroundColor: '#ffffff',
                    showPercentage: true,
                    styles: {
                        fontSize: '13px',
                        color: '#ffffff',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '15px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: '600'
                    }
                },
                // Message
                {
                    id: 413,
                    type: 'box',
                    x: 15,
                    y: 500,
                    width: 345,
                    height: 130,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: '#f0f5ff',
                        padding: '20px',
                        borderRadius: '20px',
                        borderWidth: '2px',
                        borderColor: '#d6e4ff',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 414,
                    type: 'text',
                    x: 35,
                    y: 515,
                    width: 200,
                    height: 30,
                    content: '💌 응원 메시지',
                    styles: {
                        fontSize: '17px',
                        color: '#597ef7',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'bold'
                    }
                },
                {
                    id: 415,
                    type: 'data',
                    x: 35,
                    y: 550,
                    width: 305,
                    height: 65,
                    dataField: '응원메시지',
                    styles: {
                        fontSize: '14px',
                        color: '#1d39c4',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                // Footer
                {
                    id: 416,
                    type: 'text',
                    x: 20,
                    y: 650,
                    width: 335,
                    height: 30,
                    content: '오늘도 화이팅! 🌸✨',
                    styles: {
                        fontSize: '16px',
                        color: '#ff85c0',
                        backgroundColor: 'transparent',
                        padding: '10px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: '600'
                    }
                }
            ]
        }
    },
    {
        name: '⚪ 미니멀',
        icon: '⚪',
        template: {
            canvas: { width: 375, height: 700 },
            blocks: [
                // Clean White Background
                {
                    id: 501,
                    type: 'box',
                    x: 0,
                    y: 0,
                    width: 375,
                    height: 700,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: '#ffffff',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                // Minimal Header
                {
                    id: 502,
                    type: 'text',
                    x: 30,
                    y: 50,
                    width: 315,
                    height: 50,
                    content: 'Daily Report',
                    styles: {
                        fontSize: '36px',
                        color: '#000000',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: '300',
                        fontFamily: '-apple-system, BlinkMacSystemFont, "Helvetica Neue", sans-serif'
                    }
                },
                // Thin Line
                {
                    id: 503,
                    type: 'box',
                    x: 30,
                    y: 110,
                    width: 315,
                    height: 1,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: '#000000',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                // Student Name
                {
                    id: 504,
                    type: 'text',
                    x: 30,
                    y: 140,
                    width: 100,
                    height: 25,
                    content: 'Student',
                    styles: {
                        fontSize: '13px',
                        color: '#999999',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: '400',
                        fontFamily: '-apple-system, BlinkMacSystemFont, "Helvetica Neue", sans-serif'
                    }
                },
                {
                    id: 505,
                    type: 'data',
                    x: 30,
                    y: 165,
                    width: 200,
                    height: 35,
                    dataField: '학생이름',
                    styles: {
                        fontSize: '24px',
                        color: '#000000',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: '500',
                        fontFamily: '-apple-system, BlinkMacSystemFont, "Helvetica Neue", sans-serif'
                    }
                },
                // Date
                {
                    id: 506,
                    type: 'text',
                    x: 30,
                    y: 220,
                    width: 80,
                    height: 25,
                    content: 'Date',
                    styles: {
                        fontSize: '13px',
                        color: '#999999',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: '400',
                        fontFamily: '-apple-system, BlinkMacSystemFont, "Helvetica Neue", sans-serif'
                    }
                },
                {
                    id: 507,
                    type: 'data',
                    x: 30,
                    y: 245,
                    width: 200,
                    height: 30,
                    dataField: '날짜',
                    styles: {
                        fontSize: '18px',
                        color: '#000000',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: '400',
                        fontFamily: '-apple-system, BlinkMacSystemFont, "Helvetica Neue", sans-serif'
                    }
                },
                // Score Section
                {
                    id: 508,
                    type: 'box',
                    x: 30,
                    y: 310,
                    width: 315,
                    height: 120,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: '#f5f5f5',
                        padding: '30px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 509,
                    type: 'text',
                    x: 60,
                    y: 330,
                    width: 255,
                    height: 25,
                    content: 'Score',
                    styles: {
                        fontSize: '14px',
                        color: '#666666',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: '400',
                        fontFamily: '-apple-system, BlinkMacSystemFont, "Helvetica Neue", sans-serif'
                    }
                },
                {
                    id: 510,
                    type: 'data',
                    x: 60,
                    y: 360,
                    width: 255,
                    height: 50,
                    dataField: '점수',
                    styles: {
                        fontSize: '48px',
                        color: '#000000',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: '300',
                        fontFamily: '-apple-system, BlinkMacSystemFont, "Helvetica Neue", sans-serif'
                    }
                },
                // Notes
                {
                    id: 511,
                    type: 'text',
                    x: 30,
                    y: 460,
                    width: 100,
                    height: 25,
                    content: 'Notes',
                    styles: {
                        fontSize: '13px',
                        color: '#999999',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: '400',
                        fontFamily: '-apple-system, BlinkMacSystemFont, "Helvetica Neue", sans-serif'
                    }
                },
                {
                    id: 512,
                    type: 'data',
                    x: 30,
                    y: 490,
                    width: 315,
                    height: 100,
                    dataField: '노트',
                    styles: {
                        fontSize: '15px',
                        color: '#333333',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: '400',
                        fontFamily: '-apple-system, BlinkMacSystemFont, "Helvetica Neue", sans-serif'
                    }
                }
            ]
        }
    },
    {
        name: '🌊 네온 사이버',
        icon: '⚡',
        template: {
            canvas: { width: 375, height: 820 },
            blocks: [
                // Cyber Background
                {
                    id: 601,
                    type: 'box',
                    x: 0,
                    y: 0,
                    width: 375,
                    height: 820,
                    styles: {
                        fontSize: '16px',
                        color: '#ffffff',
                        backgroundColor: '#0a0e27',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                // Neon Header
                {
                    id: 602,
                    type: 'box',
                    x: 15,
                    y: 30,
                    width: 345,
                    height: 100,
                    styles: {
                        fontSize: '16px',
                        color: '#00ffff',
                        backgroundColor: 'rgba(0, 255, 255, 0.05)',
                        padding: '20px',
                        borderRadius: '12px',
                        borderWidth: '2px',
                        borderColor: '#00ffff',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 603,
                    type: 'text',
                    x: 35,
                    y: 55,
                    width: 305,
                    height: 50,
                    content: '⚡ CYBER REPORT',
                    styles: {
                        fontSize: '28px',
                        color: '#00ffff',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold',
                        fontFamily: 'monospace'
                    }
                },
                // Student Info
                {
                    id: 604,
                    type: 'box',
                    x: 15,
                    y: 150,
                    width: 345,
                    height: 90,
                    styles: {
                        fontSize: '16px',
                        color: '#ffffff',
                        backgroundColor: 'rgba(255, 0, 255, 0.1)',
                        padding: '20px',
                        borderRadius: '8px',
                        borderWidth: '1px',
                        borderColor: '#ff00ff',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 605,
                    type: 'text',
                    x: 35,
                    y: 165,
                    width: 100,
                    height: 25,
                    content: '> USER_ID',
                    styles: {
                        fontSize: '12px',
                        color: '#ff00ff',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal',
                        fontFamily: 'monospace'
                    }
                },
                {
                    id: 606,
                    type: 'data',
                    x: 35,
                    y: 190,
                    width: 200,
                    height: 35,
                    dataField: '학생이름',
                    styles: {
                        fontSize: '22px',
                        color: '#00ffff',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'bold',
                        fontFamily: 'monospace'
                    }
                },
                // Score Display
                {
                    id: 607,
                    type: 'box',
                    x: 15,
                    y: 260,
                    width: 345,
                    height: 130,
                    styles: {
                        fontSize: '16px',
                        color: '#ffffff',
                        backgroundColor: 'rgba(0, 255, 255, 0.1)',
                        padding: '25px',
                        borderRadius: '8px',
                        borderWidth: '1px',
                        borderColor: '#00ffff',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 608,
                    type: 'text',
                    x: 40,
                    y: 275,
                    width: 295,
                    height: 30,
                    content: '[ SYSTEM_SCORE ]',
                    styles: {
                        fontSize: '14px',
                        color: '#ff00ff',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'normal',
                        fontFamily: 'monospace'
                    }
                },
                {
                    id: 609,
                    type: 'data',
                    x: 40,
                    y: 310,
                    width: 295,
                    height: 60,
                    dataField: '점수',
                    styles: {
                        fontSize: '52px',
                        color: '#00ff00',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold',
                        fontFamily: 'monospace'
                    }
                },
                // Stats
                {
                    id: 610,
                    type: 'box',
                    x: 15,
                    y: 410,
                    width: 165,
                    height: 100,
                    styles: {
                        fontSize: '16px',
                        color: '#ffffff',
                        backgroundColor: 'rgba(255, 0, 255, 0.1)',
                        padding: '15px',
                        borderRadius: '8px',
                        borderWidth: '1px',
                        borderColor: '#ff00ff',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 611,
                    type: 'text',
                    x: 30,
                    y: 420,
                    width: 135,
                    height: 25,
                    content: 'RANK',
                    styles: {
                        fontSize: '12px',
                        color: '#ff00ff',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'normal',
                        fontFamily: 'monospace'
                    }
                },
                {
                    id: 612,
                    type: 'data',
                    x: 30,
                    y: 450,
                    width: 135,
                    height: 45,
                    dataField: '등수',
                    styles: {
                        fontSize: '36px',
                        color: '#00ffff',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold',
                        fontFamily: 'monospace'
                    }
                },
                {
                    id: 613,
                    type: 'box',
                    x: 195,
                    y: 410,
                    width: 165,
                    height: 100,
                    styles: {
                        fontSize: '16px',
                        color: '#ffffff',
                        backgroundColor: 'rgba(0, 255, 255, 0.1)',
                        padding: '15px',
                        borderRadius: '8px',
                        borderWidth: '1px',
                        borderColor: '#00ffff',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 614,
                    type: 'text',
                    x: 210,
                    y: 420,
                    width: 135,
                    height: 25,
                    content: 'LEVEL',
                    styles: {
                        fontSize: '12px',
                        color: '#00ffff',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'normal',
                        fontFamily: 'monospace'
                    }
                },
                {
                    id: 615,
                    type: 'data',
                    x: 210,
                    y: 450,
                    width: 135,
                    height: 45,
                    dataField: '레벨',
                    styles: {
                        fontSize: '36px',
                        color: '#ff00ff',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold',
                        fontFamily: 'monospace'
                    }
                },
                // Progress
                {
                    id: 616,
                    type: 'box',
                    x: 15,
                    y: 530,
                    width: 345,
                    height: 100,
                    styles: {
                        fontSize: '16px',
                        color: '#ffffff',
                        backgroundColor: 'rgba(0, 255, 0, 0.05)',
                        padding: '20px',
                        borderRadius: '8px',
                        borderWidth: '1px',
                        borderColor: '#00ff00',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 617,
                    type: 'text',
                    x: 35,
                    y: 545,
                    width: 200,
                    height: 25,
                    content: '>> PROGRESS',
                    styles: {
                        fontSize: '14px',
                        color: '#00ff00',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal',
                        fontFamily: 'monospace'
                    }
                },
                {
                    id: 618,
                    type: 'progress',
                    x: 35,
                    y: 580,
                    width: 305,
                    height: 30,
                    value: 72,
                    max: 100,
                    label: '',
                    barColor: '#00ff00',
                    backgroundColor: 'rgba(0, 0, 0, 0.5)',
                    showPercentage: true,
                    styles: {
                        fontSize: '13px',
                        color: '#000000',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '2px',
                        borderWidth: '1px',
                        borderColor: '#00ff00',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold',
                        fontFamily: 'monospace'
                    }
                },
                // Message
                {
                    id: 619,
                    type: 'box',
                    x: 15,
                    y: 650,
                    width: 345,
                    height: 130,
                    styles: {
                        fontSize: '16px',
                        color: '#ffffff',
                        backgroundColor: 'rgba(0, 0, 0, 0.5)',
                        padding: '15px',
                        borderRadius: '8px',
                        borderWidth: '1px',
                        borderColor: '#555',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 620,
                    type: 'text',
                    x: 30,
                    y: 660,
                    width: 200,
                    height: 25,
                    content: '> SYSTEM_MESSAGE:',
                    styles: {
                        fontSize: '12px',
                        color: '#888',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal',
                        fontFamily: 'monospace'
                    }
                },
                {
                    id: 621,
                    type: 'data',
                    x: 30,
                    y: 690,
                    width: 315,
                    height: 75,
                    dataField: '메시지',
                    styles: {
                        fontSize: '13px',
                        color: '#aaa',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal',
                        fontFamily: 'monospace'
                    }
                }
            ]
        }
    },
    {
        name: '🌸 봄날',
        icon: '🌸',
        template: {
            canvas: { width: 375, height: 780 },
            blocks: [
                // Spring Background
                {
                    id: 701,
                    type: 'box',
                    x: 0,
                    y: 0,
                    width: 375,
                    height: 780,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: '#fef5e7',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                // Decorative Top
                {
                    id: 702,
                    type: 'text',
                    x: 20,
                    y: 30,
                    width: 335,
                    height: 70,
                    content: '🌸 ✿ 🌸\n학습 리포트\n🌸 ✿ 🌸',
                    styles: {
                        fontSize: '22px',
                        color: '#d4a574',
                        backgroundColor: 'transparent',
                        padding: '10px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold',
                        fontFamily: 'serif'
                    }
                },
                // Student Card
                {
                    id: 703,
                    type: 'box',
                    x: 20,
                    y: 120,
                    width: 335,
                    height: 90,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: '#fff9f0',
                        padding: '20px',
                        borderRadius: '16px',
                        borderWidth: '2px',
                        borderColor: '#e8d5b7',
                        borderStyle: 'dashed',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 704,
                    type: 'text',
                    x: 40,
                    y: 135,
                    width: 100,
                    height: 25,
                    content: '🍃 이름',
                    styles: {
                        fontSize: '14px',
                        color: '#b8956a',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: '600'
                    }
                },
                {
                    id: 705,
                    type: 'data',
                    x: 40,
                    y: 160,
                    width: 200,
                    height: 35,
                    dataField: '학생이름',
                    styles: {
                        fontSize: '22px',
                        color: '#8b6f47',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'bold'
                    }
                },
                // Score with decorative border
                {
                    id: 706,
                    type: 'box',
                    x: 20,
                    y: 230,
                    width: 335,
                    height: 140,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: '#fef9f3',
                        padding: '25px',
                        borderRadius: '16px',
                        borderWidth: '3px',
                        borderColor: '#e8d5b7',
                        borderStyle: 'double',
                        textAlign: 'center',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 707,
                    type: 'text',
                    x: 45,
                    y: 250,
                    width: 285,
                    height: 30,
                    content: '✿ 성적 ✿',
                    styles: {
                        fontSize: '18px',
                        color: '#c9a66b',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold'
                    }
                },
                {
                    id: 708,
                    type: 'data',
                    x: 45,
                    y: 290,
                    width: 285,
                    height: 60,
                    dataField: '점수',
                    styles: {
                        fontSize: '46px',
                        color: '#d4a574',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold'
                    }
                },
                // Progress
                {
                    id: 709,
                    type: 'box',
                    x: 20,
                    y: 390,
                    width: 335,
                    height: 100,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: '#fff9f0',
                        padding: '20px',
                        borderRadius: '16px',
                        borderWidth: '2px',
                        borderColor: '#e8d5b7',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 710,
                    type: 'text',
                    x: 40,
                    y: 405,
                    width: 200,
                    height: 30,
                    content: '🌱 학습 진행',
                    styles: {
                        fontSize: '17px',
                        color: '#8b6f47',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'bold'
                    }
                },
                {
                    id: 711,
                    type: 'progress',
                    x: 40,
                    y: 445,
                    width: 295,
                    height: 30,
                    value: 82,
                    max: 100,
                    label: '',
                    barColor: '#d4a574',
                    backgroundColor: '#f5e6d3',
                    showPercentage: true,
                    styles: {
                        fontSize: '13px',
                        color: '#ffffff',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '15px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: '600'
                    }
                },
                // Message
                {
                    id: 712,
                    type: 'box',
                    x: 20,
                    y: 510,
                    width: 335,
                    height: 140,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: '#fef9f3',
                        padding: '20px',
                        borderRadius: '16px',
                        borderWidth: '2px',
                        borderColor: '#e8d5b7',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 713,
                    type: 'text',
                    x: 40,
                    y: 525,
                    width: 200,
                    height: 30,
                    content: '🌼 한 줄 평가',
                    styles: {
                        fontSize: '17px',
                        color: '#8b6f47',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'bold'
                    }
                },
                {
                    id: 714,
                    type: 'data',
                    x: 40,
                    y: 560,
                    width: 295,
                    height: 75,
                    dataField: '평가',
                    styles: {
                        fontSize: '14px',
                        color: '#6b5d4f',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                // Footer decoration
                {
                    id: 715,
                    type: 'text',
                    x: 20,
                    y: 670,
                    width: 335,
                    height: 30,
                    content: '～ 오늘도 좋은 하루 보내세요 ～',
                    styles: {
                        fontSize: '14px',
                        color: '#c9a66b',
                        backgroundColor: 'transparent',
                        padding: '10px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'normal'
                    }
                }
            ]
        }
    },
    {
        name: '📰 신문',
        icon: '📰',
        template: {
            canvas: { width: 375, height: 850 },
            blocks: [
                // Newspaper background
                {
                    id: 801,
                    type: 'box',
                    x: 0,
                    y: 0,
                    width: 375,
                    height: 850,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: '#f9f7f1',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                // Masthead
                {
                    id: 802,
                    type: 'box',
                    x: 20,
                    y: 20,
                    width: 335,
                    height: 80,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: 'transparent',
                        padding: '10px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 803,
                    type: 'text',
                    x: 40,
                    y: 25,
                    width: 295,
                    height: 35,
                    content: 'THE DAILY REPORT',
                    styles: {
                        fontSize: '28px',
                        color: '#000000',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold',
                        fontFamily: 'Georgia, serif'
                    }
                },
                {
                    id: 804,
                    type: 'text',
                    x: 40,
                    y: 65,
                    width: 295,
                    height: 25,
                    content: '━━━━━━━━━━━━━━━━━━',
                    styles: {
                        fontSize: '14px',
                        color: '#000000',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'normal'
                    }
                },
                // Headline
                {
                    id: 805,
                    type: 'box',
                    x: 20,
                    y: 110,
                    width: 335,
                    height: 100,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: '#ffffff',
                        padding: '20px',
                        borderRadius: '0px',
                        borderWidth: '3px',
                        borderColor: '#000000',
                        borderStyle: 'double',
                        textAlign: 'center',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 806,
                    type: 'text',
                    x: 40,
                    y: 125,
                    width: 295,
                    height: 30,
                    content: 'BREAKING NEWS',
                    styles: {
                        fontSize: '14px',
                        color: '#8b0000',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold',
                        fontFamily: 'Georgia, serif'
                    }
                },
                {
                    id: 807,
                    type: 'data',
                    x: 40,
                    y: 160,
                    width: 295,
                    height: 40,
                    dataField: '학생이름',
                    styles: {
                        fontSize: '24px',
                        color: '#000000',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold',
                        fontFamily: 'Georgia, serif'
                    }
                },
                // Article columns
                {
                    id: 808,
                    type: 'box',
                    x: 20,
                    y: 230,
                    width: 160,
                    height: 140,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: '#ffffff',
                        padding: '15px',
                        borderRadius: '0px',
                        borderWidth: '1px',
                        borderColor: '#ccc',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 809,
                    type: 'text',
                    x: 35,
                    y: 245,
                    width: 130,
                    height: 25,
                    content: '📊 성적',
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold',
                        fontFamily: 'Georgia, serif'
                    }
                },
                {
                    id: 810,
                    type: 'data',
                    x: 35,
                    y: 280,
                    width: 130,
                    height: 70,
                    dataField: '점수',
                    styles: {
                        fontSize: '48px',
                        color: '#8b0000',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold',
                        fontFamily: 'Georgia, serif'
                    }
                },
                {
                    id: 811,
                    type: 'box',
                    x: 195,
                    y: 230,
                    width: 160,
                    height: 140,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: '#ffffff',
                        padding: '15px',
                        borderRadius: '0px',
                        borderWidth: '1px',
                        borderColor: '#ccc',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 812,
                    type: 'text',
                    x: 210,
                    y: 245,
                    width: 130,
                    height: 25,
                    content: '📅 날짜',
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold',
                        fontFamily: 'Georgia, serif'
                    }
                },
                {
                    id: 813,
                    type: 'data',
                    x: 210,
                    y: 280,
                    width: 130,
                    height: 70,
                    dataField: '날짜',
                    styles: {
                        fontSize: '18px',
                        color: '#000000',
                        backgroundColor: 'transparent',
                        padding: '10px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'normal',
                        fontFamily: 'Georgia, serif'
                    }
                },
                // Progress section
                {
                    id: 814,
                    type: 'box',
                    x: 20,
                    y: 390,
                    width: 335,
                    height: 110,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: '#ffffff',
                        padding: '20px',
                        borderRadius: '0px',
                        borderWidth: '1px',
                        borderColor: '#ccc',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 815,
                    type: 'text',
                    x: 40,
                    y: 405,
                    width: 200,
                    height: 30,
                    content: '학습 진행도',
                    styles: {
                        fontSize: '17px',
                        color: '#000000',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'bold',
                        fontFamily: 'Georgia, serif'
                    }
                },
                {
                    id: 816,
                    type: 'progress',
                    x: 40,
                    y: 445,
                    width: 295,
                    height: 35,
                    value: 75,
                    max: 100,
                    label: '',
                    barColor: '#000000',
                    backgroundColor: '#e5e5e5',
                    showPercentage: true,
                    styles: {
                        fontSize: '13px',
                        color: '#ffffff',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '1px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold',
                        fontFamily: 'Georgia, serif'
                    }
                },
                // Main article
                {
                    id: 817,
                    type: 'box',
                    x: 20,
                    y: 520,
                    width: 335,
                    height: 180,
                    styles: {
                        fontSize: '16px',
                        color: '#000000',
                        backgroundColor: '#ffffff',
                        padding: '20px',
                        borderRadius: '0px',
                        borderWidth: '1px',
                        borderColor: '#ccc',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 818,
                    type: 'text',
                    x: 40,
                    y: 535,
                    width: 200,
                    height: 30,
                    content: '특별 기사',
                    styles: {
                        fontSize: '18px',
                        color: '#000000',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'bold',
                        fontFamily: 'Georgia, serif'
                    }
                },
                {
                    id: 819,
                    type: 'data',
                    x: 40,
                    y: 570,
                    width: 295,
                    height: 115,
                    dataField: '기사내용',
                    styles: {
                        fontSize: '14px',
                        color: '#333',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'justify',
                        fontWeight: 'normal',
                        fontFamily: 'Georgia, serif'
                    }
                },
                // Footer
                {
                    id: 820,
                    type: 'text',
                    x: 20,
                    y: 720,
                    width: 335,
                    height: 30,
                    content: '─────────────────────',
                    styles: {
                        fontSize: '14px',
                        color: '#999',
                        backgroundColor: 'transparent',
                        padding: '10px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'normal'
                    }
                }
            ]
        }
    },
    {
        name: '🎮 게임',
        icon: '🎮',
        template: {
            canvas: { width: 375, height: 800 },
            blocks: [
                // Game console background
                {
                    id: 901,
                    type: 'box',
                    x: 0,
                    y: 0,
                    width: 375,
                    height: 800,
                    styles: {
                        fontSize: '16px',
                        color: '#ffffff',
                        backgroundColor: '#1e1e2e',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                // Game window
                {
                    id: 902,
                    type: 'box',
                    x: 15,
                    y: 30,
                    width: 345,
                    height: 740,
                    styles: {
                        fontSize: '16px',
                        color: '#ffffff',
                        backgroundColor: '#2a2a3e',
                        padding: '0px',
                        borderRadius: '12px',
                        borderWidth: '4px',
                        borderColor: '#3d3d5c',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                // Title bar
                {
                    id: 903,
                    type: 'box',
                    x: 15,
                    y: 30,
                    width: 345,
                    height: 50,
                    styles: {
                        fontSize: '16px',
                        color: '#ffffff',
                        backgroundColor: '#6c5ce7',
                        padding: '15px',
                        borderRadius: '12px 12px 0 0',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 904,
                    type: 'text',
                    x: 35,
                    y: 45,
                    width: 305,
                    height: 20,
                    content: '🎮 PLAYER STATS',
                    styles: {
                        fontSize: '18px',
                        color: '#ffffff',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold',
                        fontFamily: '"Press Start 2P", monospace'
                    }
                },
                // Player info
                {
                    id: 905,
                    type: 'box',
                    x: 35,
                    y: 100,
                    width: 305,
                    height: 80,
                    styles: {
                        fontSize: '16px',
                        color: '#ffffff',
                        backgroundColor: '#3d3d5c',
                        padding: '15px',
                        borderRadius: '8px',
                        borderWidth: '2px',
                        borderColor: '#6c5ce7',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 906,
                    type: 'text',
                    x: 50,
                    y: 110,
                    width: 100,
                    height: 25,
                    content: 'PLAYER:',
                    styles: {
                        fontSize: '12px',
                        color: '#a29bfe',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'bold',
                        fontFamily: 'monospace'
                    }
                },
                {
                    id: 907,
                    type: 'data',
                    x: 50,
                    y: 135,
                    width: 275,
                    height: 35,
                    dataField: '학생이름',
                    styles: {
                        fontSize: '20px',
                        color: '#74b9ff',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'bold'
                    }
                },
                // Score display
                {
                    id: 908,
                    type: 'box',
                    x: 35,
                    y: 200,
                    width: 305,
                    height: 130,
                    styles: {
                        fontSize: '16px',
                        color: '#ffffff',
                        backgroundColor: '#3d3d5c',
                        padding: '20px',
                        borderRadius: '8px',
                        borderWidth: '2px',
                        borderColor: '#00b894',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 909,
                    type: 'text',
                    x: 55,
                    y: 215,
                    width: 265,
                    height: 25,
                    content: '⭐ SCORE ⭐',
                    styles: {
                        fontSize: '14px',
                        color: '#55efc4',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold',
                        fontFamily: 'monospace'
                    }
                },
                {
                    id: 910,
                    type: 'data',
                    x: 55,
                    y: 250,
                    width: 265,
                    height: 65,
                    dataField: '점수',
                    styles: {
                        fontSize: '52px',
                        color: '#00b894',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold',
                        fontFamily: 'monospace'
                    }
                },
                // Stats grid
                {
                    id: 911,
                    type: 'box',
                    x: 35,
                    y: 350,
                    width: 145,
                    height: 100,
                    styles: {
                        fontSize: '16px',
                        color: '#ffffff',
                        backgroundColor: '#3d3d5c',
                        padding: '15px',
                        borderRadius: '8px',
                        borderWidth: '2px',
                        borderColor: '#fd79a8',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 912,
                    type: 'text',
                    x: 50,
                    y: 360,
                    width: 115,
                    height: 25,
                    content: 'LEVEL',
                    styles: {
                        fontSize: '12px',
                        color: '#fd79a8',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold',
                        fontFamily: 'monospace'
                    }
                },
                {
                    id: 913,
                    type: 'data',
                    x: 50,
                    y: 390,
                    width: 115,
                    height: 45,
                    dataField: '레벨',
                    styles: {
                        fontSize: '36px',
                        color: '#ff7675',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold',
                        fontFamily: 'monospace'
                    }
                },
                {
                    id: 914,
                    type: 'box',
                    x: 195,
                    y: 350,
                    width: 145,
                    height: 100,
                    styles: {
                        fontSize: '16px',
                        color: '#ffffff',
                        backgroundColor: '#3d3d5c',
                        padding: '15px',
                        borderRadius: '8px',
                        borderWidth: '2px',
                        borderColor: '#fdcb6e',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 915,
                    type: 'text',
                    x: 210,
                    y: 360,
                    width: 115,
                    height: 25,
                    content: 'RANK',
                    styles: {
                        fontSize: '12px',
                        color: '#fdcb6e',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold',
                        fontFamily: 'monospace'
                    }
                },
                {
                    id: 916,
                    type: 'data',
                    x: 210,
                    y: 390,
                    width: 115,
                    height: 45,
                    dataField: '등수',
                    styles: {
                        fontSize: '36px',
                        color: '#ffeaa7',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold',
                        fontFamily: 'monospace'
                    }
                },
                // Progress/HP bar
                {
                    id: 917,
                    type: 'box',
                    x: 35,
                    y: 470,
                    width: 305,
                    height: 100,
                    styles: {
                        fontSize: '16px',
                        color: '#ffffff',
                        backgroundColor: '#3d3d5c',
                        padding: '20px',
                        borderRadius: '8px',
                        borderWidth: '2px',
                        borderColor: '#6c5ce7',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 918,
                    type: 'text',
                    x: 55,
                    y: 485,
                    width: 150,
                    height: 25,
                    content: 'EXP BAR',
                    styles: {
                        fontSize: '14px',
                        color: '#a29bfe',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'bold',
                        fontFamily: 'monospace'
                    }
                },
                {
                    id: 919,
                    type: 'progress',
                    x: 55,
                    y: 520,
                    width: 265,
                    height: 30,
                    value: 78,
                    max: 100,
                    label: '',
                    barColor: '#6c5ce7',
                    backgroundColor: '#2d2d44',
                    showPercentage: true,
                    styles: {
                        fontSize: '12px',
                        color: '#ffffff',
                        backgroundColor: 'transparent',
                        padding: '0px',
                        borderRadius: '4px',
                        borderWidth: '2px',
                        borderColor: '#4a4a6a',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold',
                        fontFamily: 'monospace'
                    }
                },
                // Message box
                {
                    id: 920,
                    type: 'box',
                    x: 35,
                    y: 590,
                    width: 305,
                    height: 130,
                    styles: {
                        fontSize: '16px',
                        color: '#ffffff',
                        backgroundColor: '#3d3d5c',
                        padding: '15px',
                        borderRadius: '8px',
                        borderWidth: '2px',
                        borderColor: '#00cec9',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal'
                    }
                },
                {
                    id: 921,
                    type: 'text',
                    x: 50,
                    y: 600,
                    width: 150,
                    height: 25,
                    content: '💬 MESSAGE',
                    styles: {
                        fontSize: '12px',
                        color: '#00cec9',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'bold',
                        fontFamily: 'monospace'
                    }
                },
                {
                    id: 922,
                    type: 'data',
                    x: 50,
                    y: 630,
                    width: 275,
                    height: 75,
                    dataField: '메시지',
                    styles: {
                        fontSize: '13px',
                        color: '#dfe6e9',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'left',
                        fontWeight: 'normal',
                        fontFamily: 'monospace'
                    }
                },
                // Footer button
                {
                    id: 923,
                    type: 'text',
                    x: 35,
                    y: 735,
                    width: 305,
                    height: 25,
                    content: '▶ CONTINUE',
                    styles: {
                        fontSize: '14px',
                        color: '#00b894',
                        backgroundColor: 'transparent',
                        padding: '5px',
                        borderRadius: '0px',
                        borderWidth: '0px',
                        borderColor: '#000000',
                        borderStyle: 'solid',
                        textAlign: 'center',
                        fontWeight: 'bold',
                        fontFamily: 'monospace'
                    }
                }
            ]
        }
    }
];
