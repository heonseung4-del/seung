/**
 * File Handler - Save/Load template files
 */

/**
 * Save template as JSON file
 */
export function saveTemplate(template) {
    const json = JSON.stringify(template, null, 2);
    const blob = new Blob([json], { type: 'application/json' });
    const url = URL.createObjectURL(blob);

    const a = document.createElement('a');
    a.href = url;
    a.download = `mobile-report-template-${Date.now()}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);

    console.log('✅ 템플릿이 저장되었습니다');
}

/**
 * Load template from JSON file
 */
export function loadTemplate(callback) {
    const input = document.getElementById('file-input');

    input.onchange = (e) => {
        const file = e.target.files[0];
        if (!file) return;

        const reader = new FileReader();
        reader.onload = (event) => {
            try {
                const template = JSON.parse(event.target.result);
                callback(template);
                console.log('✅ 템플릿이 로드되었습니다');
            } catch (error) {
                alert('템플릿 파일을 읽는 중 오류가 발생했습니다.');
                console.error(error);
            }
        };
        reader.readAsText(file);

        // Reset input
        input.value = '';
    };

    input.click();
}

/**
 * Export template as HTML
 */
export function exportHTML(template) {
    const html = generateHTML(template);
    const blob = new Blob([html], { type: 'text/html' });
    const url = URL.createObjectURL(blob);

    const a = document.createElement('a');
    a.href = url;
    a.download = `mobile-report-${Date.now()}.html`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);

    console.log('✅ HTML이 생성되었습니다');
}

/**
 * Generate HTML from template
 */
function generateHTML(template) {
    const { canvas, blocks } = template;

    let blocksHTML = '';

    blocks.forEach(block => {
        const styles = `
            position: absolute;
            left: ${block.x}px;
            top: ${block.y}px;
            width: ${block.width}px;
            height: ${block.height}px;
            font-size: ${block.styles.fontSize};
            color: ${block.styles.color};
            background-color: ${block.styles.backgroundColor};
            padding: ${block.styles.padding};
            border-radius: ${block.styles.borderRadius};
            border: ${block.styles.borderWidth} ${block.styles.borderStyle || 'solid'} ${block.styles.borderColor};
            text-align: ${block.styles.textAlign};
            font-weight: ${block.styles.fontWeight};
        `.trim();

        let content = '';

        if (block.type === 'text') {
            content = block.content;
        } else if (block.type === 'data') {
            content = `{${block.dataField}}`;
        } else if (block.type === 'image') {
            content = `<img src="${block.imageData || block.imageUrl}" alt="${block.altText}" style="width: 100%; height: 100%; object-fit: ${block.objectFit};">`;
        } else if (block.type === 'progress') {
            const percentage = Math.round((block.value / block.max) * 100);
            content = `
                ${block.label ? `<div>${block.label}</div>` : ''}
                <div style="background: ${block.backgroundColor}; border-radius: 10px; overflow: hidden; height: 20px;">
                    <div style="width: ${percentage}%; height: 100%; background: ${block.barColor}; display: flex; align-items: center; justify-content: center; color: white; font-size: 12px;">
                        ${block.showPercentage ? `${percentage}%` : ''}
                    </div>
                </div>
            `;
        } else if (block.type === 'icon') {
            content = `<i class="${block.iconClass}" style="font-size: ${block.iconSize}; color: ${block.iconColor};"></i>`;
        }

        blocksHTML += `<div style="${styles}">${content}</div>\n`;
    });

    return `<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>모바일 리포트</title>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.1/css/all.min.css">
    <style>
        body {
            margin: 0;
            padding: 20px;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Malgun Gothic', sans-serif;
            background: #f0f0f0;
        }
        .mobile-report {
            max-width: ${canvas.width}px;
            height: ${canvas.height}px;
            margin: 0 auto;
            background: white;
            position: relative;
            box-shadow: 0 4px 12px rgba(0,0,0,0.1);
        }
    </style>
</head>
<body>
    <div class="mobile-report">
        ${blocksHTML}
    </div>
</body>
</html>`;
}
