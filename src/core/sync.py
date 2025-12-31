import os
import shutil
import requests
from requests.auth import HTTPBasicAuth
from src.core.database import DatabaseManager
from src.utils.config import ConfigManager
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SyncManager:
    def __init__(self, db_manager: DatabaseManager, config_manager: ConfigManager):
        self.db = db_manager
        self.config = config_manager
        self.remote_dir = "ArchiveData"
        self.cloud_db_name = "archive_data.db"
        self.temp_cloud_db_path = "cloud_temp.db"

    def get_auth(self):
        conf = self.config.get_webdav_config()
        if not conf:
            return None, None, None
        
        url = conf.get("webdav_hostname", "").rstrip('/')
        user = conf.get("webdav_login", "")
        pwd = conf.get("webdav_password", "")
        return url, user, pwd

    def is_online(self):
        url, user, pwd = self.get_auth()
        if not url:
            return False
        try:
            # Check root
            requests.request('PROPFIND', url + '/', auth=HTTPBasicAuth(user, pwd), timeout=5)
            return True
        except Exception as e:
            logger.error(f"Connection check failed: {e}")
            return False

    def sync(self):
        """
        Executes the smart sync logic using direct Requests for robustness.
        """
        base_url, user, pwd = self.get_auth()
        if not base_url:
            raise Exception("WebDAV configuration missing.")
        
        auth = HTTPBasicAuth(user, pwd)
        
        # 0. Ensure Remote Directory Exists
        # Check if dir exists
        remote_dir_url = f"{base_url}/{self.remote_dir}/"
        resp = requests.request('PROPFIND', remote_dir_url, auth=auth, headers={'Depth': '0'})
        
        if resp.status_code == 404:
            # Create it
            resp_mk = requests.request('MKCOL', remote_dir_url, auth=auth)
            if resp_mk.status_code not in [201, 200, 405]: # 405 = Method Not Allowed (likely exists)
                raise Exception(f"Failed to create remote directory: {resp_mk.status_code} {resp_mk.text}")
        elif resp.status_code >= 400:
             raise Exception(f"Failed to check remote directory: {resp.status_code} {resp.text}")

        # 1. Download cloud DB
        remote_file_url = f"{base_url}/{self.remote_dir}/{self.cloud_db_name}"
        has_cloud_db = False
        
        # Check existence/Download
        resp_get = requests.get(remote_file_url, auth=auth)
        if resp_get.status_code == 200:
            with open(self.temp_cloud_db_path, 'wb') as f:
                f.write(resp_get.content)
            has_cloud_db = True
        elif resp_get.status_code == 404:
            has_cloud_db = False
        else:
            raise Exception(f"Failed to download cloud DB: {resp_get.status_code}")

        if has_cloud_db:
            # 2. Merge
            try:
                self._merge_databases(self.temp_cloud_db_path)
            except Exception as e:
                # Cleanup and re-raise
                if os.path.exists(self.temp_cloud_db_path):
                    os.remove(self.temp_cloud_db_path)
                raise e
            
            # Remove temp file
            if os.path.exists(self.temp_cloud_db_path):
                os.remove(self.temp_cloud_db_path)
        
        # 3. Upload merged DB (Local is now the master)
        with open(self.db.db_path, 'rb') as f:
            data = f.read()
            
        resp_put = requests.put(remote_file_url, data=data, auth=auth)
        if resp_put.status_code not in [200, 201, 204]:
            raise Exception(f"Failed to upload merged DB: {resp_put.status_code} {resp_put.text}")

    def _merge_databases(self, cloud_db_path: str):
        """
        Merges cloud DB into local DB based on timestamps.
        """
        cloud_db = DatabaseManager(cloud_db_path)
        
        local_students = {s['student_id']: s for s in self.db.get_all_students()}
        cloud_students = {s['student_id']: s for s in cloud_db.get_all_students()}
        
        all_ids = set(local_students.keys()) | set(cloud_students.keys())
        
        field_groups = {
            'file': [
                'name', 'member_file', 'high_school_file', 'party_file',
                'b_register', 'b_grade', 'b_graduate', 'b_diploma',
                'm_reality', 'm_admission', 'm_register', 'm_grade', 'm_application', 'm_graduate', 'm_diploma',
                'd_letter', 'd_sign', 'd_reality', 'd_admission', 'd_register', 'd_grade', 'd_application', 'd_graduate', 'd_diploma',
                'notes'
            ],
            'location': ['file_location'],
            'mail': ['mail_name', 'mail_address', 'mail_recipient', 'mail_phone']
        }
        
        for sid in all_ids:
            local_rec = local_students.get(sid)
            cloud_rec = cloud_students.get(sid)
            
            if local_rec and not cloud_rec:
                # Exists locally only: Keep it (will be uploaded)
                continue
            
            if not local_rec and cloud_rec:
                # Exists in cloud only: Insert locally
                self.db.raw_insert(cloud_rec)
                continue
            
            # Both exist: Compare timestamps
            # We update the LOCAL record to match the newer data. 
            # (If local is newer, we do nothing, it will be uploaded later)
            
            updates = {}
            
            # Check File Update Time
            l_time = local_rec.get('file_update_time', 0) or 0
            c_time = cloud_rec.get('file_update_time', 0) or 0
            
            if c_time > l_time:
                for f in field_groups['file']:
                    updates[f] = cloud_rec.get(f)
                updates['file_update_time'] = c_time
            
            # Check Location Update Time
            l_loc_time = local_rec.get('location_update_time', 0) or 0
            c_loc_time = cloud_rec.get('location_update_time', 0) or 0
            
            if c_loc_time > l_loc_time:
                for f in field_groups['location']:
                    updates[f] = cloud_rec.get(f)
                updates['location_update_time'] = c_loc_time

            # Check Mail Update Time
            l_mail_time = local_rec.get('mail_update_time', 0) or 0
            c_mail_time = cloud_rec.get('mail_update_time', 0) or 0
            
            if c_mail_time > l_mail_time:
                for f in field_groups['mail']:
                    updates[f] = cloud_rec.get(f)
                updates['mail_update_time'] = c_mail_time
            
            if updates:
                self.db.raw_update(sid, updates)
