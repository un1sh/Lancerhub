from fastapi import HTTPException, APIRouter
from pydantic import BaseModel
import cloudinary
import cloudinary.utils
import time
import os
from dotenv import load_dotenv


load_dotenv()

cloudinary.config(
    cloud_name=os.getenv("CLOUDINARY_CLOUD_NAME"),
    api_key=os.getenv("CLOUDINARY_API_KEY"),
    api_secret=os.getenv("CLOUDINARY_API_SECRET"),
    secure=True,
)

router = APIRouter()

class SignatureRequest(BaseModel):
    folder: str

@router.post("/file/secure-upload")
async def secure_upload(request: SignatureRequest):
    try:
        timestamp = int(time.time())
        signature = cloudinary.utils.api_sign_request(
            {"timestamp": timestamp, "folder": request.folder},
            os.getenv("CLOUDINARY_API_SECRET")
        )
        return {"timestamp": timestamp, "signature": signature}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
