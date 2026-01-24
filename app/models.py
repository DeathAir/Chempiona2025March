from sqlalchemy import Column, Integer, String, Float, Date, DateTime, ForeignKey, MetaData
from datetime import datetime

from database import  Base


class VendingMachine(Base):

    __tablename__ = "vending_machines"
    id = Column(Integer, primary_key=True, index=True)
    serial_number = Column(String(100), unique=True, nullable=False)  # уникально
    inventory_number = Column(String(100), unique=True, nullable=False)  # уникально
    name = Column(String(255), nullable=False)
    location = Column(String(500))  # адрес
    model = Column(String(255))  # модель
    payment_type = Column(String(20), default="both")  # тип оплаты
    total_income = Column(Float, default=0.0)  # доход
    manufacture_date = Column(Date)  # дата изготовления
    commission_date = Column(Date)  # ввод в эксплуатацию
    last_verification_date = Column(Date)  # последняя поверка
    next_maintenance_date = Column(Date)  # следующее обслуживание
    resource_hours = Column(Integer, default=100)  # ресурс
    maintenance_hours = Column(Integer, default=1)  # время обслуживания
    status = Column(String(50), default="Работает")  # статус
    manufacturer = Column(String(255))  # производитель
    country = Column(String(100))  # страна
    created_at = Column(DateTime, default=datetime.utcnow)

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(25), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    phone = Column(String(20), nullable=False)
    role = Column(String(50), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(25), nullable=False)
    description = Column(String(500), nullable=False)
    price = Column(Float, nullable=False)
    quantity = Column(Integer, nullable=False)
    min_stock = Column(Integer, nullable=False)
    sales_trend = Column(Integer, nullable=False)


class Seles(Base):
    __tablename__ = "seles"
    id = Column(Integer, primary_key=True, index=True)
    machine_id = Column(Integer, ForeignKey("vending_machines.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    amount = Column(Float, nullable=False)
    sale_data = Column(String(500), nullable=False)
    payment_type = Column(String(20), default="both")

class Maintenance(Base):
    __tablename__ = "maintenance"
    id = Column(Integer, primary_key=True, index=True)
    machine_id = Column(Integer, ForeignKey("vending_machines.id"), nullable=False)
    maintenance_date = Column(Date, nullable=False)
    description = Column(String(500), nullable=False)
    problems = Column(String(500), nullable=False)
    engineer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)




