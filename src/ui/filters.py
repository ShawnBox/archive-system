from PySide6.QtCore import QSortFilterProxyModel, Qt, Slot

class StudentFilterProxyModel(QSortFilterProxyModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.filter_edu_level = "All"
        self.filter_grade = "All"
        self.filter_location = "All"
        
        # We need to know which column index corresponds to student_id and file_location
        # Based on StudentTableModel headers:
        # 0: student_id
        # 1: name
        # 2: file_location
        # 3: update_time
        self.col_id = 0
        self.col_location = 2

    @staticmethod
    def get_education_level(student_id):
        if not student_id:
            return "Unknown"
        
        # Check logic:
        # > 6 digits: Undergraduate
        # == 6 digits: Graduate
        #    3rd digit (index 2) in '1'-'5' -> Master
        #    Else -> PhD
        
        if len(student_id) > 6:
            return "Undergraduate"
        elif len(student_id) == 6:
            try:
                char_3 = student_id[2]
                if '1' <= char_3 <= '5':
                    return "Master"
                else:
                    return "PhD"
            except IndexError:
                return "Unknown"
        else:
            return "Unknown"

    @staticmethod
    def get_grade(student_id):
        if not student_id:
            return ""
        
        # Logic:
        # Undergraduate (>6): 4th and 5th chars (indices 3, 4)
        # Graduate (==6): 1st and 2nd chars (indices 0, 1)
        
        try:
            if len(student_id) > 6:
                # Example: 2023001 (length 7) -> indices 3,4 are '3','0'? 
                # Wait, usually ID is Year + Sequence?
                # User said: "Undergraduate 4th and 5th".
                # Index 3 and 4.
                return student_id[3:5]
            elif len(student_id) == 6:
                # Indices 0 and 1
                return student_id[0:2]
        except IndexError:
            pass
        return ""

    def set_edu_level_filter(self, level):
        self.filter_edu_level = level
        self.invalidateFilter()

    def set_grade_filter(self, grade):
        self.filter_grade = grade
        self.invalidateFilter()

    def set_location_filter(self, location):
        self.filter_location = location
        self.invalidateFilter()

    def filterAcceptsRow(self, source_row, source_parent):
        # Get data from source model
        # We need student_id and file_location
        model = self.sourceModel()
        
        index_id = model.index(source_row, self.col_id, source_parent)
        student_id = model.data(index_id, Qt.DisplayRole)
        
        index_loc = model.index(source_row, self.col_location, source_parent)
        location = model.data(index_loc, Qt.DisplayRole)
        
        # 1. Check Global Search (handled by base class 'filterRegExp' or we implement it manually?)
        # MainWindow used 'setFilterFixedString', which sets the RegExp on the filterKeyColumn.
        # But wait, QSortFilterProxyModel uses setFilterRegExp/FixedString combined with filterKeyColumn.
        # If we override filterAcceptsRow, we must also check the base implementation OR reimplement the text search.
        # It's cleaner to reimplement the text search logic here to combine it AND logic.
        
        search_text = self.filterRegularExpression().pattern()
        if search_text:
            # Check if any column matches
            # Or just check name/id as per requirement
            # MainWindow previously filtered ALL columns (-1).
            # We can replicate simple string check
            row_match = False
            for col in range(model.columnCount()):
                d = model.data(model.index(source_row, col, source_parent), Qt.DisplayRole)
                if search_text.lower() in str(d).lower():
                    row_match = True
                    break
            if not row_match:
                return False

        # 2. Check Education Level
        if self.filter_edu_level != "All":
            level = self.get_education_level(student_id)
            if self.filter_edu_level == "Undergraduate" and level != "Undergraduate":
                return False
            if self.filter_edu_level == "Master" and level != "Master":
                return False
            if self.filter_edu_level == "PhD" and level != "PhD":
                return False
            if self.filter_edu_level == "Graduate" and level not in ("Master", "PhD"):
                # Just in case "Graduate" is used as a category, though user asked for split
                return False

        # 3. Check Grade
        if self.filter_grade != "All":
            g = self.get_grade(student_id)
            if g != self.filter_grade:
                return False

        # 4. Check Location
        if self.filter_location != "All":
            if location != self.filter_location:
                return False
                
        return True
