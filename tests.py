import unittest
import os
import shutil
import time
from src.core.database import DatabaseManager
from src.core.sync import SyncManager
from src.utils.config import ConfigManager

class TestArchiveSystem(unittest.TestCase):
    def setUp(self):
        self.test_db = "test_data.db"
        self.test_cloud_db = "test_cloud_data.db"
        self.db_manager = DatabaseManager(self.test_db)
        
    def tearDown(self):
        if os.path.exists(self.test_db):
            os.remove(self.test_db)
        if os.path.exists(self.test_cloud_db):
            os.remove(self.test_cloud_db)

    def test_database_crud(self):
        # Insert
        data = {
            "student_id": "2023001",
            "name": "Test Student",
            "member_file": True
        }
        self.db_manager.add_student(data)
        
        # Retrieve
        s = self.db_manager.get_student("2023001")
        self.assertIsNotNone(s)
        self.assertEqual(s['name'], "Test Student")
        self.assertEqual(s['member_file'], 1)
        self.assertGreater(s['file_update_time'], 0)
        
        # Update
        time.sleep(1) # Ensure timestamp changes
        old_time = s['file_update_time']
        
        update_data = {"name": "Updated Name"}
        self.db_manager.update_student("2023001", update_data)
        
        s_new = self.db_manager.get_student("2023001")
        self.assertEqual(s_new['name'], "Updated Name")
        self.assertGreater(s_new['file_update_time'], old_time)
        
        # Check that unrelated timestamps didn't change
        # (Initially they are all set to creation time, updating name shouldn't update location time)
        # Note: add_student initializes all to NOW.
        # But wait, update_student only updates specific timestamps.
        # Ideally, location_update_time should remain same.
        self.assertEqual(s['location_update_time'], s_new['location_update_time'])

    def test_sync_merge_logic(self):
        # Create Local DB
        self.db_manager.add_student({"student_id": "S1", "name": "Local", "file_location": "Loc1"})
        
        # Create "Cloud" DB manually
        cloud_db = DatabaseManager(self.test_cloud_db)
        # Cloud has S1 but with newer Location
        # Timestamps:
        time.sleep(1)
        cloud_db.add_student({"student_id": "S1", "name": "Cloud", "file_location": "Loc2"})
        
        # Cloud also has S2
        cloud_db.add_student({"student_id": "S2", "name": "CloudOnly"})
        
        # Mock SyncManager just for merge logic
        sync_mgr = SyncManager(self.db_manager, ConfigManager("dummy.ini", "dummy.key"))
        sync_mgr._merge_databases(self.test_cloud_db)
        
        # Verify S2 added locally
        s2 = self.db_manager.get_student("S2")
        self.assertIsNotNone(s2)
        
        # Verify S1 merged
        # Cloud was created later, so all timestamps are newer. 
        # So Local should take Cloud values.
        s1 = self.db_manager.get_student("S1")
        self.assertEqual(s1['name'], "Cloud") 
        self.assertEqual(s1['file_location'], "Loc2")
        
        # Test Granular Merge
        # Reset
        os.remove(self.test_db)
        self.db_manager = DatabaseManager(self.test_db)
        self.db_manager.add_student({"student_id": "S3", "name": "OldName", "file_location": "OldLoc"})
        
        time.sleep(1)
        # Update only file info locally
        self.db_manager.update_student("S3", {"name": "NewLocalName"}) 
        # file_update_time increases.
        
        # Prepare Cloud DB: has old Name (older time) but new Location (newer time)
        # To simulate this, we need to manipulate timestamps manually or be clever.
        # Let's use raw_update to set specific states.
        
        os.remove(self.test_cloud_db)
        cloud_db = DatabaseManager(self.test_cloud_db)
        cloud_db.add_student({"student_id": "S3", "name": "OldName", "file_location": "OldLoc"})
        
        # Cloud gets updated location
        time.sleep(1)
        cloud_db.update_student("S3", {"file_location": "NewCloudLoc"})
        
        # Local has updated Name (done above, check timestamp)
        local_s3 = self.db_manager.get_student("S3")
        cloud_s3 = cloud_db.get_student("S3")
        
        # Ensure Local File Time > Cloud File Time
        # Ensure Cloud Loc Time > Local Loc Time
        
        # Wait, I created Cloud DB *after* Local update? No.
        # Let's trace:
        # 1. Local Insert S3.
        # 2. Sleep.
        # 3. Local Update S3 Name. (Local File Time = T2)
        # 4. Cloud Insert S3. (Cloud File Time = T3) -> This makes Cloud Newer!
        
        # I need to force timestamps to test the logic correctly without waiting.
        # Or just use raw sql to set timestamps.
        
        t_base = 1000
        t_old = 1000
        t_new = 2000
        
        self.db_manager.raw_update("S3", {
            "name": "LocalName",
            "file_location": "LocalLoc",
            "file_update_time": t_new,
            "location_update_time": t_old
        })
        
        cloud_db.raw_update("S3", {
            "name": "CloudName",
            "file_location": "CloudLoc",
            "file_update_time": t_old,
            "location_update_time": t_new
        })
        
        sync_mgr._merge_databases(self.test_cloud_db)
        
        s3_merged = self.db_manager.get_student("S3")
        
        # Name should be Local (Newer file time)
        self.assertEqual(s3_merged['name'], "LocalName")
        
        # Location should be Cloud (Newer loc time)
        self.assertEqual(s3_merged['file_location'], "CloudLoc")
        
        if os.path.exists("dummy.ini"): os.remove("dummy.ini")
        if os.path.exists("dummy.key"): os.remove("dummy.key")

if __name__ == '__main__':
    unittest.main()
