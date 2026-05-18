import base64
import config
from PIL import Image
import io
import requests
import google.auth
from google.auth.transport.requests import Request
from storage_service import StorageService



class VirtualTryOnService:
    storage_service = StorageService(
        bucket_name=config.BUCKET_NAME,
        target_sa=config.TARGET_SA
    )

    def __init__(self, project_id: str):
        self.endpoint = (
            f"https://us-central1-aiplatform.googleapis.com/v1/"
            f"projects/{project_id}/locations/us-central1/"
            f"publishers/google/models/virtual-try-on-preview-08-04:predict"
        )

    def generate(self, person_gcs_uri: str, garment_gcs_uri: str) -> str:
        """
        Calls Vertex AI Virtual Try-On.
        Returns output image GCS URI.
        """

        credentials, _ = google.auth.default(
            scopes=[config.TARGET_SCOPE]
        )
        credentials.refresh(Request())

        headers = {
            "Authorization": f"Bearer {credentials.token}",
            "Content-Type": "application/json",
        }

        payload = {
            "instances": [
                {
                    "personImage": {
                        "image": {
                            "gcsUri": person_gcs_uri
                        }

                    },
                    "productImages": [
                        {
                            "image": {
                                "gcsUri": garment_gcs_uri
                            }
                        }
                    ]
                }
            ]
        }

        response = requests.post(
            self.endpoint,
            headers=headers,
            json=payload,
            timeout=120
        )

        # Helpful debug if something fails
        if response.status_code != 200:
            print("Vertex error:", response.text)

        response.raise_for_status()

        # ✅ Correct response parsing
        prediction = response.json()["predictions"][0]

        image_base64 = prediction["bytesBase64Encoded"]
        image_bytes = base64.b64decode(image_base64)

        # ✅ Use injected storage service (NO circular import)
        output_path = self.storage_service.upload_bytes(image_bytes, "output")

        return f"gs://{config.BUCKET_NAME}/{output_path}"



    def generate_dummy_image(self) -> bytes:
        img = Image.new("RGB", (512, 512), color=(200, 200, 200))
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()



