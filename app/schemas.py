from pydantic import BaseModel, EmailStr, Field
from datetime import date, datetime
from typing import Optional, Dict, Any, List


# 📝 АВТОРИЗАЦИЯ
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6)
    phone: str = Field(..., min_length=11)
    full_name: str
    role: str = "engineer"


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str




class StatusMachine(BaseModel):
    works: int
    broken: int
    in_service: int
    total: int

class MachineUpdate(BaseModel):
    serial_number: Optional[str] = None
    inventory_number: Optional[str] = None
    name: Optional[str] = None
    model: Optional[str] = None
    location: Optional[str] = None
    payment_type: Optional[str] = None
    manufacturer: Optional[str] = None
    country: Optional[str] = None
    status: Optional[str] = None

# 📝 ТОРГОВЫЕ АППАРАТЫ
class MachineCreate(BaseModel):
    serial_number: str
    inventory_number: str
    name: str
    model: Optional[str] = None
    location: Optional[str] = None
    payment_type: str = "both"
    manufacturer: Optional[str] = None
    country: Optional[str] = None
    status: str = "Работает"


class ProductGet(BaseModel):
    __tablename__ = "products"
    id: int
    name: str
    description: str
    price: float
    quantity: int
    min_stock: int
    seles_tredn: int

class MachineResponse(MachineCreate):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True



class SelesShemas(BaseModel):
    id: int
    machine_id: int
    product_id: int
    quantity: int
    amount: float
    sale_data: str
    payment_type: str

class SummaryResponse(BaseModel):
    total_sales: float
    collection_required: int
    maintenance_today: int



class TaskCompletion(BaseModel):

    engineer_id: int
    checklist_data: Dict[str, Any]
    photos: Optional[List[str]] = None
    notes: Optional[str] = None