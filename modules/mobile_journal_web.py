# -*- coding: utf-8 -*-
"""
📱 모바일 수업일지 입력 웹 인터페이스
- 스마트폰으로 터치하면서 과제 입력
- 같은 와이파이에서 접속
"""

from flask import Flask, render_template_string, request, jsonify
from pathlib import Path
import sys
import socket

# 데이터베이스 매니저 import
sys.path.insert(0, str(Path(__file__).parent.parent / 'project'))
try:
    from database_manager import DatabaseManager

    DB_AVAILABLE = True
except ImportError:
    DB_AVAILABLE = False
    print("[WARNING] database_manager.py를 찾을 수 없습니다!")  # 이모지 제거

app = Flask(__name__)


def get_db():
    """각 요청마다 새로운 데이터베이스 연결 생성"""
    if not DB_AVAILABLE:
        return None
    db = DatabaseManager()
    db.connect()
    return db


# HTML 템플릿 (스마트폰 터치 최적화)
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>📱 수업일지 입력</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
            -webkit-tap-highlight-color: transparent;
        }

        body {
            font-family: -apple-system, BlinkMacSystemFont, "Malgun Gothic", sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 10px;
        }

        .container {
            max-width: 600px;
            margin: 0 auto;
            background: white;
            border-radius: 20px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.2);
            overflow: hidden;
        }

        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            text-align: center;
        }

        .header h1 {
            font-size: 24px;
            margin-bottom: 5px;
        }

        .header .subtitle {
            font-size: 14px;
            opacity: 0.9;
        }

        .selector {
            padding: 20px;
            background: #f8f9fa;
            border-bottom: 2px solid #e9ecef;
        }

        .selector label {
            display: block;
            font-weight: bold;
            margin-bottom: 8px;
            color: #495057;
        }

        .selector select {
            width: 100%;
            padding: 15px;
            font-size: 16px;
            border: 2px solid #dee2e6;
            border-radius: 10px;
            background: white;
            margin-bottom: 15px;
        }

        .progress-section {
            padding: 20px;
            background: #f8f9fa;
            border-bottom: 2px solid #e9ecef;
        }

        .progress-section h3 {
            color: #495057;
            margin-bottom: 15px;
            font-size: 16px;
        }

        .progress-section input {
            width: 100%;
            padding: 12px;
            font-size: 16px;
            border: 2px solid #dee2e6;
            border-radius: 10px;
            margin-bottom: 10px;
        }

        .students-list {
            padding: 15px;
        }

        .student-card {
            background: white;
            border: 2px solid #e9ecef;
            border-radius: 15px;
            padding: 15px;
            margin-bottom: 15px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.05);
        }

        .student-name {
            font-size: 18px;
            font-weight: bold;
            color: #212529;
            margin-bottom: 15px;
            padding-bottom: 10px;
            border-bottom: 2px solid #f1f3f5;
        }

        .section-title {
            font-size: 14px;
            font-weight: bold;
            color: #6c757d;
            margin-bottom: 10px;
            margin-top: 15px;
        }

        .section-title:first-of-type {
            margin-top: 0;
        }

        .attendance-buttons {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 8px;
            margin-bottom: 15px;
        }

        .attendance-btn {
            padding: 15px;
            font-size: 15px;
            font-weight: bold;
            border: 2px solid #dee2e6;
            border-radius: 10px;
            background: white;
            cursor: pointer;
            transition: all 0.2s;
            touch-action: manipulation;
        }

        .attendance-btn:active {
            transform: scale(0.95);
        }

        .attendance-btn.selected {
            border-color: #667eea;
            background: #667eea;
            color: white;
        }

        .attendance-btn.present.selected { background: #28a745; border-color: #28a745; }
        .attendance-btn.late.selected { background: #ffc107; border-color: #ffc107; color: #000; }
        .attendance-btn.absent.selected { background: #dc3545; border-color: #dc3545; }
        .attendance-btn.early_leave.selected { background: #fd7e14; border-color: #fd7e14; }
        .attendance-btn.video_makeup.selected { background: #17a2b8; border-color: #17a2b8; }

        .assignment-section {
            margin-bottom: 12px;
        }

        .assignment-name {
            font-size: 13px;
            color: #495057;
            margin-bottom: 8px;
            font-weight: 600;
        }

        .grade-buttons {
            display: grid;
            grid-template-columns: repeat(7, 1fr);
            gap: 5px;
        }

        .grade-btn {
            padding: 12px 5px;
            font-size: 14px;
            font-weight: bold;
            border: 2px solid #dee2e6;
            border-radius: 8px;
            background: white;
            cursor: pointer;
            transition: all 0.2s;
            touch-action: manipulation;
        }

        .grade-btn:active {
            transform: scale(0.9);
        }

        .grade-btn.selected {
            border-color: #667eea;
            background: #667eea;
            color: white;
        }

        .save-button {
            position: sticky;
            bottom: 0;
            background: white;
            padding: 15px;
            border-top: 2px solid #e9ecef;
            text-align: center;
        }

        .save-button button {
            width: 100%;
            padding: 18px;
            font-size: 18px;
            font-weight: bold;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 15px;
            cursor: pointer;
            transition: all 0.3s;
            box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
            touch-action: manipulation;
        }

        .save-button button:active {
            transform: scale(0.98);
            box-shadow: 0 2px 8px rgba(102, 126, 234, 0.4);
        }

        .message {
            position: fixed;
            top: 20px;
            left: 50%;
            transform: translateX(-50%);
            padding: 15px 30px;
            background: #28a745;
            color: white;
            border-radius: 10px;
            font-weight: bold;
            display: none;
            z-index: 1000;
            box-shadow: 0 4px 15px rgba(0,0,0,0.2);
        }

        .message.show {
            display: block;
            animation: slideDown 0.3s ease-out;
        }

        @keyframes slideDown {
            from {
                transform: translateX(-50%) translateY(-20px);
                opacity: 0;
            }
            to {
                transform: translateX(-50%) translateY(0);
                opacity: 1;
            }
        }

        .loading {
            text-align: center;
            padding: 40px;
            color: #6c757d;
        }
    </style>
</head>
<body>
    <div class="message" id="message"></div>

    <div class="container">
        <div class="header">
            <h1>📱 수업일지 입력</h1>
            <div class="subtitle">터치로 빠르게 입력하세요</div>
        </div>

        <div class="selector">
            <label for="journalSelect">수업일지 선택</label>
            <select id="journalSelect" onchange="loadJournal()">
                <option value="">일지를 선택하세요</option>
            </select>
        </div>

        <div id="progressSection" class="progress-section" style="display:none;">
            <h3>📚 수업 진도</h3>
            <input type="text" id="progressBook" placeholder="교재명">
            <input type="text" id="progressChapter" placeholder="단원/챕터">
            <input type="text" id="progressPages" placeholder="페이지">
        </div>

        <div id="studentsContainer" class="students-list">
            <div class="loading">수업일지를 선택해주세요</div>
        </div>

        <div class="save-button" id="saveButton" style="display:none;">
            <button onclick="saveJournal()">💾 저장하기</button>
        </div>
    </div>

    <script>
        let currentJournalId = null;
        let studentsData = [];

        // 페이지 로드 시 일지 목록 불러오기
        window.onload = function() {
            loadJournalList();
        };

        // 수업일지 목록 불러오기
        function loadJournalList() {
            fetch('/api/journals')
                .then(response => response.json())
                .then(data => {
                    const select = document.getElementById('journalSelect');
                    select.innerHTML = '<option value="">일지를 선택하세요</option>';

                    data.journals.forEach(journal => {
                        const option = document.createElement('option');
                        option.value = journal.id;
                        option.textContent = `${journal.date} - ${journal.class_name} (${journal.student_count}명)`;
                        select.appendChild(option);
                    });
                });
        }

        // 수업일지 불러오기
        function loadJournal() {
            const select = document.getElementById('journalSelect');
            const journalId = select.value;

            if (!journalId) {
                document.getElementById('studentsContainer').innerHTML = '<div class="loading">수업일지를 선택해주세요</div>';
                document.getElementById('saveButton').style.display = 'none';
                document.getElementById('progressSection').style.display = 'none';
                return;
            }

            currentJournalId = journalId;

            fetch(`/api/journal/${journalId}`)
                .then(response => response.json())
                .then(data => {
                    renderStudents(data);
                    renderProgress(data);
                    document.getElementById('saveButton').style.display = 'block';
                    document.getElementById('progressSection').style.display = 'block';
                });
        }

        // 진도 렌더링
        function renderProgress(data) {
            document.getElementById('progressBook').value = data.progress_book || '';
            document.getElementById('progressChapter').value = data.progress_chapter || '';
            document.getElementById('progressPages').value = data.progress_pages || '';
        }

        // 학생 목록 렌더링
        function renderStudents(data) {
            studentsData = data.students;
            const container = document.getElementById('studentsContainer');
            container.innerHTML = '';

            data.students.forEach((student, index) => {
                const card = createStudentCard(student, index);
                container.appendChild(card);
            });
        }

        // 학생 카드 생성
        function createStudentCard(student, index) {
            const card = document.createElement('div');
            card.className = 'student-card';

            // 학생 이름
            const nameDiv = document.createElement('div');
            nameDiv.className = 'student-name';
            nameDiv.textContent = student.student_name;  // student.name → student.student_name
            card.appendChild(nameDiv);

            // 출결 섹션
            const attendanceTitle = document.createElement('div');
            attendanceTitle.className = 'section-title';
            attendanceTitle.textContent = '출결';
            card.appendChild(attendanceTitle);

            const attendanceButtons = document.createElement('div');
            attendanceButtons.className = 'attendance-buttons';

            const attendanceOptions = [
                { value: 'present', label: '정시도착', class: 'present' },
                { value: 'late', label: '지각', class: 'late' },
                { value: 'absent', label: '결석', class: 'absent' },
                { value: 'early_leave', label: '조퇴', class: 'early_leave' },
                { value: 'video_makeup', label: '영상보강', class: 'video_makeup' }
            ];

            attendanceOptions.forEach(option => {
                const btn = document.createElement('button');
                btn.className = `attendance-btn ${option.class}`;
                btn.textContent = option.label;
                btn.onclick = () => selectAttendance(index, option.value);
                if (student.attendance === option.value) {
                    btn.classList.add('selected');
                }
                attendanceButtons.appendChild(btn);
            });

            card.appendChild(attendanceButtons);

            // 과제 섹션
            if (student.assignments && student.assignments.length > 0) {
                const assignmentTitle = document.createElement('div');
                assignmentTitle.className = 'section-title';
                assignmentTitle.textContent = '과제';
                card.appendChild(assignmentTitle);

                student.assignments.forEach((assignment, assignIndex) => {
                    const assignDiv = document.createElement('div');
                    assignDiv.className = 'assignment-section';

                    const assignName = document.createElement('div');
                    assignName.className = 'assignment-name';
                    assignName.textContent = assignment.assignment_name;
                    assignDiv.appendChild(assignName);

                    const gradeButtons = document.createElement('div');
                    gradeButtons.className = 'grade-buttons';

                    const grades = ['S', 'A', 'B', 'C', 'D', 'E', 'F'];
                    grades.forEach(grade => {
                        const btn = document.createElement('button');
                        btn.className = 'grade-btn';
                        btn.textContent = grade;
                        btn.onclick = () => selectGrade(index, assignIndex, grade);
                        if (assignment.grade === grade) {
                            btn.classList.add('selected');
                        }
                        gradeButtons.appendChild(btn);
                    });

                    assignDiv.appendChild(gradeButtons);
                    card.appendChild(assignDiv);
                });
            }

            return card;
        }

        // 출결 선택
        function selectAttendance(studentIndex, attendance) {
            studentsData[studentIndex].attendance = attendance;

            // 버튼 UI 업데이트
            const card = document.querySelectorAll('.student-card')[studentIndex];
            const buttons = card.querySelectorAll('.attendance-btn');
            buttons.forEach(btn => btn.classList.remove('selected'));

            const selectedBtn = Array.from(buttons).find(btn => {
                const options = {
                    '정시도착': 'present',
                    '지각': 'late',
                    '결석': 'absent',
                    '조퇴': 'early_leave',
                    '영상보강': 'video_makeup'
                };
                return options[btn.textContent] === attendance;
            });

            if (selectedBtn) {
                selectedBtn.classList.add('selected');
            }
        }

        // 과제 등급 선택
        function selectGrade(studentIndex, assignIndex, grade) {
            studentsData[studentIndex].assignments[assignIndex].grade = grade;

            // 버튼 UI 업데이트
            const card = document.querySelectorAll('.student-card')[studentIndex];
            const assignmentSections = card.querySelectorAll('.assignment-section');
            const buttons = assignmentSections[assignIndex].querySelectorAll('.grade-btn');

            buttons.forEach(btn => btn.classList.remove('selected'));

            const selectedBtn = Array.from(buttons).find(btn => btn.textContent === grade);
            if (selectedBtn) {
                selectedBtn.classList.add('selected');
            }
        }

        // 저장하기
        function saveJournal() {
            const data = {
                journal_id: currentJournalId,
                progress_book: document.getElementById('progressBook').value,
                progress_chapter: document.getElementById('progressChapter').value,
                progress_pages: document.getElementById('progressPages').value,
                students: studentsData.map(student => ({
                    id: student.id,
                    attendance: student.attendance,
                    assignments: student.assignments.map(assign => ({
                        id: assign.id,
                        grade: assign.grade
                    }))
                }))
            };

            fetch('/api/save', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(data)
            })
            .then(response => response.json())
            .then(result => {
                if (result.success) {
                    showMessage('✅ 저장되었습니다!');
                } else {
                    showMessage('❌ 저장 실패', 'error');
                }
            })
            .catch(error => {
                showMessage('❌ 저장 실패', 'error');
            });
        }

        // 메시지 표시
        function showMessage(text, type = 'success') {
            const message = document.getElementById('message');
            message.textContent = text;
            message.style.background = type === 'success' ? '#28a745' : '#dc3545';
            message.classList.add('show');

            setTimeout(() => {
                message.classList.remove('show');
            }, 2000);
        }
    </script>
</body>
</html>
"""


def get_local_ip():
    """로컬 IP 주소 가져오기"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "127.0.0.1"


@app.route('/')
def index():
    """메인 페이지"""
    return render_template_string(HTML_TEMPLATE)


@app.route('/api/journals')
def get_journals():
    """수업일지 목록 API"""
    db = get_db()
    if not db:
        return jsonify({'journals': []})

    try:
        journals = db.get_all_journals()
        print(f"\n[DEBUG] 조회된 수업일지 수: {len(journals)}")

        result = []
        for journal in journals:
            print(f"[DEBUG] 일지 ID: {journal['id']}, 학생수: {journal['student_count']}")
            result.append({
                'id': journal['id'],
                'date': journal['date'],
                'class_name': journal['class_name'],
                'student_count': journal['student_count']  # DB에서 이미 계산된 값 사용
            })

        return jsonify({'journals': result})
    except Exception as e:
        print(f"[오류] get_journals: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'journals': []})


@app.route('/api/journal/<int:journal_id>')
def get_journal(journal_id):
    """특정 수업일지 상세 정보 API"""
    db = get_db()
    if not db:
        return jsonify({'error': 'Database not available'})

    try:
        print(f"\n[DEBUG] 수업일지 조회 요청: ID={journal_id}")
        journal = db.get_journal_with_students(journal_id)

        if not journal:
            print(f"[DEBUG] 일지를 찾을 수 없음: ID={journal_id}")
            return jsonify({'error': 'Journal not found'})

        print(f"[DEBUG] 일지 정보: 날짜={journal['date']}, 반={journal['class_name']}")
        print(f"[DEBUG] 학생 수: {len(journal.get('students', []))}")

        if journal.get('students'):
            for i, student in enumerate(journal['students'][:3]):  # 처음 3명만
                print(f"[DEBUG] 학생 {i + 1}: {student['student_name']}, 출결={student['attendance']}")
                print(f"[DEBUG]   과제 수: {len(student.get('assignments', []))}")

        return jsonify({
            'id': journal['id'],
            'date': journal['date'],
            'class_name': journal['class_name'],
            'progress_book': journal.get('progress_book', ''),
            'progress_chapter': journal.get('progress_chapter', ''),
            'progress_pages': journal.get('progress_pages', ''),
            'students': journal['students']
        })
    except Exception as e:
        print(f"[오류] get_journal: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)})


@app.route('/api/save', methods=['POST'])
def save_journal():
    """수업일지 저장 API"""
    db = get_db()
    if not db:
        return jsonify({'success': False, 'message': 'Database not available'})

    try:
        data = request.json
        print(f"\n[DEBUG] 저장 요청: journal_id={data.get('journal_id')}")
        print(f"[DEBUG] 학생 수: {len(data.get('students', []))}")

        # 진도 업데이트
        db.update_journal(
            journal_id=data['journal_id'],
            progress_book=data.get('progress_book', ''),
            progress_chapter=data.get('progress_chapter', ''),
            progress_pages=data.get('progress_pages', ''),
            next_assignment=''  # 모바일에서는 다음 과제 입력 안함
        )

        # 학생별 출결 및 과제 업데이트
        for student in data['students']:
            # 출결 업데이트
            db.update_journal_student(
                journal_student_id=student['id'],
                attendance=student['attendance']
            )

            # 과제 등급 업데이트
            for assignment in student.get('assignments', []):
                db.update_journal_assignment(
                    assignment_id=assignment['id'],
                    grade=assignment['grade']
                )

        print(f"[DEBUG] 저장 완료!")
        return jsonify({'success': True, 'message': '저장되었습니다'})
    except Exception as e:
        print(f"[오류] save_journal: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)})


def start_server(host='0.0.0.0', port=5000):
    """
    Flask 서버 시작 (별도 스레드에서 실행 가능)
    메인 런처에서 호출할 때 사용
    """
    if not DB_AVAILABLE:
        print("[ERROR] database_manager.py를 찾을 수 없습니다!")  # 이모지 제거
        return False

    # 데이터베이스 초기화
    print("[STAT] 데이터베이스 초기화 중...")  # 이모지 제거
    init_db = DatabaseManager()
    init_db.connect()
    init_db.initialize_database()
    init_db.initialize_class_tables()
    init_db.initialize_journal_tables()
    init_db.close()
    print("[OK] 데이터베이스 준비 완료!")  # 이모지 제거

    # Flask 서버 실행
    try:
        app.run(host=host, port=port, debug=False, use_reloader=False)
        return True
    except Exception as e:
        print(f"[ERROR] 서버 시작 실패: {e}")  # 이모지 제거
        return False


def main():
    """서버 실행 (독립 실행용)"""

    if not DB_AVAILABLE:
        print("[ERROR] database_manager.py를 찾을 수 없습니다!")  # 이모지 제거
        return

    # 로컬 IP 출력
    local_ip = get_local_ip()
    port = 5000

    print("\n" + "=" * 60)
    print("[MOBILE] 모바일 수업일지 입력 서버 시작!")  # 이모지 제거
    print("=" * 60)
    print(f"\n[PC] 컴퓨터에서 접속: http://localhost:{port}")  # 이모지 제거
    print(f"[MOBILE] 스마트폰에서 접속: http://{local_ip}:{port}")  # 이모지 제거
    print("\n[WARNING]  스마트폰과 컴퓨터가 같은 와이파이(또는 같은 공유기)에 연결되어 있어야 합니다!")  # 이모지 제거
    print("\n종료하려면 Ctrl+C를 누르세요.\n")
    print("=" * 60 + "\n")

    # 서버 시작
    start_server(host='0.0.0.0', port=port)


if __name__ == "__main__":
    main()