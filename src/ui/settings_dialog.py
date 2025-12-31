from PySide6.QtWidgets import (QDialog, QVBoxLayout, QLabel, QLineEdit, 
                               QPushButton, QMessageBox, QFormLayout)
from src.utils.config import ConfigManager

class SettingsDialog(QDialog):
    def __init__(self, config_manager: ConfigManager, parent=None):
        super().__init__(parent)
        self.config = config_manager
        self.setWindowTitle("同步设置")
        self.setFixedSize(400, 250)
        
        layout = QVBoxLayout()
        
        form_layout = QFormLayout()
        
        self.url_edit = QLineEdit()
        self.user_edit = QLineEdit()
        self.pass_edit = QLineEdit()
        self.pass_edit.setEchoMode(QLineEdit.Password)
        
        form_layout.addRow("WebDAV 地址:", self.url_edit)
        form_layout.addRow("账号:", self.user_edit)
        form_layout.addRow("应用密码:", self.pass_edit)
        
        layout.addLayout(form_layout)
        
        self.save_btn = QPushButton("保存")
        self.save_btn.clicked.connect(self.save_settings)
        layout.addWidget(self.save_btn)
        
        self.setLayout(layout)
        self.load_settings()

    def load_settings(self):
        conf = self.config.get_webdav_config()
        self.url_edit.setText(conf.get("webdav_hostname", ""))
        self.user_edit.setText(conf.get("webdav_login", ""))
        self.pass_edit.setText(conf.get("webdav_password", ""))

    def save_settings(self):
        url = self.url_edit.text().strip()
        user = self.user_edit.text().strip()
        pwd = self.pass_edit.text().strip()
        
        if not all([url, user, pwd]):
            QMessageBox.warning(self, "错误", "请填写完整信息")
            return
            
        self.config.set_webdav_config(url, user, pwd)
        QMessageBox.information(self, "成功", "设置已保存")
        self.accept()
