from PySide6.QtWidgets import QApplication

from main_window import MainWindow
from theme import apply_theme

def main():
    app = QApplication([])
    apply_theme(app)

    # Taskbar groups the app under its own icon instead of python.exe's
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("M3u8Downloader")
    except (AttributeError, OSError):
        pass

    window = MainWindow()
    window.show()

    app.exec()

if __name__ == "__main__":
    main()
