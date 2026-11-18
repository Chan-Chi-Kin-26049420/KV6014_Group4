from uuid import UUID

from fastapi import APIRouter

from app.api.dependencies import CurrentHouseholdMember
from app.schemas.meals.attendance import MealAttendanceUpdate, MealAttendanceResponse
from app.services.meals import attendance as meal_attendance_service

router = APIRouter()

# Read

@router.get(
    "/{meal_id}/attendance",
    response_model = list[MealAttendanceResponse]
)
async def get_meal_attendance_by_meal_id(
    household: CurrentHouseholdMember,
    meal_id: UUID,
):

    records = await meal_attendance_service.get_meal_attendance_by_meal_id(
        household,
        meal_id = meal_id
    )

    return [
        MealAttendanceResponse.model_validate(dict(record))
        for record in records
    ]

# Update

@router.put(
    "/{meal_id}/attendance/me",
    response_model = MealAttendanceResponse
)
async def update_my_meal_attendance(
    household: CurrentHouseholdMember,
    meal_id: UUID,
    data: MealAttendanceUpdate,
):

    record = await meal_attendance_service.update_my_meal_attendance(
        household,
        meal_id = meal_id,
        attendance_status = data.attendance_status
    )

    return MealAttendanceResponse.model_validate(dict(record))
