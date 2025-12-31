import os
import shutil
import sys

class DeploymentManager:
    @staticmethod
    def deploy(target_dir: str, copy_config: bool = False):
        if not os.path.isdir(target_dir):
            raise ValueError("Target is not a directory.")
            
        # 1. Copy Executable
        # In development (Python script), we copy the src folder? 
        # Or if frozen with PyInstaller, we copy the exe.
        # Logic: If frozen, copy executable. If not, maybe copy the whole folder?
        # The requirement says "Copy current running .exe".
        
        current_exe = sys.executable
        
        # Check if running as script or frozen
        is_frozen = getattr(sys, 'frozen', False)
        
        if is_frozen:
            # Copy the EXE file
            shutil.copy2(current_exe, target_dir)
        else:
            # We are in dev mode. 
            # Ideally we shouldn't be here in the final product. 
            # But to simulate, we might create a batch file or just warn.
            # Let's assume we copy the current script folder structure for now
            # or raise an error saying "Only available in compiled version".
            # Requirement says "Lightweight ... based on Python ... PyInstaller".
            # So I will assume this code runs in the frozen environment.
            # However, for testing let's just copy the DB.
            pass
            
        # 2. Copy Database
        db_path = "data.db"
        if os.path.exists(db_path):
            shutil.copy2(db_path, target_dir)
            
        # 3. Copy Config (Optional)
        if copy_config:
            config_path = "config.ini"
            key_path = "secret.key"
            if os.path.exists(config_path):
                shutil.copy2(config_path, target_dir)
            if os.path.exists(key_path):
                shutil.copy2(key_path, target_dir)
