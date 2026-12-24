import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.import_batch import ImportBatchCreateResponse, ImportBatchResponse
from app.services.sales_nav_import import (
    create_import_batch,
    get_import_batch,
    list_import_batches,
)
from app.worker.tasks import process_sales_nav_import_task

router = APIRouter()


@router.get("/imports/sales-nav", response_model=list[ImportBatchResponse])
def list_sales_nav_imports(db: Session = Depends(get_db)) -> list[ImportBatchResponse]:
    batches = list_import_batches(db)
    return [ImportBatchResponse.model_validate(item) for item in batches]


@router.get("/imports/sales-nav/{batch_id}", response_model=ImportBatchResponse)
def get_sales_nav_import(batch_id: uuid.UUID, db: Session = Depends(get_db)) -> ImportBatchResponse:
    batch = get_import_batch(db, batch_id)
    if batch is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Import batch not found")
    return ImportBatchResponse.model_validate(batch)


@router.post(
    "/imports/sales-nav",
    response_model=ImportBatchCreateResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def upload_sales_nav_csv(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> ImportBatchCreateResponse:
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Upload a .csv file exported from Sales Navigator",
        )

    content = await file.read()
    if not content.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="CSV file is empty")

    try:
        batch, created = create_import_batch(db, filename=file.filename, content=content)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    process_sales_nav_import_task.delay(str(batch.id))

    return ImportBatchCreateResponse(
        batch=ImportBatchResponse.model_validate(batch),
        message=f"Import queued ({created} new leads)",
    )
