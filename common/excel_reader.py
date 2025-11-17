# common/excel_reader.py
"""
엑셀 파일 읽기 공통 모듈 (개선 버전)
"""

import openpyxl
from pathlib import Path
import re


class ExcelReader:
    """엑셀 파일 읽기 클래스 (개선 버전)"""

    def __init__(self, filepath):
        self.filepath = Path(filepath)

        if not self.filepath.exists():
            raise FileNotFoundError(f"엑셀 파일을 찾을 수 없습니다: {filepath}")

        if not str(self.filepath).lower().endswith(('.xlsx', '.xlsm', '.xltx', '.xltm')):
            raise ValueError("지원하지 않는 파일 형식입니다. .xlsx 파일을 사용하세요.")

        self.workbook = None
        self.sheet = None

    def load(self, sheet_name=None, sheet_index=0):
        """
        엑셀 파일 로드

        Parameters:
        -----------
        sheet_name : str, optional
            로드할 시트 이름
        sheet_index : int
            시트 인덱스 (기본값: 0 = 첫 번째 시트)

        Returns:
        --------
        bool : 성공 여부
        """
        try:
            # 읽기 전용으로 로드 (속도 향상)
            self.workbook = openpyxl.load_workbook(
                self.filepath,
                read_only=False,  # 읽기/쓰기 모두 가능
                data_only=True  # 수식 대신 값만 읽기
            )

            # 시트 선택
            if sheet_name:
                if sheet_name not in self.workbook.sheetnames:
                    raise ValueError(f"시트를 찾을 수 없습니다: {sheet_name}")
                self.sheet = self.workbook[sheet_name]
            else:
                self.sheet = self.workbook.worksheets[sheet_index]

            return True

        except PermissionError:
            raise PermissionError(
                f"파일이 다른 프로그램에서 열려 있습니다: {self.filepath.name}\n"
                "엑셀 파일을 닫고 다시 시도해주세요."
            )
        except Exception as e:
            raise Exception(f"엑셀 파일 로드 실패: {e}")

    def get_sheet_names(self):
        """
        시트 이름 목록 반환

        Returns:
        --------
        list : 시트 이름 리스트
        """
        if not self.workbook:
            self.load()

        return self.workbook.sheetnames

    def get_student_names(self, column=1, start_row=2, end_row=None,
                          skip_empty=True, remove_duplicates=False):
        """
        학생 이름 목록 추출

        Parameters:
        -----------
        column : int or str
            이름이 있는 열 번호 (0부터 시작) 또는 열 문자 (예: 'A', 'B')
            기본값: 1 (B열)
        start_row : int
            데이터 시작 행 (기본값: 2)
        end_row : int, optional
            데이터 종료 행 (None이면 끝까지)
        skip_empty : bool
            빈 셀 건너뛰기 (기본값: True)
        remove_duplicates : bool
            중복 제거 (기본값: False)

        Returns:
        --------
        list : 학생 이름 리스트
        """
        if not self.sheet:
            self.load()

        # 열 번호 변환 (문자 → 숫자)
        col_idx = self._convert_column(column)

        students = []
        max_row = end_row if end_row else self.sheet.max_row

        for row_idx in range(start_row, max_row + 1):
            cell_value = self.sheet.cell(row=row_idx, column=col_idx).value

            if cell_value is None:
                if skip_empty:
                    continue
                else:
                    students.append("")
            else:
                name = str(cell_value).strip()

                # 유효성 검사
                if name:
                    # 특수문자나 이상한 값 제거
                    if self._is_valid_name(name):
                        students.append(name)
                    elif not skip_empty:
                        students.append("")
                elif not skip_empty:
                    students.append("")

        # 중복 제거 (순서 유지)
        if remove_duplicates:
            students = list(dict.fromkeys(students))

        return students

    def get_student_data(self, name_column=1, wrong_column=7, start_row=2,
                         end_row=None, skip_empty_names=True):
        """
        학생 이름과 오답 문항 데이터 추출

        Parameters:
        -----------
        name_column : int or str
            이름 열 번호 또는 문자 (기본값: 1 = B열)
        wrong_column : int or str
            오답문항 열 번호 또는 문자 (기본값: 7 = H열)
        start_row : int
            데이터 시작 행
        end_row : int, optional
            데이터 종료 행
        skip_empty_names : bool
            이름이 없는 행 건너뛰기 (기본값: True)

        Returns:
        --------
        list : [{'name': '학생명', 'wrong': '1,3,5', 'wrong_list': [1, 3, 5]}, ...]
        """
        if not self.sheet:
            self.load()

        # 열 번호 변환
        name_col_idx = self._convert_column(name_column)
        wrong_col_idx = self._convert_column(wrong_column)

        data = []
        max_row = end_row if end_row else self.sheet.max_row

        for row_idx in range(start_row, max_row + 1):
            # 이름 읽기
            name_cell = self.sheet.cell(row=row_idx, column=name_col_idx).value

            if name_cell is None:
                if skip_empty_names:
                    continue
                else:
                    name = ""
            else:
                name = str(name_cell).strip()

            # 이름이 없으면 스킵
            if not name and skip_empty_names:
                continue

            # 오답 문항 읽기
            wrong_cell = self.sheet.cell(row=row_idx, column=wrong_col_idx).value
            wrong_str = str(wrong_cell).strip() if wrong_cell else ""

            # 오답 문항 파싱
            wrong_list = self._parse_wrong_questions(wrong_str)

            data.append({
                'name': name,
                'wrong': wrong_str,
                'wrong_list': wrong_list,
                'row': row_idx  # 원본 행 번호 저장
            })

        return data

    def get_column_data(self, column, start_row=2, end_row=None,
                        skip_empty=True, convert_type=None):
        """
        특정 열의 모든 데이터 추출

        Parameters:
        -----------
        column : int or str
            열 번호 또는 문자
        start_row : int
            시작 행
        end_row : int, optional
            종료 행
        skip_empty : bool
            빈 셀 건너뛰기
        convert_type : type, optional
            데이터 타입 변환 (int, float, str 등)

        Returns:
        --------
        list : 데이터 리스트
        """
        if not self.sheet:
            self.load()

        col_idx = self._convert_column(column)
        max_row = end_row if end_row else self.sheet.max_row

        data = []

        for row_idx in range(start_row, max_row + 1):
            cell_value = self.sheet.cell(row=row_idx, column=col_idx).value

            if cell_value is None:
                if not skip_empty:
                    data.append(None)
                continue

            # 타입 변환
            if convert_type:
                try:
                    cell_value = convert_type(cell_value)
                except:
                    if not skip_empty:
                        data.append(None)
                    continue

            data.append(cell_value)

        return data

    def get_row_data(self, row, start_column=1, end_column=None):
        """
        특정 행의 모든 데이터 추출

        Parameters:
        -----------
        row : int
            행 번호
        start_column : int or str
            시작 열
        end_column : int or str, optional
            종료 열

        Returns:
        --------
        list : 데이터 리스트
        """
        if not self.sheet:
            self.load()

        start_col_idx = self._convert_column(start_column)
        max_col = end_column if end_column else self.sheet.max_column
        end_col_idx = self._convert_column(max_col) if isinstance(max_col, str) else max_col

        data = []

        for col_idx in range(start_col_idx, end_col_idx + 1):
            cell_value = self.sheet.cell(row=row, column=col_idx).value
            data.append(cell_value)

        return data

    def find_column_by_header(self, header_text, header_row=1):
        """
        헤더 텍스트로 열 번호 찾기

        Parameters:
        -----------
        header_text : str
            찾을 헤더 텍스트
        header_row : int
            헤더가 있는 행 (기본값: 1)

        Returns:
        --------
        int : 열 번호 (0부터 시작, 못 찾으면 None)
        """
        if not self.sheet:
            self.load()

        for col_idx in range(1, self.sheet.max_column + 1):
            cell_value = self.sheet.cell(row=header_row, column=col_idx).value

            if cell_value and str(cell_value).strip().lower() == header_text.lower():
                return col_idx

        return None

    def _convert_column(self, column):
        """
        열 표시를 숫자로 변환

        Parameters:
        -----------
        column : int or str
            열 번호 또는 문자 (예: 1, 'A', 'B')

        Returns:
        --------
        int : 열 번호 (1부터 시작)
        """
        if isinstance(column, int):
            return column + 1 if column >= 0 else column

        if isinstance(column, str):
            return openpyxl.utils.column_index_from_string(column.upper())

        raise ValueError(f"잘못된 열 형식: {column}")

    def _is_valid_name(self, name):
        """
        유효한 이름인지 검사

        Parameters:
        -----------
        name : str
            검사할 이름

        Returns:
        --------
        bool : 유효 여부
        """
        if not name or len(name) > 50:
            return False

        # 숫자만으로 구성된 경우 제외 (학번 등)
        if name.isdigit():
            return False

        # 특수문자만으로 구성된 경우 제외
        if re.match(r'^[^\w\s가-힣]+$', name):
            return False

        return True

    def _parse_wrong_questions(self, wrong_str):
        """
        오답 문항 문자열을 리스트로 변환

        Parameters:
        -----------
        wrong_str : str
            오답 문항 문자열 (예: "1,3,5" 또는 "1, 3, 5" 또는 "1 3 5")

        Returns:
        --------
        list : 오답 문항 리스트 (예: [1, 3, 5])
        """
        if not wrong_str or wrong_str.lower() in ['없음', 'none', '-', '0']:
            return []

        # 구분자: 쉼표, 공백, 세미콜론 등
        parts = re.split(r'[,\s;]+', wrong_str.strip())

        wrong_list = []
        for part in parts:
            try:
                num = int(part.strip())
                if num > 0:  # 양수만
                    wrong_list.append(num)
            except ValueError:
                continue

        return sorted(list(set(wrong_list)))  # 중복 제거 및 정렬

    def get_statistics(self):
        """
        시트 통계 정보 반환

        Returns:
        --------
        dict : {
            'max_row': int,
            'max_column': int,
            'sheet_name': str,
            'dimensions': str
        }
        """
        if not self.sheet:
            self.load()

        return {
            'max_row': self.sheet.max_row,
            'max_column': self.sheet.max_column,
            'sheet_name': self.sheet.title,
            'dimensions': self.sheet.dimensions
        }

    def close(self):
        """엑셀 파일 닫기"""
        if self.workbook:
            try:
                self.workbook.close()
            except:
                pass
            finally:
                self.workbook = None
                self.sheet = None

    def __enter__(self):
        """with 문 진입"""
        self.load()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """with 문 종료"""
        self.close()

    def __del__(self):
        """소멸자"""
        self.close()


# ==================== 사용 예시 ====================

if __name__ == "__main__":
    # 예시 1: 기본 사용
    with ExcelReader("학생명단.xlsx") as reader:
        students = reader.get_student_names(column=1, start_row=2)
        print(f"학생 수: {len(students)}")
        print(students)

    # 예시 2: 오답 데이터 읽기
    with ExcelReader("채점결과.xlsx") as reader:
        data = reader.get_student_data(
            name_column='B',  # B열 = 이름
            wrong_column='H',  # H열 = 틀린문제
            start_row=2
        )

        for item in data:
            print(f"{item['name']}: {item['wrong_list']}")

    # 예시 3: 헤더로 열 찾기
    with ExcelReader("성적표.xlsx") as reader:
        name_col = reader.find_column_by_header("이름")
        score_col = reader.find_column_by_header("점수")

        if name_col and score_col:
            names = r