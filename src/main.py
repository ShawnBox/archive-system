import sys
import os
from PySide6.QtWidgets import QApplication

# Ensure project root is in path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.ui.main_window import MainWindow

def main():
    app = QApplication(sys.argv)
    
    # Optional: Apply Stylesheet for Modern UI
    app.setStyle("Fusion")
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
