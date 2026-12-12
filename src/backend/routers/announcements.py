"""
Endpoints for managing announcements in the High School Management System API
"""

from fastapi import APIRouter, HTTPException, Header
from typing import Dict, Any, List, Optional
from datetime import datetime
from bson import ObjectId
from pydantic import BaseModel

from ..database import announcements_collection, teachers_collection

router = APIRouter(
    prefix="/announcements",
    tags=["announcements"]
)


class AnnouncementCreate(BaseModel):
    """Request body for creating an announcement"""
    message: str
    expiration_date: str
    start_date: Optional[str] = None


class AnnouncementUpdate(BaseModel):
    """Request body for updating an announcement"""
    message: Optional[str] = None
    expiration_date: Optional[str] = None
    start_date: Optional[str] = None


def get_authenticated_teacher(x_username: Optional[str] = Header(None)):
    """
    Dependency to verify teacher authentication.
    
    Args:
        x_username: Teacher username from X-Username header
        
    Returns:
        Teacher document if authentication succeeds
        
    Raises:
        HTTPException: 401 if user is not authenticated or not a valid teacher
    """
    if not x_username:
        raise HTTPException(status_code=401, detail="Authentication required")

    teacher = teachers_collection.find_one({"_id": x_username})
    if not teacher:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    return teacher


@router.get("", response_model=List[Dict[str, Any]])
def get_active_announcements() -> List[Dict[str, Any]]:
    """
    Get all currently active announcements.
    
    Returns only announcements where start_date <= now <= expiration_date.
    
    Returns:
        List of active announcement objects with id, message, dates, and creator info
    """
    now = datetime.now()
    
    announcements = []
    for ann in announcements_collection.find():
        ann.pop('_id', None)
        
        try:
            start_dt = datetime.fromisoformat(ann.get('start_date', '1970-01-01T00:00:00'))
            expiration_dt = datetime.fromisoformat(ann.get('expiration_date', '9999-12-31T23:59:59'))
            
            if start_dt <= now <= expiration_dt:
                announcements.append(ann)
        except ValueError:
            continue
    
    return announcements


@router.get("/admin/all")
def get_all_announcements(x_username: Optional[str] = Header(None)) -> List[Dict[str, Any]]:
    """
    Get all announcements for admin/management interface (requires authentication).
    
    Returns announcements regardless of active status for teachers to manage.
    
    Args:
        x_username: Authenticated teacher username (via X-Username header)
        
    Returns:
        List of all announcement objects
        
    Raises:
        401: If user is not authenticated or not a valid teacher
    """
    # Verify authentication
    if not x_username:
        raise HTTPException(status_code=401, detail="Authentication required")

    teacher = teachers_collection.find_one({"_id": x_username})
    if not teacher:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    announcements = []
    for ann in announcements_collection.find():
        ann.pop('_id', None)
        announcements.append(ann)
    
    return announcements


@router.post("")
def create_announcement(
    announcement: AnnouncementCreate,
    x_username: Optional[str] = Header(None)
) -> Dict[str, Any]:
    """
    Create a new announcement (requires teacher authentication).
    
    Args:
        announcement: AnnouncementCreate object with message, expiration_date, and optional start_date
        x_username: Authenticated teacher username (via X-Username header)
        
    Returns:
        {"message": "Announcement created successfully", "id": "<announcement_id>"}
        
    Raises:
        401: If user is not authenticated or not a valid teacher
        400: If date format is invalid or start_date > expiration_date
    """
    # Verify authentication
    if not x_username:
        raise HTTPException(status_code=401, detail="Authentication required")

    teacher = teachers_collection.find_one({"_id": x_username})
    if not teacher:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Validate dates
    try:
        exp_dt = datetime.fromisoformat(announcement.expiration_date)
        start_date = announcement.start_date or datetime.now().isoformat()
        start_dt = datetime.fromisoformat(start_date)
        
        if start_dt > exp_dt:
            raise ValueError("Start date must be before expiration date")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid date format: {str(e)}")

    # Create announcement
    new_announcement = {
        "id": str(ObjectId()),
        "message": announcement.message,
        "start_date": start_date,
        "expiration_date": announcement.expiration_date,
        "created_by": x_username,
        "created_at": datetime.now().isoformat()
    }

    result = announcements_collection.insert_one(new_announcement)
    new_announcement['_id'] = result.inserted_id

    return {"message": "Announcement created successfully", "id": new_announcement['id']}


@router.put("/{announcement_id}")
def update_announcement(
    announcement_id: str,
    announcement: AnnouncementUpdate,
    x_username: Optional[str] = Header(None)
) -> Dict[str, Any]:
    """
    Update an announcement (requires teacher authentication).
    
    Args:
        announcement_id: ID of announcement to update
        announcement: AnnouncementUpdate object with optional message and dates
        x_username: Authenticated teacher username (via X-Username header)
        
    Returns:
        {"message": "Announcement updated successfully"}
        
    Raises:
        401: If user is not authenticated or not a valid teacher
        404: If announcement not found
        400: If no fields to update or date validation fails
    """
    # Verify authentication
    if not x_username:
        raise HTTPException(status_code=401, detail="Authentication required")

    teacher = teachers_collection.find_one({"_id": x_username})
    if not teacher:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Find announcement
    existing = announcements_collection.find_one({"id": announcement_id})
    if not existing:
        raise HTTPException(status_code=404, detail="Announcement not found")

    # Prepare update data
    update_data = {}
    if announcement.message is not None:
        update_data['message'] = announcement.message
    if announcement.expiration_date is not None:
        update_data['expiration_date'] = announcement.expiration_date
    if announcement.start_date is not None:
        update_data['start_date'] = announcement.start_date

    if not update_data:
        raise HTTPException(status_code=400, detail="No fields to update")

    # Validate dates if updating them
    if 'start_date' in update_data or 'expiration_date' in update_data:
        try:
            start_dt_str = update_data.get('start_date', existing.get('start_date'))
            exp_dt_str = update_data.get('expiration_date', existing.get('expiration_date'))
            
            start_dt = datetime.fromisoformat(start_dt_str)
            exp_dt = datetime.fromisoformat(exp_dt_str)
            
            if start_dt > exp_dt:
                raise ValueError("Start date must be before expiration date")
        except ValueError as e:
            raise HTTPException(status_code=400, detail=f"Invalid date format: {str(e)}")

    # Update announcement
    result = announcements_collection.update_one(
        {"id": announcement_id},
        {"$set": update_data}
    )

    if result.modified_count == 0:
        raise HTTPException(status_code=500, detail="Failed to update announcement")

    return {"message": "Announcement updated successfully"}


@router.delete("/{announcement_id}")
def delete_announcement(
    announcement_id: str,
    x_username: Optional[str] = Header(None)
) -> Dict[str, Any]:
    """
    Delete an announcement (requires teacher authentication).
    
    Args:
        announcement_id: ID of announcement to delete
        x_username: Authenticated teacher username (via X-Username header)
        
    Returns:
        {"message": "Announcement deleted successfully"}
        
    Raises:
        401: If user is not authenticated or not a valid teacher
        404: If announcement not found
    """
    # Verify authentication
    if not x_username:
        raise HTTPException(status_code=401, detail="Authentication required")

    teacher = teachers_collection.find_one({"_id": x_username})
    if not teacher:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Find and delete announcement
    result = announcements_collection.delete_one({"id": announcement_id})

    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Announcement not found")

    return {"message": "Announcement deleted successfully"}
