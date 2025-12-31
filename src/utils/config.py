import configparser
import os
import json
import base64
from typing import Dict
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

class ConfigManager:
    def __init__(self, config_path: str = "config.ini", key_file: str = "secret.key"):
        self.config_path = config_path
        self.key_file = key_file
        self.config = configparser.ConfigParser()
        self._load_key()
        self._load_config()

    def _load_key(self):
        """Load or generate a key for encryption."""
        if os.path.exists(self.key_file):
            with open(self.key_file, "rb") as f:
                self.key = f.read()
        else:
            # Generate a key (In a real portable app, we might want to derive this from a fixed salt + user pwd 
            # if we had a login, but since we don't, we store a key. 
            # Storing the key next to the config is weak security but obfuscates it from plain view.)
            self.key = Fernet.generate_key()
            with open(self.key_file, "wb") as f:
                f.write(self.key)
        self.fernet = Fernet(self.key)

    def _load_config(self):
        if os.path.exists(self.config_path):
            self.config.read(self.config_path)

    def save_config(self):
        with open(self.config_path, "w") as f:
            self.config.write(f)

    def set_webdav_config(self, url, username, password):
        if not self.config.has_section("WEBDAV"):
            self.config.add_section("WEBDAV")
        
        self.config.set("WEBDAV", "url", url)
        self.config.set("WEBDAV", "username", username)
        # Encrypt password
        encrypted_pwd = self.fernet.encrypt(password.encode()).decode()
        self.config.set("WEBDAV", "password", encrypted_pwd)
        self.save_config()

    def get_webdav_config(self) -> Dict[str, str]:
        if not self.config.has_section("WEBDAV"):
            return {}
        
        url = self.config.get("WEBDAV", "url", fallback="")
        username = self.config.get("WEBDAV", "username", fallback="")
        encrypted_pwd = self.config.get("WEBDAV", "password", fallback="")
        
        password = ""
        if encrypted_pwd:
            try:
                password = self.fernet.decrypt(encrypted_pwd.encode()).decode()
            except Exception:
                pass
        
        return {
            "webdav_hostname": url,
            "webdav_login": username,
            "webdav_password": password
        }

    def has_valid_config(self) -> bool:
        conf = self.get_webdav_config()
        return all([conf.get("webdav_hostname"), conf.get("webdav_login"), conf.get("webdav_password")])
