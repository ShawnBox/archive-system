import datetime
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
                               QPushButton, QTabWidget, QWidget, QCheckBox, 
                               QScrollArea, QFormLayout, QMessageBox, QTextEdit, QGroupBox)
from src.core.database import DatabaseManager

class EditDialog(QDialog):
    def __init__(self, db_manager: DatabaseManager, student_id=None, parent=None):
        super().__init__(parent)
        self.db = db_manager
        self.student_id = student_id
        self.is_new = student_id is None
        self.setWindowTitle("编辑档案" if not self.is_new else "新增档案")
        self.resize(600, 500)
        
        self.layout = QVBoxLayout(self)
        
        # Tabs for different sections
        self.tabs = QTabWidget()
        self.layout.addWidget(self.tabs)
        
        # Data holders
        self.inputs = {}
        
        # Initialize Tabs
        self.init_basic_tab()
        self.init_bachelor_tab()
        self.init_master_tab()
        self.init_phd_tab()
        self.init_logistics_tab()
        
        # Buttons
        btn_layout = QHBoxLayout()
        self.save_btn = QPushButton("保存")
        self.save_btn.clicked.connect(self.save_data)
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.clicked.connect(self.reject)
        
        btn_layout.addStretch()
        btn_layout.addWidget(self.save_btn)
        btn_layout.addWidget(self.cancel_btn)
        self.layout.addLayout(btn_layout)
        
        if not self.is_new:
            self.load_data()

    def create_checkboxes(self, parent_layout, items):
        for key, label in items:
            cb = QCheckBox(label)
            parent_layout.addWidget(cb)
            self.inputs[key] = cb

    def init_basic_tab(self):
        tab = QWidget()
        layout = QFormLayout()
        
        self.sid_edit = QLineEdit()
        self.name_edit = QLineEdit()
        
        if not self.is_new:
            self.sid_edit.setReadOnly(True)
        
        layout.addRow("学号:", self.sid_edit)
        layout.addRow("姓名:", self.name_edit)
        
        # Basic Files
        cb_layout = QVBoxLayout()
        items = [
            ("member_file", "团员档案"),
            ("high_school_file", "高中档案"),
            ("party_file", "党员档案")
        ]
        self.create_checkboxes(cb_layout, items)
        layout.addRow(QLabel("基础档案:"), cb_layout)
        
        # Notes
        self.inputs['notes'] = QTextEdit()
        self.inputs['notes'].setMaximumHeight(100)
        layout.addRow("备注:", self.inputs['notes'])

        # Timestamps Display
        if not self.is_new:
            ts_group = QGroupBox("更新时间")
            ts_layout = QFormLayout()
            self.ts_labels = {}
            for field in ['file_update_time', 'location_update_time', 'mail_update_time']:
                self.ts_labels[field] = QLabel("N/A")
                ts_layout.addRow(field.replace("_update_time", " 更新:"), self.ts_labels[field])
            ts_group.setLayout(ts_layout)
            layout.addRow(ts_group)

        tab.setLayout(layout)
        self.tabs.addTab(tab, "基础信息")

    def init_bachelor_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()
        items = [
            ("b_register", "本科入学登记表"),
            ("b_grade", "本科成绩单"),
            ("b_graduate", "本科毕业登记表"),
            ("b_diploma", "本科学位授予决定")
        ]
        self.create_checkboxes(layout, items)
        layout.addStretch()
        tab.setLayout(layout)
        self.tabs.addTab(tab, "本科阶段")

    def init_master_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()
        items = [
            ("m_reality", "硕士现实情况表"),
            ("m_admission", "硕士录取审批表"),
            ("m_register", "硕士入学登记表"),
            ("m_grade", "硕士成绩单"),
            ("m_application", "硕士学位申请书"),
            ("m_graduate", "硕士毕业登记表"),
            ("m_diploma", "硕士学位授予决定")
        ]
        self.create_checkboxes(layout, items)
        layout.addStretch()
        tab.setLayout(layout)
        self.tabs.addTab(tab, "硕士阶段")

    def init_phd_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()
        items = [
            ("d_letter", "博士专家推荐信"),
            ("d_sign", "博士报考登记表"),
            ("d_reality", "博士现实情况表"),
            ("d_admission", "博士录取审批表"),
            ("d_register", "博士入学登记表"),
            ("d_grade", "博士成绩单"),
            ("d_application", "博士学位申请书"),
            ("d_graduate", "博士毕业登记表"),
            ("d_diploma", "博士学位授予决定")
        ]
        self.create_checkboxes(layout, items)
        layout.addStretch()
        tab.setLayout(layout)
        self.tabs.addTab(tab, "博士阶段")

    def init_logistics_tab(self):
        tab = QWidget()
        layout = QFormLayout()
        
        self.inputs['file_location'] = QLineEdit()
        self.inputs['mail_name'] = QLineEdit()
        self.inputs['mail_address'] = QLineEdit()
        self.inputs['mail_recipient'] = QLineEdit()
        self.inputs['mail_phone'] = QLineEdit()
        
        layout.addRow("档案所在地:", self.inputs['file_location'])
        layout.addRow("转递单位:", self.inputs['mail_name'])
        layout.addRow("转递地址:", self.inputs['mail_address'])
        layout.addRow("联系人:", self.inputs['mail_recipient'])
        layout.addRow("联系电话:", self.inputs['mail_phone'])
        
        tab.setLayout(layout)
        self.tabs.addTab(tab, "物流信息")

    def load_data(self):
        data = self.db.get_student(self.student_id)
        if not data:
            return
            
        self.sid_edit.setText(data.get("student_id", ""))
        self.name_edit.setText(data.get("name", ""))
        
        for key, widget in self.inputs.items():
            val = data.get(key)
            if isinstance(widget, QCheckBox):
                widget.setChecked(bool(val))
            elif isinstance(widget, QLineEdit):
                widget.setText(str(val) if val is not None else "")
            elif isinstance(widget, QTextEdit):
                widget.setPlainText(str(val) if val is not None else "")

        # Load Timestamps
        if hasattr(self, 'ts_labels'):
            for key, label in self.ts_labels.items():
                ts = data.get(key, 0)
                if ts:
                    dt_str = datetime.datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M:%S')
                    label.setText(dt_str)
                else:
                    label.setText("从未")

    def save_data(self):
        sid = self.sid_edit.text().strip()
        name = self.name_edit.text().strip()
        
        if not sid:
            QMessageBox.warning(self, "错误", "学号不能为空")
            return
            
        data = {
            "student_id": sid,
            "name": name
        }
        
        for key, widget in self.inputs.items():
            if isinstance(widget, QCheckBox):
                data[key] = widget.isChecked()
            elif isinstance(widget, QLineEdit):
                data[key] = widget.text().strip()
            elif isinstance(widget, QTextEdit):
                data[key] = widget.toPlainText().strip()
        
        try:
            if self.is_new:
                self.db.add_student(data)
            else:
                self.db.update_student(self.student_id, data)
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "错误", str(e))
