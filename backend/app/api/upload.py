from fastapi import APIRouter, File, UploadFile

from app.rag.ingestion.pipeline import run_ingestion_pipeline


router = APIRouter()


@router.post("")
async def upload_document(file: UploadFile = File(...)) -> dict[str, str]:
    # TODO: Validate file type/size and add antivirus scanning.
    # TODO: Persist upload metadata to storage/database.
    await run_ingestion_pipeline(file=file)
    return {"message": "Upload received and queued for ingestion."}
