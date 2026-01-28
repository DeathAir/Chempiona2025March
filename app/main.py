import io
import random
from datetime import datetime, date, timedelta
from typing import Optional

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
from schemas import UserCreate, UserLogin, MachineCreate, MachineUpdate, StatusMachine, SummaryResponse, TaskCompletion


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
def get_sales_last_10_days():
    """
    Возвращает данные о продажах за последние 10 дней.
    Используется для графика на главной странице десктоп-приложения.
    """
    from datetime import datetime, timedelta
    import random

    # Генерируем даты за последние 10 дней
    dates = []
    for i in range(9, -1, -1):
        day = datetime.now() - timedelta(days=i)
        dates.append(day.strftime("%Y-%m-%d"))

    # Генерируем данные о продажах (суммы в рублях)
    # В реальном приложении здесь будет запрос к БД
    sales = []
    for i in range(10):
        # Базовое значение + случайное отклонение
        base_sales = 15000
        variation = random.randint(-3000, 5000)
        sales.append(base_sales + variation)

    # Генерируем данные о количестве проданных единиц
    units = []
    for i in range(10):
        # Обычно 1 единица товара стоит 300-500 рублей
        base_units = int(sales[i] / 350)
        variation = random.randint(-5, 5)
        units.append(max(10, base_units + variation))

    return {
        "dates": dates,
        "sales": sales,
        "units": units
    }

@app.get("/dashboard/summary")
def dashboard_summary(db: Session = Depends(get_db)):
    total_sell_result = db.query(sum(VendingMachine.total_income)).first()
    total_sales = total_sell_result[0] or 0

    collection_required = db.query(VendingMachine).filter(
        VendingMachine.total_income > 50000,
        VendingMachine.status == "Работает"
    ).count()

    today = date.today()
    maintenance_today = db.query(VendingMachine).filter(
        VendingMachine.next_maintenance_date == today,
        VendingMachine.status.in_(["Работает", "В ремонте/на обслуживании"])
    ).count()

    return SummaryResponse(
        total_sales=float(total_sales),
        collection_required=collection_required,
        maintenance_today=maintenance_today
    )

@app.get("/monitor/state/{machine_id}")
def monitor_state(machine_id: int, db: Session = Depends(get_db)):

    machine = db.query(VendingMachine).filter(VendingMachine.id == machine_id).first()

    if not machine:
        raise HTTPException(status_code=404, detail="Аппарат не найден")

    seed_day = datetime.now().day
    random.seed(machine_id * 1000 + seed_day)

    connection_options = [
        ("online", "Стабильная связь", 95, "🟢"),
        ("unstable", "Нестабильная связь", 65, "🟡"),
        ("offline", "Нет связи", 0, "🔴")
    ]
    connection, conn_text, conn_quality, conn_icon = random.choice(connection_options)
    loading = {
        "coffee": random.randint(10, 100),  # %
        "sugar": random.randint(20, 100),
        "milk": random.randint(0, 100),
        "cups": random.randint(0, 200),  # штук
        "syrup_chocolate": random.randint(30, 100),
        "syrup_vanilla": random.randint(30, 100)
    }

    # 5. Генерация температур
    temperatures = {
        "main_chamber": round(random.uniform(18.0, 25.0), 1),
        "cooling_system": round(random.uniform(2.0, 8.0), 1),
        "external": round(random.uniform(15.0, 30.0), 1)
    }

    # 6. Создание статусов (для колонки "Информация" в таблице)
    statuses = []

    # Температура
    temp_ok = 18 <= temperatures["main_chamber"] <= 25
    statuses.append({
        "name": "Температура",
        "value": f"{temperatures['main_chamber']}°C",
        "is_ok": temp_ok,
        "icon": "🌡️"
    })

    # Деньги
    cash_ok = random.choice([True, True, False])  # Чаще ок
    statuses.append({
        "name": "Датчик купюр",
        "value": "Работает" if cash_ok else "Ошибка",
        "is_ok": cash_ok,
        "icon": "💰"
    })

    # Сеть
    statuses.append({
        "name": "Сеть",
        "value": conn_text,
        "is_ok": connection == "online",
        "icon": "📶"
    })

    # Загрузка кофе (если мало - warning)
    coffee_ok = loading["coffee"] > 20
    statuses.append({
        "name": "Загрузка товара",
        "value": f"{loading['coffee']}%",
        "is_ok": coffee_ok,
        "icon": "📦"
    })

    # Охлаждение
    cool_ok = 2 <= temperatures["cooling_system"] <= 8
    statuses.append({
        "name": "Охлаждение",
        "value": f"{temperatures['cooling_system']}°C",
        "is_ok": cool_ok,
        "icon": "❄️"
    })

    # 7. Создание уведомлений/алертов
    alerts = []

    # Если кофе заканчивается
    if loading["coffee"] < 25:
        alerts.append({
            "type": "warning",
            "message": f"Заканчивается кофе (осталось {loading['coffee']}%)",
            "timestamp": datetime.now().isoformat()
        })

    # Если нет связи
    if connection == "offline":
        alerts.append({
            "type": "critical",
            "message": "Потеряна связь с аппаратом",
            "timestamp": datetime.now().isoformat()
        })

    # 8. Генерация последней транзакции
    products = ["Эспрессо", "Капучино", "Латте", "Чай", "Горячий шоколад"]
    last_transaction = {
        "time": (datetime.now() - timedelta(minutes=random.randint(1, 60))).isoformat(),
        "amount": random.choice([120, 150, 180, 200]),
        "product": random.choice(products),
        "status": "success"
    }

    # 9. Расчет наработки
    if machine.commission_date:
        days_commissioned = (datetime.now().date() - machine.commission_date).days
        uptime_hours = days_commissioned * 24  # Примерно
    else:
        uptime_hours = random.randint(1000, 5000)

    # 10. Формирование ответа
    return {
        "machine_id": machine.id,
        "serial_number": machine.serial_number,
        "name": machine.name,
        "connection": connection,
        "connection_quality": conn_quality,
        "cash_amount": random.randint(1000, 50000),
        "cash_status": random.choice(["normal", "normal", "full", "normal"]),
        "loading": loading,
        "temperatures": temperatures,
        "statuses": statuses,
        "alerts": alerts,
        "last_transaction": last_transaction,
        "uptime_hours": uptime_hours,
        "next_maintenance": machine.next_maintenance_date.isoformat() if machine.next_maintenance_date else None,
        "last_update": datetime.now().isoformat()
    }


@app.get("/calendar/maintenance")
def get_maintenance_calendar(
        machine_id: Optional[int] = Query(None),
        db: Session = Depends(get_db)
):
    """
    Минимальный эндпоинт для календаря ТО.
    Возвращает сгенерированные события для веб-приложения.
    """

    # 1. Получаем аппараты
    query = db.query(VendingMachine)
    if machine_id:
        query = query.filter(VendingMachine.id == machine_id)

    machines = query.all()

    # 2. Генерируем события
    events = []
    today = date.today()

    for machine in machines:
        # Берем дату следующего ТО из БД или генерируем
        if machine.next_maintenance_date:
            event_date = machine.next_maintenance_date
        else:
            # Случайная дата в пределах ±30 дней
            days_offset = random.randint(-10, 30)
            event_date = today + timedelta(days=days_offset)

        # Определяем цвет по ТЗ
        days_diff = (event_date - today).days

        if days_diff < 0:
            color = "red"  # 🔴 Просрочено
        elif days_diff < 5:
            color = "yellow"  # 🟡 Скоро (<5 дней)
        else:
            color = "green"  # 🟢 Плановое

        # Создаем событие
        events.append({
            "title": f"ТО: {machine.serial_number}",
            "start": event_date.isoformat(),
            "machine_id": machine.id,
            "location": machine.location,
            "model": machine.model,
            "color": color
        })

    return events


@app.get("/tasks/engineer/{engineer_id}")
def get_engineer_tasks(engineer_id: int):

    tasks = []
    today = date.today()

    for i in range(3):
        task_type = random.choice(["Плановое ТО", "Аварийное"])
        priority = "Высокий" if task_type == "Аварийное" else "Средний"

        tasks.append({
            "id": i + 1,
            "machine_id": random.randint(1, 5),
            "type": task_type,
            "address": f"Адрес {random.randint(1, 100)}",
            "status": "Новая",
            "due_date": (today + timedelta(days=random.randint(1, 7))).isoformat(),
            "priority": priority,
            "hours": random.randint(1, 4)
        })

    return tasks


@app.post("/tasks/{task_id}/complete")
def complete_task(task_id: int, completion: TaskCompletion):
    """
    Завершение задачи инженером.
    Принимает данные чек-листа и обновляет статус.
    """

    # Проверяем, существует ли задача
    if task_id > 10:  # Простая проверка
        raise HTTPException(404, "Задача не найдена")

    # В реальном приложении здесь:
    # 1. Обновляем статус задачи в БД
    # 2. Сохраняем чек-лист
    # 3. Обновляем статус ТА

    return {
        "success": True,
        "message": f"Задача {task_id} завершена",
        "task_id": task_id,
        "engineer_id": completion.engineer_id,
        "protocol_id": f"PROT-{task_id:04d}",
        "timestamp": datetime.now().isoformat()
    }


@app.post("/tasks/{task_id}/complete")
def complete_task(task_id: int, completion: TaskCompletion):


    # Проверяем, существует ли задача
    if task_id > 10:  # Простая проверка
        raise HTTPException(404, "Задача не найдена")

    # В реальном приложении здесь:
    # 1. Обновляем статус задачи в БД
    # 2. Сохраняем чек-лист
    # 3. Обновляем статус ТА

    return {
        "success": True,
        "message": f"Задача {task_id} завершена",
        "task_id": task_id,
        "engineer_id": completion.engineer_id,
        "protocol_id": f"PROT-{task_id:04d}",
        "timestamp": datetime.now().isoformat()
    }

if __name__ == "__main__":
    uvicorn.run(app, host="localhost", port=8000)
