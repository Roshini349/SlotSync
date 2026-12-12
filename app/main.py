
from contextlib import asynccontextmanager
from datetime import date, time, datetime, timedelta
from pathlib import Path

from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    Request
)
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import Base, engine, get_db
from app.models import (
    User,
    Resource,
    Booking,
    UserRole,
    ResourceType,
    BookingStatus
)


# ---------------- PATH CONFIGURATION ----------------

BASE_DIR = Path(__file__).resolve().parent

templates = Jinja2Templates(
    directory=str(BASE_DIR / "templates")
)


# ---------------- STARTUP AND SAMPLE DATA ----------------

def seed_data():
    db = next(get_db())

    try:
        # Create temporary demo user
        demo_user = db.query(User).filter(
            User.email == "demo@slotsync.local"
        ).first()

        if not demo_user:
            db.add(User(
                name="Demo Student",
                email="demo@slotsync.local",
                password_hash="TEMPORARY_PHASE3_DEMO_ACCOUNT",
                role=UserRole.USER
            ))

        # Sample college resources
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
    version="1.0.0",
    lifespan=lifespan
)

app.mount(
    "/static",
    StaticFiles(directory=str(BASE_DIR / "static")),
    name="static"
)


# ---------------- REQUEST SCHEMAS ----------------

class BookingCreate(BaseModel):
    user_id: int = 1
    resource_id: int
    booking_date: date
    start_time: time
    end_time: time
    purpose: str = Field(min_length=3, max_length=255)


# ---------------- HELPER FUNCTIONS ----------------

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
    current = datetime.combine(booking_date, requested_time)
    closing = datetime.combine(booking_date, time(18, 0))

    while current + timedelta(minutes=duration_minutes) <= closing:
        slot_start = current.time()
        slot_end = (
            current + timedelta(minutes=duration_minutes)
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


# ---------------- FRONTEND ROUTE ----------------

@app.get("/", response_class=HTMLResponse)
def home(
    request: Request,
    db: Session = Depends(get_db)
):
    resources = db.query(Resource).filter(
        Resource.active == True
    ).order_by(Resource.id).all()

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "resources": resources
        }
    )


# ---------------- HEALTH CHECK ----------------

@app.get("/health")
def health_check():
    return {"status": "healthy"}


# ---------------- RESOURCE ROUTES ----------------

@app.get("/resources")
def get_resources(
    resource_type: ResourceType | None = None,
    db: Session = Depends(get_db)
):
    query = db.query(Resource).filter(
        Resource.active == True
    )

    if resource_type:
        query = query.filter(
            Resource.resource_type == resource_type
        )

    return query.order_by(Resource.id).all()


# ---------------- BOOKING ROUTES ----------------

@app.post("/bookings")
def create_booking(
    booking_data: BookingCreate,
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

    user = db.query(User).filter(
        User.id == booking_data.user_id
    ).first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found."
        )

    resource = db.query(Resource).filter(
        Resource.id == booking_data.resource_id,
        Resource.active == True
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
        duration = int(
            (
                datetime.combine(
                    booking_data.booking_date,
                    booking_data.end_time
                )
                -
                datetime.combine(
                    booking_data.booking_date,
                    booking_data.start_time
                )
            ).total_seconds() // 60
        )

        suggested = find_next_slot(
            db,
            booking_data.resource_id,
            booking_data.booking_date,
            duration,
            booking_data.start_time
        )

        raise HTTPException(
            status_code=409,
            detail={
                "message": "This slot overlaps an approved booking.",
                "suggested_slot": suggested
            }
        )

    new_booking = Booking(
        user_id=booking_data.user_id,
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
        "status": new_booking.status
    }


# ---------------- USER BOOKING HISTORY ----------------

@app.get("/users/{user_id}/bookings")
def get_user_bookings(
    user_id: int,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found."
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
    user_id: int,
    db: Session = Depends(get_db)
):
    booking = db.query(Booking).filter(
        Booking.id == booking_id,
        Booking.user_id == user_id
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

    return {
        "message": "Booking cancelled successfully."
    }


# ---------------- ADMIN BOOKING ROUTES ----------------

@app.patch("/admin/bookings/{booking_id}/approve")
def approve_booking(
    booking_id: int,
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

    return {
        "message": "Booking approved successfully."
    }


@app.patch("/admin/bookings/{booking_id}/reject")
def reject_booking(
    booking_id: int,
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

    return {
        "message": "Booking rejected successfully."
    }


# ---------------- AVAILABILITY ROUTES ----------------

@app.get("/resources/{resource_id}/availability")
def check_availability(
    resource_id: int,
    booking_date: date,
    db: Session = Depends(get_db)
):
    resource = db.query(Resource).filter(
        Resource.id == resource_id,
        Resource.active == True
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
        Resource.active == True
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
