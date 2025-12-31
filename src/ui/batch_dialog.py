from PySide6.QtWidgets import (QDialog, QVBoxLayout, QFormLayout, QComboBox, 
                               QCheckBox, QLineEdit, QDialogButtonBox, QStackedWidget,
                               QLabel, QTextEdit)

class BatchUpdateDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("批量更新")
        self.resize(400, 200)
        
        self.fields = [
            # Basic Files
            ("团员档案", "member_file", "bool"),
            ("高中档案", "high_school_file", "bool"),
            ("党员档案", "party_file", "bool"),
            
            # Bachelor
            ("本科入学登记表", "b_register", "bool"),
            ("本科成绩单", "b_grade", "bool"),
            ("本科毕业登记表", "b_graduate", "bool"),
            ("本科学位授予决定", "b_diploma", "bool"),
            
            # Master
            ("硕士现实情况表", "m_reality", "bool"),
            ("硕士录取审批表", "m_admission", "bool"),
            ("硕士入学登记表", "m_register", "bool"),
            ("硕士成绩单", "m_grade", "bool"),
            ("硕士学位申请书", "m_application", "bool"),
            ("硕士毕业登记表", "m_graduate", "bool"),
            ("硕士学位授予决定", "m_diploma", "bool"),
            
            # PhD
            ("博士专家推荐信", "d_letter", "bool"),
            ("博士报考登记表", "d_sign", "bool"),
            ("博士现实情况表", "d_reality", "bool"),
            ("博士录取审批表", "d_admission", "bool"),
            ("博士入学登记表", "d_register", "bool"),
            ("博士成绩单", "d_grade", "bool"),
            ("博士学位申请书", "d_application", "bool"),
            ("博士毕业登记表", "d_graduate", "bool"),
            ("博士学位授予决定", "d_diploma", "bool"),
            
            # Logistics
            ("档案所在地", "file_location", "text"),
            ("转递单位名称", "mail_name", "text"),
            ("转递单位地址", "mail_address", "text"),
            ("转递单位联系人", "mail_recipient", "text"),
            ("转递单位联系电话", "mail_phone", "text"),
            
            # Notes
            ("备注", "notes", "text_area"),
        ]
        
        self.layout = QVBoxLayout(self)
        self.form_layout = QFormLayout()
        
        self.field_combo = QComboBox()
        for label, _, _ in self.fields:
            self.field_combo.addItem(label)
        self.field_combo.currentIndexChanged.connect(self.on_field_changed)
        
        self.form_layout.addRow("选择字段:", self.field_combo)
        
        # Input widgets stack
        self.input_stack = QStackedWidget()
        
        # 0: Boolean Input
        self.bool_input = QCheckBox("是/否")
        self.input_stack.addWidget(self.bool_input)
        
        # 1: Text Input
        self.text_input = QLineEdit()
        self.input_stack.addWidget(self.text_input)
        
        # 2: Text Area Input
        self.text_area_input = QTextEdit()
        self.text_area_input.setMaximumHeight(80)
        self.input_stack.addWidget(self.text_area_input)
        
        self.form_layout.addRow("新值:", self.input_stack)
        
        self.layout.addLayout(self.form_layout)
        
        # Buttons
        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        self.layout.addWidget(self.buttons)
        
        # Init state
        self.on_field_changed(0)

    def on_field_changed(self, index):
        _, _, field_type = self.fields[index]
        if field_type == "bool":
            self.input_stack.setCurrentIndex(0)
        elif field_type == "text":
            self.input_stack.setCurrentIndex(1)
        elif field_type == "text_area":
            self.input_stack.setCurrentIndex(2)

    def get_data(self):
        index = self.field_combo.currentIndex()
        label, col_name, field_type = self.fields[index]
        
        value = None
        if field_type == "bool":
            value = self.bool_input.isChecked()
        elif field_type == "text":
            value = self.text_input.text().strip()
        elif field_type == "text_area":
            value = self.text_area_input.toPlainText().strip()
            
        return col_name, value, label
