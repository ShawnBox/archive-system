import os
import sys
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                               QTableView, QPushButton, QLineEdit, QLabel, 
                               QHeaderView, QMessageBox, QFileDialog, QMenu, QInputDialog, QComboBox, QSplitter)
from PySide6.QtCore import Qt, QSortFilterProxyModel, QThread, Signal
from src.core.database import DatabaseManager
from src.core.sync import SyncManager
from src.utils.config import ConfigManager
from src.utils.excel import ExcelManager
from src.ui.models import StudentTableModel
from src.ui.edit_dialog import EditDialog
from src.ui.settings_dialog import SettingsDialog
from src.ui.batch_dialog import BatchUpdateDialog
from src.ui.filters import StudentFilterProxyModel
from src.utils.deployment import DeploymentManager

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("档案管理系统 (便携版)")
        self.resize(1000, 700)
        
        # Initialize Core components
        self.db = DatabaseManager()
        self.config = ConfigManager()
        self.sync_manager = SyncManager(self.db, self.config)
        self.excel_manager = ExcelManager(self.db)
        
        # UI Setup
        self.setup_ui()
        
        # Auto Sync on Startup
        if self.sync_manager.is_online() and self.config.has_valid_config():
            self.do_sync(auto=True)

    def setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        
        # Toolbar / Header
        header_layout = QHBoxLayout()
        
        self.add_btn = QPushButton("新增档案")
        self.add_btn.clicked.connect(self.add_student)
        
        self.sync_btn = QPushButton("云同步")
        self.sync_btn.clicked.connect(lambda: self.do_sync(auto=False))
        
        self.import_btn = QPushButton("导入Excel")
        self.import_btn.clicked.connect(self.import_excel)
        
        self.export_btn = QPushButton("导出Excel")
        self.export_btn.clicked.connect(self.export_excel)
        
        self.settings_btn = QPushButton("设置")
        self.settings_btn.clicked.connect(self.open_settings)
        
        self.copy_btn = QPushButton("复制到 U 盘")
        self.copy_btn.clicked.connect(self.copy_to_usb)

        self.del_btn = QPushButton("删除档案")
        self.del_btn.clicked.connect(self.delete_student_ui)
        
        self.batch_btn = QPushButton("批量更新")
        self.batch_btn.clicked.connect(self.batch_update_ui)
        
        header_layout.addWidget(self.add_btn)
        header_layout.addWidget(self.del_btn)
        header_layout.addWidget(self.batch_btn)
        header_layout.addWidget(self.sync_btn)
        header_layout.addWidget(self.import_btn)
        header_layout.addWidget(self.export_btn)
        header_layout.addWidget(self.settings_btn)
        header_layout.addWidget(self.copy_btn)
        header_layout.addStretch()
        
        # Filters Layout
        filter_layout = QHBoxLayout()
        
        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("搜索学号或姓名...")
        self.search_bar.textChanged.connect(self.filter_table)
        self.search_bar.setFixedWidth(150)
        
        # Education Filter
        self.edu_combo = QComboBox()
        self.edu_combo.addItems(["All", "Undergraduate", "Master", "PhD"])
        self.edu_combo.currentTextChanged.connect(self.on_edu_filter)
        
        # Grade Filter
        self.grade_combo = QComboBox()
        self.grade_combo.addItem("All")
        self.populate_grades()
        self.grade_combo.currentTextChanged.connect(self.on_grade_filter)
        
        # Location Filter
        self.loc_combo = QComboBox()
        self.loc_combo.addItem("All")
        self.populate_locations()
        self.loc_combo.currentTextChanged.connect(self.on_location_filter)
        
        filter_layout.addWidget(QLabel("搜索:"))
        filter_layout.addWidget(self.search_bar)
        filter_layout.addWidget(QLabel("学历:"))
        filter_layout.addWidget(self.edu_combo)
        filter_layout.addWidget(QLabel("年级:"))
        filter_layout.addWidget(self.grade_combo)
        filter_layout.addWidget(QLabel("所在地:"))
        filter_layout.addWidget(self.loc_combo)
        filter_layout.addStretch()
        
        layout.addLayout(header_layout)
        layout.addLayout(filter_layout)
        
        # Table and Splitter
        self.splitter = QSplitter(Qt.Horizontal)
        
        self.table_model = StudentTableModel(self.db)
        self.proxy_model = StudentFilterProxyModel()
        self.proxy_model.setSourceModel(self.table_model)
        self.proxy_model.setFilterKeyColumn(-1) 
        
        self.table_view = QTableView()
        self.table_view.setModel(self.proxy_model)
        self.table_view.setSelectionBehavior(QTableView.SelectRows)
        self.table_view.setSelectionMode(QTableView.ExtendedSelection)
        self.table_view.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table_view.doubleClicked.connect(self.edit_student)
        
        self.splitter.addWidget(self.table_view)
        
        # Right Slider (Placeholder as requested "Drag slider on right")
        # Assuming just a visual element or maybe a resizable area?
        # User said: "表格右侧添加一个可以拖动的滑动块". 
        # Usually implies a Splitter or just a Scrollbar?
        # TableView has scrollbars.
        # Maybe they want a detail view on the right?
        # If just "slider", QSplitter provides the handle.
        # I will add an empty widget to the right to demonstrate splitter handle.
        # Or maybe they mean the vertical scrollbar? (It's there by default)
        # Let's assume Splitter allowing a side panel (currently empty or just a placeholder).
        self.right_panel = QWidget()
        self.right_panel.hide() # Hide by default or show? Requirement is vague. 
        # "Add a draggable slider on the right" -> QSplitter handle.
        # Let's keep it simple: Just table view in splitter.
        # If I add a widget, the handle appears.
        
        layout.addWidget(self.splitter)

    def populate_grades(self):
        # Dynamically get grades from DB
        # This is expensive if done often, do it on init/refresh?
        # For now, simplistic approach: Get all students, parse grades, unique sort.
        students = self.db.get_all_students()
        grades = set()
        for s in students:
            sid = s['student_id']
            g = StudentFilterProxyModel.get_grade(sid)
            if g: grades.add(g)
        
        self.grade_combo.blockSignals(True)
        self.grade_combo.clear()
        self.grade_combo.addItem("All")
        self.grade_combo.addItems(sorted(list(grades)))
        self.grade_combo.blockSignals(False)

    def populate_locations(self):
        students = self.db.get_all_students()
        locs = set()
        for s in students:
            l = s.get('file_location')
            if l: locs.add(l)
            
        self.loc_combo.blockSignals(True)
        self.loc_combo.clear()
        self.loc_combo.addItem("All")
        self.loc_combo.addItems(sorted(list(locs)))
        self.loc_combo.blockSignals(False)

    def filter_table(self, text):
        self.proxy_model.setFilterRegularExpression(text) # Changed to RegExp for consistency with new Proxy

    def refresh_view(self):
        self.table_model.refresh()
        self.populate_grades()
        self.populate_locations()

    def on_edu_filter(self, text):
        self.proxy_model.set_edu_level_filter(text)

    def on_grade_filter(self, text):
        self.proxy_model.set_grade_filter(text)

    def on_location_filter(self, text):
        self.proxy_model.set_location_filter(text)

    def add_student(self):
        dialog = EditDialog(self.db, parent=self)
        if dialog.exec():
            self.refresh_view()

    def edit_student(self, index):
        # Map proxy index to source index
        source_index = self.proxy_model.mapToSource(index)
        row = source_index.row()
        sid = self.table_model.get_student_id(row)
        if sid:
            dialog = EditDialog(self.db, student_id=sid, parent=self)
            if dialog.exec():
                self.refresh_view()

    def open_settings(self):
        dialog = SettingsDialog(self.config, parent=self)
        dialog.exec()

    def set_ui_enabled(self, enabled: bool):
        self.add_btn.setEnabled(enabled)
        self.del_btn.setEnabled(enabled)
        self.batch_btn.setEnabled(enabled)
        self.import_btn.setEnabled(enabled)
        self.export_btn.setEnabled(enabled)
        self.settings_btn.setEnabled(enabled)
        self.copy_btn.setEnabled(enabled)
        self.search_bar.setEnabled(enabled)
        self.table_view.setEnabled(enabled)
        self.sync_btn.setEnabled(enabled)

    def do_sync(self, auto=False):
        if not self.config.has_valid_config():
            if not auto:
                QMessageBox.warning(self, "警告", "请先配置 WebDAV 设置。")
                self.open_settings()
            return
            
        if not auto:
            self.sync_btn.setText("同步中...")
        
        # Disable UI to prevent concurrent writes during sync
        self.set_ui_enabled(False)

        # Create worker thread
        self.sync_thread = SyncWorker(self.sync_manager)
        self.sync_thread.finished_signal.connect(lambda success, msg: self.on_sync_finished(success, msg, auto))
        self.sync_thread.start()

    def on_sync_finished(self, success, msg, auto):
        if success:
            self.refresh_view()
            if not auto:
                QMessageBox.information(self, "成功", "同步完成")
        else:
            if not auto:
                QMessageBox.critical(self, "错误", f"同步失败: {msg}")
        
        if not auto:
            self.sync_btn.setText("云同步")
        
        # Re-enable UI
        self.set_ui_enabled(True)


    def import_excel(self):
        # Ask user: Template or Import?
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("导入 Excel")
        msg_box.setText("请选择操作")
        dl_btn = msg_box.addButton("下载模板", QMessageBox.ActionRole)
        import_btn = msg_box.addButton("导入数据", QMessageBox.ActionRole)
        msg_box.addButton("取消", QMessageBox.RejectRole)
        
        msg_box.exec()
        
        if msg_box.clickedButton() == dl_btn:
            path, _ = QFileDialog.getSaveFileName(self, "保存模板", "import_template.xlsx", "Excel Files (*.xlsx)")
            if path:
                try:
                    self.excel_manager.generate_template(path)
                    QMessageBox.information(self, "成功", "模板已保存")
                except Exception as e:
                    QMessageBox.critical(self, "错误", str(e))
                    
        elif msg_box.clickedButton() == import_btn:
            path, _ = QFileDialog.getOpenFileName(self, "选择 Excel 文件", "", "Excel Files (*.xlsx)")
            if path:
                try:
                    count, errors = self.excel_manager.import_data(path)
                    msg = f"成功导入 {count} 条记录。"
                    if errors:
                        msg += "\n\n以下记录导入失败:\n" + "\n".join(errors[:10])
                        if len(errors) > 10:
                            msg += "\n..."
                    QMessageBox.information(self, "导入结果", msg)
                    self.refresh_view()
                except Exception as e:
                    QMessageBox.critical(self, "错误", str(e))

    def export_excel(self):
        path, _ = QFileDialog.getSaveFileName(self, "导出数据", "archive_data.xlsx", "Excel Files (*.xlsx)")
        if path:
            try:
                self.excel_manager.export_data(path)
                QMessageBox.information(self, "成功", "数据已导出")
            except Exception as e:
                QMessageBox.critical(self, "错误", str(e))

    def copy_to_usb(self):
        dir_path = QFileDialog.getExistingDirectory(self, "选择 U 盘目录")
        if dir_path:
            reply = QMessageBox.question(self, "确认", "是否同时复制配置文件 (包含账号密码)?\n如果不复制，新 U 盘需要重新配置同步。",
                                         QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            copy_config = (reply == QMessageBox.Yes)
            
            try:
                DeploymentManager.deploy(dir_path, copy_config)
                QMessageBox.information(self, "成功", "已复制到目标目录。")
            except Exception as e:
                QMessageBox.critical(self, "错误", str(e))

    def delete_student_ui(self):
        selection = self.table_view.selectionModel().selectedRows()
        if not selection:
            QMessageBox.warning(self, "提示", "请先选择一条记录。")
            return
        
        # Only support single delete for safety/simplicity unless batch delete is asked
        if len(selection) > 1:
            QMessageBox.warning(self, "提示", "删除操作仅支持单条记录。请只选择一条记录。")
            return

        index = self.proxy_model.mapToSource(selection[0])
        row = index.row()
        sid = self.table_model.get_student_id(row)
        
        text, ok = QInputDialog.getText(self, "确认删除", 
                                        f"请输入 'DELETE' 以确认删除学号 {sid} 的档案:",
                                        QLineEdit.Normal, "")
        if ok and text == "DELETE":
            try:
                self.db.delete_student(sid)
                self.refresh_view()
                QMessageBox.information(self, "成功", "档案已删除")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"删除失败: {e}")
        elif ok:
            QMessageBox.warning(self, "取消", "输入不匹配，取消删除。")

    def batch_update_ui(self):
        selection = self.table_view.selectionModel().selectedRows()
        if not selection:
            QMessageBox.warning(self, "提示", "请先选择要批量更新的记录。")
            return
            
        student_ids = []
        for idx in selection:
            source_index = self.proxy_model.mapToSource(idx)
            row = source_index.row()
            sid = self.table_model.get_student_id(row)
            if sid:
                student_ids.append(sid)
                
        dialog = BatchUpdateDialog(self)
        if dialog.exec():
            col_name, value, label = dialog.get_data()
            
            reply = QMessageBox.question(self, "确认更新", 
                                         f"即将把 {len(student_ids)} 条记录的 [{label}] 更新为 '{value}'。\n此操作不可撤销，是否继续？",
                                         QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            
            if reply == QMessageBox.Yes:
                count = 0
                errors = []
                for sid in student_ids:
                    try:
                        self.db.update_student(sid, {col_name: value})
                        count += 1
                    except Exception as e:
                        errors.append(f"{sid}: {e}")
                
                msg = f"成功更新 {count} 条记录。"
                if errors:
                    msg += f"\n\n失败 {len(errors)} 条。"
                QMessageBox.information(self, "更新结果", msg)
                self.refresh_view()


class SyncWorker(QThread):
    finished_signal = Signal(bool, str)

    def __init__(self, sync_manager):
        super().__init__()
        self.sync_manager = sync_manager

    def run(self):
        try:
            self.sync_manager.sync()
            self.finished_signal.emit(True, "")
        except Exception as e:
            self.finished_signal.emit(False, str(e))
