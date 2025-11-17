/**
 * Template Exporter - Export templates in various formats
 */

/**
 * Export as Python dictionary
 */
export function exportAsPythonDict(template) {
    const pythonCode = `
# Mobile Report Template
template = ${JSON.stringify(template, null, 4).replace(/"/g, "'")}

# Usage in Python:
# from flask import render_template_string
#
# def render_report(student_data):
#     html = generate_html_from_template(template, student_data)
#     return html
`;

    downloadFile('template.py', pythonCode, 'text/x-python');
}

/**
 * Export as JSON
 */
export function exportAsJSON(template) {
    const json = JSON.stringify(template, null, 2);
    downloadFile('template.json', json, 'application/json');
}

/**
 * Download file helper
 */
function downloadFile(filename, content, type) {
    const blob = new Blob([content], { type });
    const url = URL.createObjectURL(blob);

    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
}
