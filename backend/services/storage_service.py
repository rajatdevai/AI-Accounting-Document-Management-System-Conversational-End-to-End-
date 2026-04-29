import os
import shutil
from typing import Optional

class StorageService:
    def __init__(self):
        self.upload_dir = "uploads"
        # Create local uploads folder if it doesn't exist
        if not os.path.exists(self.upload_dir):
            os.makedirs(self.upload_dir)

    async def upload_file(self, file_content: bytes, filename: str, content_type: str) -> str:
        """Saves a file to the local ./uploads directory."""
        file_path = os.path.join(self.upload_dir, filename)
        with open(file_path, "wb") as f:
            f.write(file_content)
        return file_path

    def get_presigned_url(self, object_key: str) -> str:
        """Returns the local file path (mocking the s3 url)."""
        # In a real app, this would be a static file URL serving from /uploads
        return object_key
