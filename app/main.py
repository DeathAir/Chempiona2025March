import io
import random
from datetime import datetime

import uvicorn
from fastapi import FastAPI, HTTPException, Depends, Query, UploadFile, File
from pandas import read_excel, notna
from sqlalchemy.orm import Session
from starlette import status
from starlette.middleware.cors import CORSMiddleware

from app.auth_simple import create_token
from auth_simple import hash_password, verify_password
from database import get_db, Base, engine
from models import User, VendingMachine, Product, Seles
from schemas import UserCreate, UserLogin, MachineCreate, MachineUpdate, StatusMachine




def get_user_by_email(db: Session, email: str):
    """Найти пользователя по email"""
    return db.query(User).filter(User.email == email).first()

# Создаем таблицы при запуске
Base.metadata.create_all(bind=engine)
print("✅ База данных создана!")

app = FastAPI(title="Вендиговые аппараты")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Разрешить все домены
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Вывести информацию о всех ТА

@app.get("/machines", tags=["Аппараты"])
def get_mashine(db: Session = Depends(get_db)):
    query = db.query(VendingMachine).all()
    return query

# Вывести информацию о кенкретном ТА

@app.get("/machines/{mashine_id}", tags=["Аппараты"])
def get_mashine(mashine_id: int, db: Session = Depends(get_db)):
    existing = db.query(VendingMachine).filter(VendingMachine.id == mashine_id).first()
    if not existing:
        raise HTTPException(status_code=404, detail="ТА с таким id не найден")
    return existing

# Добавить новый ТА

@app.post("/machines", tags=["Аппараты"])
def create_mashine(mashine: MachineCreate, db: Session = Depends(get_db)):
    existing_id = db.query(VendingMachine).filter(VendingMachine.serial_number == mashine.serial_number).first()
    if existing_id:
        raise HTTPException(status_code=400,detail="ТА с таким номером уже существует")

    new_mashine = VendingMachine(**mashine.dict())
    db.add(new_mashine)
    db.commit()
    db.refresh(new_mashine)
    return new_mashine


@app.put("/machines/{mashine_id}", tags=["Аппараты"])
def update_mashine(mashine_id: int, update_mashine: MachineUpdate, db: Session = Depends(get_db)):
    existing_id = db.query(VendingMachine).filter(VendingMachine.id == mashine_id).first()

    if not existing_id:
        raise HTTPException(status_code=404, detail="ТА с таким ID не найден")

    update_data = VendingMachine(**update_mashine.dict())

    db.add(update_data)
    db.commit()
    db.refresh(update_data)
    return update_data

@app.delete("/machines/{mashine_id}", tags=["Аппараты"])
def delete_mashine(mashine_id, confirm: bool = Query(False, description="Подтверждение удаления"), db: Session = Depends(get_db)):

    if not confirm:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Для удаления требуется подтверждение. Добавьте ?confirm=true к URL"
        )
    existing_delete = db.query(VendingMachine).filter(VendingMachine.id == mashine_id).first()

    if not existing_delete:
        raise HTTPException(status_code=404, detail="ТА с таким ID не найден")

    db.delete(existing_delete)
    db.commit()
    return {"message": f"Торговый аппарат с ID {mashine_id} успешно удален"}

@app.get("/machines/stats/status", tags=["Аппараты"])
def get_status(db: Session = Depends(get_db)):
    total = db.query(VendingMachine).count()
    works = db.query(VendingMachine).filter(
        VendingMachine.status == "Работает"
    ).count()
    broken = db.query(VendingMachine).filter(
        VendingMachine.status == "Вышел из строя"
    ).count()
    in_service = db.query(VendingMachine).filter(
        VendingMachine.status == "В ремонте/на обслуживании"
    ).count()

    return StatusMachine(
        works=works,
        broken=broken,
        in_service=in_service,
        total=total
    )

        # Авторизация

@app.post("/register", tags=["Авторизация"])
def create_user(user: UserCreate, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.email == user.email).first()
    if existing_user:
        raise HTTPException(status_code=401, detail="Пользователь с таким email уже существует")

    hashed_password = hash_password(user.password)
    New_user = User(
        email=user.email,
        password_hash=hashed_password,
        phone=user.phone,
        full_name=user.full_name,
        role=user.role
    )

    access_tocken = create_token(New_user.email)
    new_user = New_user
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return access_tocken, new_user


@app.post("/login", tags=["Авторизация"])
def login_user(user: UserLogin, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.email == user.email).first()

    # Проверяем существование и пароль
    if not existing_user:
        raise HTTPException(status_code=401, detail="Неверный email или пароль")

    # ИСПРАВЛЕНО: используем existing_user.password_hash вместо User.password_hash
    if not verify_password(user.password, existing_user.password_hash):
        raise HTTPException(status_code=401, detail="Неверный email или пароль")
    access_token = create_token(user.email)
    return {
        "access_token": access_token, "get_login": existing_user
    }


@app.post("/machines/upload", tags=["Загрузка файлов"])
def upload_machines_file(
        file: UploadFile = File(...),
        db: Session = Depends(get_db)  # убедитесь что get_db возвращает Session, а не AsyncSession
):
    """
    СИНХРОННАЯ загрузка Excel
    """

    # 1. Проверка файла
    if not file.filename.lower().endswith(('.xlsx', '.xls')):
        raise HTTPException(400, "Только Excel файлы (.xlsx, .xls)")

    # 2. Чтение файла (синхронно!)
    try:
        # СИНХРОННОЕ чтение - без await!
        contents = file.file.read()  # ← file.file, а не file.read()
        df = read_excel(io.BytesIO(contents))
    except Exception as e:
        raise HTTPException(400, f"Ошибка чтения Excel: {str(e)}")

    # 3. Проверка данных
    if df.empty:
        raise HTTPException(400, "Excel файл пустой")

    # 4. Обработка строк
    processed = 0
    errors = []

    for index, row in df.iterrows():
        try:
            # Подготовка данных
            machine_data = {
                'serial_number': str(row.get('serial_number', '')).strip(),
                'inventory_number': str(row.get('inventory_number', '')).strip(),
                'name': str(row.get('name', '')).strip(),
                'model': str(row.get('model', '')).strip() if notna(row.get('model')) else None,
                'location': str(row.get('location', '')).strip() if notna(row.get('location')) else None,
                'payment_type': str(row.get('payment_type', 'both')).strip(),
                'manufacturer': str(row.get('manufacturer', '')).strip() if notna(row.get('manufacturer')) else None,
                'country': str(row.get('country', '')).strip() if notna(row.get('country')) else None,
                'status': str(row.get('status', 'Работает')).strip()
            }

            # Валидация обязательных полей
            if not machine_data['serial_number']:
                errors.append(f"Строка {index + 2}: Нет серийного номера")
                continue

            # ORM: проверка существования (синхронно!)
            existing = db.query(VendingMachine).filter(
                VendingMachine.serial_number == machine_data['serial_number']
            ).first()  # ← .first() без await!

            if existing:
                # Обновление
                for key, value in machine_data.items():
                    if value is not None:
                        setattr(existing, key, value)
            else:
                # Создание
                machine = VendingMachine(**machine_data)
                db.add(machine)

            processed += 1

        except Exception as e:
            errors.append(f"Строка {index + 2}: {str(e)}")
            continue

    # 5. Сохранение (синхронно!)
    try:
        db.commit()  # ← без await!
    except Exception as e:
        db.rollback()
        raise HTTPException(500, f"Ошибка БД: {str(e)}")

    return {
        "processed": processed,
        "errors": errors,
        "filename": file.filename
    }

@app.get("/monitor/state/{machine_id}", tags=["Мониторинг"])
def monitor_state(machine_id: int):
    random.seed(machine_id + datetime.now().day)

    return {
        "connection": random.choice(["online", "offline", "unstable"]),
        "cash_amount": random.randint(1000, 50000),
        "loading": {
            "coffee": random.randint(10, 100),
            "sugar": random.randint(20, 100),
            "cups": random.randint(50, 200)
        }
    }

@app.get("/dashboard/status-distribution", tags=["Десктоп"])
def dashboard_status(db: Session = Depends(get_db)):
    total = db.query(VendingMachine).count()
    works = db.query(VendingMachine).filter(
        VendingMachine.status == "Работает"
    ).count()
    broken = db.query(VendingMachine).filter(
        VendingMachine.status == "Вышел из строя"
    ).count()
    in_service = db.query(VendingMachine).filter(
        VendingMachine.status == "В ремонте/на обслуживании"
    ).count()

    return StatusMachine(
        works=works,
        broken=broken,
        in_service=in_service,
        total=total
    )

@app.get("/dashboard/sales-last-10-days", tags=["Десктоп"])
def dashboard_last_10_days(db: Session = Depends(get_db)):
    query = db.query(Seles).filter()
    if query.count():
        days = query.SelesShemas(sale_data).limit(10).all()
        return days


if __name__ == "__main__":
    uvicorn.run(app, host="localhost", port=8000)
