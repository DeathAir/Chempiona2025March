import os
from datetime import datetime, timedelta

import hashlib

from fastapi import UploadFile, HTTPException
from jose import jwt
from passlib.context import CryptContext


# ⚙️ НАСТРОЙКИ
SECRET_KEY = "123456"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Проверить пароль"""
    return hash_password(plain_password) == password_hash

def hash_password(password: str) -> str:
    """Хешировать пароль (SHA256)"""
    return hashlib.sha256(password.encode()).hexdigest()

# 🎫 СОЗДАНИЕ ТОКЕНА
def create_token(email: str):
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {"sub": email, "exp": expire}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

# 🔍 ПРОВЕРКА ТОКЕНА
def decode_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except:
        return None


def validate_excel_file(file: UploadFile) -> None:
    """Проверка что файл является Excel"""

    # 1. Проверка расширения
    allowed_extensions = {'.xlsx', '.xls', '.xlsm', '.xlsb'}
    file_ext = os.path.splitext(file.filename)[1].lower()

    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Формат {file_ext} не поддерживается. Используйте Excel файл (.xlsx, .xls)"
        )
