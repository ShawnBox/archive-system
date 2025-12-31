import datetime
from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex
from src.core.database import DatabaseManager

class StudentTableModel(QAbstractTableModel):
    def __init__(self, db_manager: DatabaseManager):
        super().__init__()
        self.db = db_manager
        self._data = []
        self._headers = [
            ("student_id", "学号"),
            ("name", "姓名"),
            ("file_location", "档案所在地"),
            ("update_time", "更新时间")
        ]
        self.refresh()

    def refresh(self):
        self.beginResetModel()
        self._data = self.db.get_all_students()
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return len(self._data)

    def columnCount(self, parent=QModelIndex()):
        return len(self._headers)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        
        if role == Qt.TextAlignmentRole:
            return Qt.AlignCenter
        
        if role == Qt.DisplayRole:
            row = index.row()
            col = index.column()
            field_name = self._headers[col][0]
            record = self._data[row]
            
            if field_name == "update_time":
                # Get max of all 3 timestamps
                t1 = record.get("file_update_time", 0) or 0
                t2 = record.get("location_update_time", 0) or 0
                t3 = record.get("mail_update_time", 0) or 0
                max_ts = max(t1, t2, t3)
                if max_ts > 0:
                    return datetime.datetime.fromtimestamp(max_ts).strftime('%Y-%m-%d %H:%M')
                return ""
            
            return str(record.get(field_name, ""))
        
        return None

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self._headers[section][1]
        return None
        
    def get_student_id(self, row):
        if 0 <= row < len(self._data):
            return self._data[row].get('student_id')
        return None
