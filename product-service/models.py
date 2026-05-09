from  sqlalchemy import Column, Enum,Integer,String,Float,DateTime
from sqlalchemy.sql import func # Importing necessary components for defining database models and handling timestamps
from ..shared.database import Base # Importing the Base class from the database module to define our models

class Product(Base):
    __tablename__="products"
    id =Column(Integer,primary_key=True,index=True)
    name = Column(String(255),nullable=False) # Name of the product, cannot be null
    price = Column(Float,nullable=False) # Price of the product, cannot be null
    stock = Column(Integer,nullable=False) # Stock quantity of the product, cannot be null
    version = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime,server_default=func.now())

class Order(Base):
    __tablename__="orders"
    id =Column(Integer,primary_key=True,index=True)
    user_id = Column(Integer,nullable=False) # ID of the user who placed the order, cannot be null
    product_id = Column(Integer,nullable=False) # ID of the product being ordered, cannot be null
    status = Column(Enum("confirmed","failed","refunded"), nullable=False) # Status of the order, cannot be null
    created_at = Column(DateTime,server_default=func.now())

class Notification(Base):
    __tablename__ = "notifications"
    id         = Column(Integer, primary_key=True, index=True)
    user_id    = Column(String(100), nullable=False)
    order_id   = Column(Integer, nullable=False)
    type       = Column(Enum("order_confirmed", "order_failed"), nullable=False)
    sent_at    = Column(DateTime, server_default=func.now())