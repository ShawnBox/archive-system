import os
import subprocess
import sys

def build():
    # clean dist and build folders
    if os.path.exists('dist'):
        import shutil
        shutil.rmtree('dist')
    if os.path.exists('build'):
        import shutil
        shutil.rmtree('build')
    
    # PyInstaller command
    # --noconsole: Don't show terminal window
    # --onefile: Bundle everything into a single exe
    # --name: Name of the output file
    # src/main.py: Entry point
    
    # We might need to add hidden imports if some are missed, but usually PySide6 is detected.
    # webdavclient3 might need hidden import if it uses dynamic loading, but usually it's fine.
    
    cmd = [
        "pyinstaller",
        "--noconsole",
        "--onefile",
        "--name", "ArchiveManager",
        "run.py"
    ]
    
    print(f"Running: {' '.join(cmd)}")
    
    try:
        subprocess.check_call(cmd)
        print("Build successful! Executable is in 'dist' folder.")
    except subprocess.CalledProcessError as e:
        print("Build failed.")
        sys.exit(1)

if __name__ == "__main__":
    build()
