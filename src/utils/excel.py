import openpyxl
from openpyxl.styles import Font
from typing import List, Dict, Any, Tuple
from src.core.database import DatabaseManager

class ExcelManager:
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
        
        # Mapping of internal field names to friendly headers
        self.headers = [
            ("student_id", "学号"),
            ("name", "姓名"),
            ("member_file", "团员档案"),
            ("high_school_file", "高中档案"),
            ("party_file", "党员档案"),
            ("b_register", "本科入学登记表"),
            ("b_grade", "本科成绩单"),
            ("b_graduate", "本科毕业登记表"),
            ("b_diploma", "本科学位授予决定"),
            ("m_reality", "硕士现实情况表"),
            ("m_admission", "硕士录取审批表"),
            ("m_register", "硕士入学登记表"),
            ("m_grade", "硕士成绩单"),
            ("m_application", "硕士学位申请书"),
            ("m_graduate", "硕士毕业登记表"),
            ("m_diploma", "硕士学位授予决定"),
            ("d_letter", "博士专家推荐信"),
            ("d_sign", "博士报考登记表"),
            ("d_reality", "博士现实情况表"),
            ("d_admission", "博士录取审批表"),
            ("d_register", "博士入学登记表"),
            ("d_grade", "博士成绩单"),
            ("d_application", "博士学位申请书"),
            ("d_graduate", "博士毕业登记表"),
            ("d_diploma", "博士学位授予决定"),
            ("file_location", "档案目前所在地"),
            ("mail_name", "档案转递单位名称"),
            ("mail_address", "档案转递单位地址"),
            ("mail_recipient", "档案转递单位联系人"),
            ("mail_phone", "档案转递单位联系电话")
        ]
        
        self.field_map = {h[1]: h[0] for h in self.headers}
        self.reverse_field_map = {h[0]: h[1] for h in self.headers}

    def generate_template(self, filepath: str):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "导入模板"
        
        # Write Header
        for col_idx, (field, header) in enumerate(self.headers, 1):
            cell = ws.cell(row=1, column=col_idx, value=header)
            cell.font = Font(bold=True)
            
        # Add sample row (optional)
        # ws.cell(row=2, column=1, value="2023001")
        # ws.cell(row=2, column=2, value="张三")
        
        wb.save(filepath)

    def export_data(self, filepath: str):
        data = self.db.get_all_students()
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "档案数据"
        
        # Write Header
        for col_idx, (field, header) in enumerate(self.headers, 1):
            cell = ws.cell(row=1, column=col_idx, value=header)
            cell.font = Font(bold=True)
        
        # Write Data
        for row_idx, record in enumerate(data, 2):
            for col_idx, (field, header) in enumerate(self.headers, 1):
                val = record.get(field)
                # Convert boolean 1/0 to "是"/"否" for better readability? 
                # Or just keep 1/0. Requirements imply boolean status. 
                # Let's use 1/0 or TRUE/FALSE. Excel handles booleans well.
                # However, from DB it is int 0/1. 
                if isinstance(val, int) and field not in ['student_id', 'id', 'file_update_time', 'location_update_time', 'mail_update_time']:
                     # Heuristic for booleans based on column names, but explicit check is better.
                     # All boolean fields start with or contain 'file' or 'b_' etc.
                     # Let's rely on the value being 0/1 for known bool columns.
                     pass 

                ws.cell(row=row_idx, column=col_idx, value=val)
                
        wb.save(filepath)

    def import_data(self, filepath: str) -> Tuple[int, List[str]]:
        """
        Imports data from Excel.
        Returns (success_count, error_messages)
        """
        wb = openpyxl.load_workbook(filepath)
        ws = wb.active
        
        header_row = [cell.value for cell in ws[1]]
        
        # Map Excel columns to DB fields
        col_mapping = {}
        for idx, header_name in enumerate(header_row):
            if header_name in self.field_map:
                col_mapping[idx] = self.field_map[header_name]
        
        if 'student_id' not in col_mapping.values():
            return 0, ["未找到 '学号' 列，无法导入。"]
            
        success_count = 0
        errors = []
        
        existing_students = {s['student_id'] for s in self.db.get_all_students()}
        
        for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
            row_data = {}
            for col_idx, val in enumerate(row):
                if col_idx in col_mapping:
                    field = col_mapping[col_idx]
                    row_data[field] = val
            
            sid = row_data.get('student_id')
            if not sid:
                continue # Skip empty rows
            
            sid = str(sid) # Ensure string
            row_data['student_id'] = sid
            
            if sid in existing_students:
                errors.append(f"行 {row_idx}: 学号 {sid} 已存在，导入失败。")
                continue
            
            # Clean data
            # Convert "是"/"否" or "True"/"False" to 1/0 if necessary
            # Also handle None -> 0 for bools if needed?
            # For now assume clean input or update logic to handle it.
            
            try:
                self.db.add_student(row_data)
                existing_students.add(sid) # Update cache to prevent dupes in same file
                success_count += 1
            except Exception as e:
                errors.append(f"行 {row_idx}: 导入出错 - {str(e)}")
                
        return success_count, errors
