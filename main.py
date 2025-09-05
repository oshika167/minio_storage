
import os
import uuid
import io
from datetime import datetime, timedelta

from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
from fastapi.security import OAuth2PasswordRequestForm
from minio import Minio

from auth import (
    authenticate_user,
    create_access_token,
    get_current_user
)

# 明确配置FastAPI应用，确保文档接口可用
app = FastAPI(
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)
bucket_name = "images"

class MinioUploader:
    def __init__(self, bucket_name):
        self.client = Minio(
            endpoint="minio:9000",
            access_key="minioadmin",
            secret_key="minioadmin123",
            secure=False
        )
        self.bucket_name = bucket_name

        self._create_bucket(self.bucket_name)

    def _create_bucket(self, bucket_name):
        if self.client.bucket_exists(bucket_name):
            print(f"{bucket_name} exists")
        else:
            print(f"{bucket_name} does not exist")
            print('create bucket ...')
            self.client.make_bucket(bucket_name)

    def create_name(self, filename):
        today_dir = datetime.now().strftime("%Y-%m-%d")
        extension = filename.split(".")[-1]
        newname = f"{uuid.uuid4()}.{extension}"
        object_name = f"{today_dir}/{newname}"

        return object_name


    def give(self, object_name, content):
        self.client.put_object(
            self.bucket_name,
            object_name,
            io.BytesIO(content),
            len(content),
            content_type="image/jpg",
        )

    def delete(self, object_name):
        self.client.remove_object(
            self.bucket_name,object_name
        )

    def list(self):
        # 添加recursive=True参数来递归列出所有对象，包括目录下的文件
        objects = self.client.list_objects(self.bucket_name, recursive=True)
        return [obj.object_name for obj in objects]


    def get(self, object_name):
        response = self.client.get_object(self.bucket_name,object_name)
        filepath = os.path.join("download",object_name)
        data = response.read()
        with open(filepath, "wb") as f:
            f.write(data)


uploader = MinioUploader(bucket_name)


@app.post("/token")
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = authenticate_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    access_token_expires = timedelta(minutes=30)
    token = create_access_token({"sub": user["username"]}, expires_delta=access_token_expires)
    return {"access_token": token, "token_type": "bearer"}

@app.post("/images")
async def upload(file: UploadFile = File(...), current_user: str = Depends(get_current_user)):

    content = await file.read()
    filename = uploader.create_name(file.filename)
    uploader.give(filename, content)
    return {"code":"200","data":filename,"msg":"上传成功"}

@app.get("/images/{object_name}")
async def download(object_name:str):
    uploader.get(object_name)
    return {"code":"200","data":object_name,"msg":"下载成功"}

@app.delete("/images/{object_name}")
async def delete(object_name: str, current_user: str = Depends(get_current_user)):
    
    uploader.delete(object_name)
    return {"code":"200","data":object_name, "msg": "删除成功"}

@app.get("/images")
async def lists():
    object_name= uploader.list()
    return {"code":"200","data":object_name,"msg":"列出成功"}

# 添加一个不需要鉴权的路由，用于快速测试API是否正常工作
@app.get("/api-info")
async def api_info():
    """获取API信息，不需要鉴权"""
    return {
        "status": "running",
        "version": "1.0",
        "docs_url": "/docs",
        "auth_required_routes": ["/images (POST)", "/images/{object_name} (DELETE)"]
    }


@app.get("/ping")
async def ping():
    return "pong"