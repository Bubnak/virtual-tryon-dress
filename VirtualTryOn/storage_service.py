

import uuid
from datetime import timedelta
import google.auth
from google.auth import impersonated_credentials
from google.cloud import storage
import config


class StorageService:
    def __init__(self, bucket_name: str, target_sa: str):
        source_credentials, project = google.auth.default()

        target_credentials = impersonated_credentials.Credentials(
            source_credentials=source_credentials,
            target_principal=target_sa,
            target_scopes=[config.TARGET_SCOPE],
            lifetime=3600,
        )

        self.client = storage.Client(
            credentials=target_credentials,
            project=project
        )
        self.bucket = self.client.bucket(bucket_name)


    def upload_file(self, file_obj, prefix: str) -> str:
        path = f"{prefix}/{uuid.uuid4()}.png"
        blob = self.bucket.blob(path)

        # 🔑 ALWAYS rewind before upload
        file_obj.seek(0)

        blob.upload_from_file(
            file_obj,
            content_type="image/png"
        )

        return path

    def download_bytes(self, path: str) -> bytes:
        return self.bucket.blob(path).download_as_bytes()

    def upload_bytes(self, data: bytes, prefix: str) -> str:
        path = f"{prefix}/{uuid.uuid4()}.png"
        blob = self.bucket.blob(path)
        blob.upload_from_string(data, content_type="image/png")
        return path

    def generate_signed_url(self, path: str, expiry_minutes: int = 15) -> str:
        blob = self.bucket.blob(path)
        return blob.generate_signed_url(
            version="v4",
            expiration=timedelta(minutes=expiry_minutes),
            method="GET",
        )

    def generate_signed_url_from_gcs_uri(
            self,
            gcs_uri: str,
            expiry_minutes: int = 15
    ) -> str:
        path = gcs_uri.replace(f"gs://{self.bucket.name}/", "")
        return self.generate_signed_url(path, expiry_minutes)















