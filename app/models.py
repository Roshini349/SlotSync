
from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    Date,
    Time,
    ForeignKey,
    Enum,
    DateTime,
    func
)

from sqlalchemy.orm import relationship
from enum import Enum as PyEnum

from app.database import Base


# User roles
class UserRole(str, PyEnum):
    USER = "USER"
    ADMIN = "ADMIN"


# Resource types
class ResourceType(str, PyEnum):
    LAB = "LAB"
    CLASSROOM = "CLASSROOM"
    HALL = "HALL"
    EQUIPMENT = "EQUIPMENT"


# Booking statuses
class BookingStatus(str, PyEnum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"


# User table
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)

    role = Column(
        Enum(
            UserRole,
            values_callable=lambda x: [e.value for e in x],
            native_enum=False
        ),
        default=UserRole.USER,
        nullable=False
    )

    bookings = relationship("Booking", back_populates="user")


# Resource table
class Resource(Base):
    __tablename__ = "resources"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)

    resource_type = Column(
        Enum(
            ResourceType,
            values_callable=lambda x: [e.value for e in x],
            native_enum=False
        ),
        nullable=False
    )

    capacity = Column(Integer, nullable=False)
    location = Column(String(150), nullable=False)
    active = Column(Boolean, default=True, nullable=False)

    bookings = relationship("Booking", back_populates="resource")


# Booking table
class Booking(Base):
    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    resource_id = Column(
        Integer,
        ForeignKey("resources.id"),
        nullable=False
    )

    booking_date = Column(Date, nullable=False)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)

    purpose = Column(String(255), nullable=False)

    status = Column(
        Enum(
            BookingStatus,
            values_callable=lambda x: [e.value for e in x],
            native_enum=False
        ),
        default=BookingStatus.PENDING,
        nullable=False
    )

    created_at = Column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )

    user = relationship("User", back_populates="bookings")
    resource = relationship("Resource", back_populates="bookings")
