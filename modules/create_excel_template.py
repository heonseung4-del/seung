# -*- coding: utf-8 -*-
"""
학생 명단 Excel 템플릿 생성기
빈 템플릿과 샘플 데이터 템플릿 생성
"""

import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from datetime import datetime


def create_excel_template(output_file="학생명단_템플릿.xlsx", include_sample=False):
    """
    학생 명단 Excel 템플릿 생성

    Parameters:
    -----------
    output_file : str
        출력 파일명
    include_sample : bool
        샘플 데이터 포함 여부
    """

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "학생명단"

    # ========================================
    # 스타일 정의
    # ========================================

    # 헤더 스타일
    header_font = Font(name='맑은 고딕', size=12, bold=True, color='FFFFFF')
    header_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
    header_alignment = Alignment(horizontal='center', vertical='center')

    # 테두리
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )

    # 데이터 스타일
    data_alignment = Alignment(horizontal='center', vertical='center')

    # ========================================
    # 안내 문구 (첫 줄)
    # ========================================
    ws.merge_cells('A1:G1')
    info_cell = ws['A1']
    info_cell.value = "📋 학생 명단 작성 양식 - 2행부터 학생 정보를 입력하세요"
    info_cell.font = Font(name='맑은 고딕', size=11, bold=True, color='1F4E78')
    info_cell.alignment = Alignment(horizontal='left', vertical='center')
    ws.row_dimensions[1].height = 25

    # ========================================
    # 헤더 (2행)
    # ========================================
    headers = [
        ('A2', '이름 *'),
        ('B2', '학년'),
        ('C2', '반'),
        ('D2', '학교'),
        ('E2', '학생 전화번호'),
        ('F2', '학부모 전화번호'),
        ('G2', '메모 (특이사항)')
    ]

    for cell_ref, header_text in headers:
        cell = ws[cell_ref]
        cell.value = header_text
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
        cell.border = thin_border

    ws.row_dimensions[2].height = 30

    # ========================================
    # 샘플 데이터 (선택)
    # ========================================
    if include_sample:
        sample_data = [
            ['김철수', '중1', '1반', '서울중학교', '010-1234-5678', '010-9999-1111', '수학 특기, 집중력 좋음'],
            ['이영희', '중1', '1반', '서울중학교', '010-2345-6789', '010-9999-2222', '영어 우수, 발표 적극적'],
            ['박민수', '중1', '2반', '서울중학교', '010-3456-7890', '010-9999-3333', '체육 특기, 리더십'],
            ['최지원', '중2', '1반', '서울중학교', '010-4567-8901', '010-9999-4444', ''],
            ['정하나', '중2', '2반', '서울중학교', '010-5678-9012', '010-9999-5555', ''],
        ]

        for row_idx, data in enumerate(sample_data, start=3):
            for col_idx, value in enumerate(data, start=1):
                cell = ws.cell(row=row_idx, column=col_idx)
                cell.value = value
                cell.alignment = data_alignment
                cell.border = thin_border

    # ========================================
    # 빈 행 추가 (입력 공간)
    # ========================================
    start_row = 8 if include_sample else 3

    for row_idx in range(start_row, start_row + 20):
        for col_idx in range(1, 8):
            cell = ws.cell(row=row_idx, column=col_idx)
            cell.alignment = data_alignment
            cell.border = thin_border

    # ========================================
    # 열 너비 설정
    # ========================================
    column_widths = {
        'A': 12,  # 이름
        'B': 10,  # 학년
        'C': 10,  # 반
        'D': 18,  # 학교
        'E': 18,  # 학생 전화번호
        'F': 18,  # 학부모 전화번호
        'G': 40,  # 메모
    }

    for col, width in column_widths.items():
        ws.column_dimensions[col].width = width

    # ========================================
    # 데이터 유효성 검사 (선택사항)
    # ========================================
    from openpyxl.worksheet.datavalidation import DataValidation

    # 학년 드롭다운 (B열)
    grade_validation = DataValidation(
        type="list",
        formula1='"초1,초2,초3,초4,초5,초6,중1,중2,중3,고1,고2,고3"',
        allow_blank=True
    )
    ws.add_data_validation(grade_validation)
    grade_validation.add(f'B3:B100')

    # ========================================
    # 설명 시트 추가
    # ========================================
    ws_guide = wb.create_sheet("작성 가이드")

    guide_content = [
        ["📋 학생 명단 작성 가이드", ""],
        ["", ""],
        ["1. 필수 항목", ""],
        ["   • 이름: 반드시 입력해야 합니다", ""],
        ["", ""],
        ["2. 선택 항목", ""],
        ["   • 학년: 드롭다운에서 선택하거나 직접 입력", ""],
        ["   • 반: 숫자 또는 문자 (예: 1반, A반)", ""],
        ["   • 학교: 학교명 입력", ""],
        ["   • 학생 전화번호: 010-1234-5678 형식", ""],
        ["   • 학부모 전화번호: 문자 발송용 (중요!)", ""],
        ["   • 메모: 특이사항, 알레르기, 주의사항 등", ""],
        ["", ""],
        ["3. 주의사항", ""],
        ["   • 2행부터 데이터를 입력하세요 (1행은 안내)", ""],
        ["   • 학부모 전화번호는 문자 발송에 사용됩니다", ""],
        ["   • 중복된 이름이 있으면 가져오기 시 건너뜁니다", ""],
        ["", ""],
        ["4. 프로그램에서 가져오기", ""],
        ["   • 학생 관리 > Excel 가져오기 버튼 클릭", ""],
        ["   • 이 파일 선택", ""],
        ["   • 자동으로 데이터베이스에 저장됩니다", ""],
        ["", ""],
        [f"작성일: {datetime.now().strftime('%Y-%m-%d')}", ""],
    ]

    for row_idx, row_data in enumerate(guide_content, start=1):
        for col_idx, value in enumerate(row_data, start=1):
            cell = ws_guide.cell(row=row_idx, column=col_idx)
            cell.value = value

            if row_idx == 1:
                cell.font = Font(name='맑은 고딕', size=14, bold=True, color='1F4E78')
            elif value.startswith(('1.', '2.', '3.', '4.')):
                cell.font = Font(name='맑은 고딕', size=11, bold=True)
            else:
                cell.font = Font(name='맑은 고딕', size=10)

    ws_guide.column_dimensions['A'].width = 50
    ws_guide.column_dimensions['B'].width = 30

    # ========================================
    # 저장
    # ========================================
    wb.save(output_file)
    print(f"[OK] Excel 템플릿 생성 완료: {output_file}")  # 이모지 제거

    return output_file


if __name__ == "__main__":
    print("=" * 60)
    print("[LIST] 학생 명단 Excel 템플릿 생성기")  # 이모지 제거
    print("=" * 60)
    print()

    # 빈 템플릿 생성
    create_excel_template("학생명단_템플릿.xlsx", include_sample=False)

    # 샘플 데이터 포함 템플릿 생성
    create_excel_template("학생명단_샘플.xlsx", include_sample=True)

    print()
    print("🎉 완료!")
    print()
    print("생성된 파일:")
    print("  1. 학생명단_템플릿.xlsx  - 빈 템플릿")
    print("  2. 학생명단_샘플.xlsx    - 샘플 데이터 포함")
    print()
    input("아무 키나 눌러 종료...")