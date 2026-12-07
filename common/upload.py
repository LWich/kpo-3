from fastapi import HTTPException, UploadFile

from common.contracts import MAX_UPLOAD


async def read_upload(file: UploadFile) -> bytes:
    data = await file.read(MAX_UPLOAD + 1)
    if len(data) > MAX_UPLOAD:
        raise HTTPException(413, "Максимальный размер файла — 5 МиБ")
    return data
