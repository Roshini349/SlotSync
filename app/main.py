
import os
from contextlib import asynccontextmanager
from datetime import date, time, datetime, timedelta
from pathlib import Path

from dotenv import load_dotenv
from fastapi import (
    FastAPI, Depends, HTTPException, Request, status
)
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
from pwdlib import PasswordHash
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware

from app.database import Base, engine, get_db
from app.models import (
    User, Resource, Booking,
    UserRole, ResourceType, BookingStatus
)

load_dotenv()

# ---------------- CONFIGURATION ----------------

BASE_DIR = Path(__file__).resolve().parent

templates = Jinja2Templates(
    directory=str(BASE_DIR / "templates")
)

password_hasher = PasswordHash.recommended()

SESSION_SECRET = os.getenv(
    "SESSION_SECRET",
    "local-development-secret-change-this"
)

ADMIN_EMAIL = os.getenv(
    "ADMIN_EMAIL",
    "admin@slotsync.local"
).strip().lower()

ADMIN_PASSWORD = os.getenv(
    "ADMIN_PASSWORD",
    "Admin@12345"
)

DEMO_EMAIL = "demo@slotsync.local"
DEMO_PASSWORD = "Demo@12345"


# ---------------- REQUEST SCHEMAS ----------------

class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: str = Field(min_length=5, max_length=150)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=150)
    password: str = Field(min_length=1, max_length=128)


class BookingCreate(BaseModel):
    resource_id: int
    booking_date: date
    start_time: time
    end_time: time
    purpose: str = Field(min_length=3, max_length=255)


# ---------------- AUTHENTICATION HELPERS ----------------

def get_current_user(
    request: Request,
    db: Session = Depends(get_db)
) -> User:

    user_id = request.session.get("user_id")

    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Please log in to continue."
        )

    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if not user:
        request.session.clear()

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session is invalid. Please log in again."
        )

    return user


def require_admin(
    current_user: User = Depends(get_current_user)
) -> User:

    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator access required."
        )

    return current_user


def require_student(
    current_user: User = Depends(get_current_user)
) -> User:

    if current_user.role != UserRole.USER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Student access required."
        )

    return current_user


def public_user(user: User):

    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role.value
    }


# ---------------- DATABASE SEEDING ----------------

def seed_data():

    db = next(get_db())

    try:

        demo_user = db.query(User).filter(
            User.email == DEMO_EMAIL
        ).first()

        if not demo_user:

            demo_user = User(
                name="Demo Student",
                email=DEMO_EMAIL,
                password_hash=password_hasher.hash(DEMO_PASSWORD),
                role=UserRole.USER
            )

            db.add(demo_user)

        elif demo_user.password_hash == "TEMPORARY_PHASE3_DEMO_ACCOUNT":

            demo_user.password_hash = password_hasher.hash(
                DEMO_PASSWORD
            )

        admin_user = db.query(User).filter(
            User.email == ADMIN_EMAIL
        ).first()

        if not admin_user:

            db.add(User(
                name="SlotSync Administrator",
                email=ADMIN_EMAIL,
                password_hash=password_hasher.hash(ADMIN_PASSWORD),
                role=UserRole.ADMIN
            ))

        sample_resources = [
            ("Computer Lab 1", ResourceType.LAB, 40, "Block A"),
            ("Computer Lab 2", ResourceType.LAB, 35, "Block B"),
            ("Seminar Hall", ResourceType.HALL, 100, "Main Block"),
            ("Classroom 101", ResourceType.CLASSROOM, 60, "Block C"),
            ("Projector 1", ResourceType.EQUIPMENT, 1, "Admin Office")
        ]

        for name, resource_type, capacity, location in sample_resources:

            existing = db.query(Resource).filter(
                Resource.name == name
            ).first()

            if not existing:

                db.add(Resource(
                    name=name,
                    resource_type=resource_type,
                    capacity=capacity,
                    location=location,
                    active=True
                ))

        db.commit()

    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):

    Base.metadata.create_all(bind=engine)
    seed_data()

    yield


# ---------------- FASTAPI APPLICATION ----------------

app = FastAPI(
    title="SlotSync",
    description="Shared Resource Booking System",
    version="1.1.0",
    lifespan=lifespan
)

app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET,
    session_cookie="slotsync_session",
    same_site="lax",
    https_only=False
)

app.mount(
    "/static",
    StaticFiles(directory=str(BASE_DIR / "static")),
    name="static"
)


# ---------------- FRONTEND ROUTE ----------------

@app.get("/", response_class=HTMLResponse)
def home(
    request: Request,
    db: Session = Depends(get_db)
):

    resources = db.query(Resource).filter(
        Resource.active.is_(True)
    ).order_by(Resource.id).all()

    current_user = None
    user_id = request.session.get("user_id")

    if user_id:

        current_user = db.query(User).filter(
            User.id == user_id
        ).first()

        if not current_user:
            request.session.clear()

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "resources": resources,
            "current_user": current_user
        }
    )


# ---------------- HEALTH CHECK ----------------

@app.get("/health")
def health_check():

    return {"status": "healthy"}


# ---------------- AUTHENTICATION ROUTES ----------------

@app.post(
    "/auth/register",
    status_code=status.HTTP_201_CREATED
)
def register(
    data: RegisterRequest,
    request: Request,
    db: Session = Depends(get_db)
):

    email = data.email.strip().lower()

    if "@" not in email or "." not in email.rsplit("@", 1)[-1]:

        raise HTTPException(
            status_code=400,
            detail="Enter a valid email address."
        )

    existing = db.query(User).filter(
        User.email == email
    ).first()

    if existing:

        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists."
        )

    user = User(
        name=data.name.strip(),
        email=email,
        password_hash=password_hasher.hash(data.password),
        role=UserRole.USER
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    request.session.clear()
    request.session["user_id"] = user.id

    return {
        "message": "Registration successful.",
        "user": public_user(user)
    }


@app.post("/auth/login")
def login(
    data: LoginRequest,
    request: Request,
    db: Session = Depends(get_db)
):

    email = data.email.strip().lower()

    user = db.query(User).filter(
        User.email == email
    ).first()

    if not user or not password_hasher.verify(
        data.password,
        user.password_hash
    ):

        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password."
        )

    request.session.clear()
    request.session["user_id"] = user.id

    return {
        "message": "Login successful.",
        "user": public_user(user)
    }


@app.post("/auth/logout")
def logout(request: Request):

    request.session.clear()

    return {"message": "Logged out successfully."}


@app.get("/auth/me")
def get_me(
    current_user: User = Depends(get_current_user)
):

    return public_user(current_user)


# ---------------- RESOURCE ROUTES ----------------

@app.get("/resources")
def get_resources(
    resource_type: ResourceType | None = None,
    db: Session = Depends(get_db)
):

    query = db.query(Resource).filter(
        Resource.active.is_(True)
    )

    if resource_type:
        query = query.filter(
            Resource.resource_type == resource_type
        )

    return query.order_by(Resource.id).all()


# ---------------- BOOKING HELPERS ----------------

def find_approved_conflict(
    db: Session,
    resource_id: int,
    booking_date: date,
    start_time: time,
    end_time: time
):

    return db.query(Booking).filter(
        Booking.resource_id == resource_id,
        Booking.booking_date == booking_date,
        Booking.status == BookingStatus.APPROVED,
        Booking.start_time < end_time,
        Booking.end_time > start_time
    ).first()


def find_next_slot(
    db: Session,
    resource_id: int,
    booking_date: date,
    duration_minutes: int,
    requested_time: time
):

    current = datetime.combine(
        booking_date,
        requested_time
    )

    closing = datetime.combine(
        booking_date,
        time(18, 0)
    )

    while current + timedelta(
        minutes=duration_minutes
    ) <= closing:

        slot_start = current.time()

        slot_end = (
            current + timedelta(
                minutes=duration_minutes
            )
        ).time()

        conflict = find_approved_conflict(
            db,
            resource_id,
            booking_date,
            slot_start,
            slot_end
        )

        if not conflict:

            return {
                "date": booking_date,
                "start_time": slot_start,
                "end_time": slot_end
            }

        current += timedelta(minutes=30)

    return None


# ---------------- CREATE BOOKING ----------------

@app.post("/bookings")
def create_booking(
    booking_data: BookingCreate,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db)
):

    if booking_data.start_time >= booking_data.end_time:

        raise HTTPException(
            status_code=400,
            detail="End time must be after start time."
        )

    if booking_data.booking_date < date.today():

        raise HTTPException(
            status_code=400,
            detail="Booking date cannot be in the past."
        )

    resource = db.query(Resource).filter(
        Resource.id == booking_data.resource_id,
        Resource.active.is_(True)
    ).first()

    if not resource:

        raise HTTPException(
            status_code=404,
            detail="Resource not found or inactive."
        )

    conflict = find_approved_conflict(
        db,
        booking_data.resource_id,
        booking_data.booking_date,
        booking_data.start_time,
        booking_data.end_time
    )

    if conflict:

        duration = int((
            datetime.combine(
                booking_data.booking_date,
                booking_data.end_time
            )
            -
            datetime.combine(
                booking_data.booking_date,
                booking_data.start_time
            )
        ).total_seconds() // 60)

        suggested = find_next_slot(
            db,
            booking_data.resource_id,
            booking_data.booking_date,
            duration,
            booking_data.start_time
        )

        suggested_json = None

        if suggested:

            suggested_json = {
                "date": suggested["date"].isoformat(),
                "start_time": suggested["start_time"].isoformat(),
                "end_time": suggested["end_time"].isoformat()
            }

        raise HTTPException(
            status_code=409,
            detail={
                "message": "This slot overlaps an approved booking.",
                "suggested_slot": suggested_json
            }
        )

    new_booking = Booking(
        user_id=current_user.id,
        resource_id=booking_data.resource_id,
        booking_date=booking_data.booking_date,
        start_time=booking_data.start_time,
        end_time=booking_data.end_time,
        purpose=booking_data.purpose,
        status=BookingStatus.PENDING
    )

    db.add(new_booking)
    db.commit()
    db.refresh(new_booking)

    return {
        "message": "Booking request created successfully.",
        "booking_id": new_booking.id,
        "status": new_booking.status.value
    }


# ---------------- USER BOOKING HISTORY ----------------

@app.get("/me/bookings")
def get_my_bookings(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db)
):

    return db.query(Booking).filter(
        Booking.user_id == current_user.id
    ).order_by(
        Booking.booking_date.desc(),
        Booking.start_time
    ).all()


@app.get("/users/{user_id}/bookings")
def get_user_bookings_compat(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    if (
        user_id != current_user.id
        and current_user.role != UserRole.ADMIN
    ):

        raise HTTPException(
            status_code=403,
            detail="You cannot view another user's bookings."
        )

    return db.query(Booking).filter(
        Booking.user_id == user_id
    ).order_by(
        Booking.booking_date.desc(),
        Booking.start_time
    ).all()


# ---------------- CANCEL BOOKING ----------------

@app.patch("/bookings/{booking_id}/cancel")
def cancel_booking(
    booking_id: int,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db)
):

    booking = db.query(Booking).filter(
        Booking.id == booking_id,
        Booking.user_id == current_user.id
    ).first()

    if not booking:

        raise HTTPException(
            status_code=404,
            detail="Booking not found."
        )

    if booking.status not in [
        BookingStatus.PENDING,
        BookingStatus.APPROVED
    ]:

        raise HTTPException(
            status_code=400,
            detail="This booking cannot be cancelled."
        )

    booking.status = BookingStatus.CANCELLED
    db.commit()

    return {"message": "Booking cancelled successfully."}


# ---------------- ADMIN BOOKING ROUTES ----------------

@app.get("/admin/bookings")
def get_pending_bookings(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):

    return db.query(Booking).filter(
        Booking.status == BookingStatus.PENDING
    ).order_by(
        Booking.created_at
    ).all()


@app.patch("/admin/bookings/{booking_id}/approve")
def approve_booking(
    booking_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):

    booking = db.query(Booking).filter(
        Booking.id == booking_id
    ).first()

    if not booking:

        raise HTTPException(
            status_code=404,
            detail="Booking not found."
        )

    if booking.status != BookingStatus.PENDING:

        raise HTTPException(
            status_code=400,
            detail="Only pending bookings can be approved."
        )

    conflict = find_approved_conflict(
        db,
        booking.resource_id,
        booking.booking_date,
        booking.start_time,
        booking.end_time
    )

    if conflict:

        raise HTTPException(
            status_code=409,
            detail="Another approved booking occupies this slot."
        )

    booking.status = BookingStatus.APPROVED
    db.commit()

    return {"message": "Booking approved successfully."}


@app.patch("/admin/bookings/{booking_id}/reject")
def reject_booking(
    booking_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):

    booking = db.query(Booking).filter(
        Booking.id == booking_id
    ).first()

    if not booking:

        raise HTTPException(
            status_code=404,
            detail="Booking not found."
        )

    if booking.status != BookingStatus.PENDING:

        raise HTTPException(
            status_code=400,
            detail="Only pending bookings can be rejected."
        )

    booking.status = BookingStatus.REJECTED
    db.commit()

    return {"message": "Booking rejected successfully."}


# ---------------- RESOURCE AVAILABILITY ----------------

@app.get("/resources/{resource_id}/availability")
def check_availability(
    resource_id: int,
    booking_date: date,
    db: Session = Depends(get_db)
):

    resource = db.query(Resource).filter(
        Resource.id == resource_id,
        Resource.active.is_(True)
    ).first()

    if not resource:

        raise HTTPException(
            status_code=404,
            detail="Resource not found."
        )

    bookings = db.query(Booking).filter(
        Booking.resource_id == resource_id,
        Booking.booking_date == booking_date,
        Booking.status == BookingStatus.APPROVED
    ).order_by(
        Booking.start_time
    ).all()

    return {
        "resource": resource.name,
        "date": booking_date,
        "approved_bookings": bookings
    }


# ---------------- NEXT AVAILABLE SLOT ----------------

@app.get("/resources/{resource_id}/next-slot")
def suggest_next_slot(
    resource_id: int,
    booking_date: date,
    requested_time: time = time(9, 0),
    duration_minutes: int = 60,
    db: Session = Depends(get_db)
):

    if duration_minutes <= 0 or duration_minutes > 540:

        raise HTTPException(
            status_code=400,
            detail="Duration must be between 1 and 540 minutes."
        )

    resource = db.query(Resource).filter(
        Resource.id == resource_id,
        Resource.active.is_(True)
    ).first()

    if not resource:

        raise HTTPException(
            status_code=404,
            detail="Resource not found."
        )

    suggestion = find_next_slot(
        db,
        resource_id,
        booking_date,
        duration_minutes,
        requested_time
    )

    if not suggestion:

        return {
            "message": "No available slot found for this date."
        }

    return {
        "resource": resource.name,
        "suggested_slot": suggestion
    }
