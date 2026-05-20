from fastapi import APIRouter, File, UploadFile


router = APIRouter()


@router.post("")
async def upload_document(file: UploadFile = File(...)) -> dict[str, str]:
    # TODO: Validate file type/size and add antivirus scanning.
    # TODO: Persist upload metadata to storage/database.
    # Keep ingestion imports out of app startup; parsing/OCR work belongs in the
    # request path or a background worker, not before uvicorn binds Render's port.
    from app.rag.ingestion.pipeline import run_ingestion_pipeline

    await run_ingestion_pipeline(file=file)
    return {"message": "Upload received and queued for ingestion."}
