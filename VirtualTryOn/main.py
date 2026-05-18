from fastapi import FastAPI, UploadFile, File
from storage_service import StorageService
from virtual_tryon_service import VirtualTryOnService
import config
app = FastAPI()

storage_service = StorageService(
    bucket_name=config.BUCKET_NAME,
    target_sa=config.TARGET_SA
)
tryon_service = VirtualTryOnService(config.PROJECT_ID)

@app.post("/virtual-try-on")
async def virtual_tryon(
    person_image: UploadFile = File(...),
    garment_image: UploadFile = File(...)
):
    # NO NEED to seek here anymore (safe but optional)

    # 1️⃣ Upload images to GCS
    person_path = storage_service.upload_file(person_image.file, "input")
    garment_path = storage_service.upload_file(garment_image.file, "input")

    # 2️⃣ Convert to GCS URIs
    person_gcs_uri = f"gs://{config.BUCKET_NAME}/{person_path}"
    garment_gcs_uri = f"gs://{config.BUCKET_NAME}/{garment_path}"

    # 3️⃣ Call Vertex AI
    output_gcs_uri = tryon_service.generate(
        person_gcs_uri,
        garment_gcs_uri
    )

    # 4️⃣ Signed URL
    signed_url = storage_service.generate_signed_url_from_gcs_uri(
        output_gcs_uri,
        expiry_minutes=15
    )

    return {
        "result_url": signed_url
    }


@app.post("/virtual-try-on-test")
async def virtual_tryon_test(
    person_image: UploadFile = File(...),
    garment_image: UploadFile = File(...)
):
    # Upload inputs (tests Cloud Storage write)
    person_path = storage_service.upload_file(person_image.file, "input")
    garment_path = storage_service.upload_file(garment_image.file, "input")

    # Generate dummy output (NO Vertex AI)
    output_bytes = tryon_service.generate_dummy_image()

    # Upload output
    result_path = storage_service.upload_bytes(output_bytes, "output")

    # Generate signed URL
    signed_url = storage_service.generate_signed_url(
        result_path,
        expiry_minutes=15
    )

    return {
        "message": "Mock try-on success",
        "result_url": signed_url
    }

@app.get("/api_test")
async def api_test():
    print("success")
    print("test debug")
    return {
        "message": "Mock try-on success",
        "result_url": "success"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8001,
        reload=True
    )

    # uvicorn main:app --port 8001
    #  uvicorn main:app --reload --port 8001