"""
Endpoints for managing announcements in the High School Management System API
"""

from fastapi import APIRouter, HTTPException, Query
from typing import Dict, Any, List, Optional
from datetime import datetime
from bson import ObjectId

from ..database import announcements_collection, teachers_collection

router = APIRouter(
    prefix="/announcements",
    tags=["announcements"]
)


@router.get("", response_model=List[Dict[str, Any]])
def get_active_announcements() -> List[Dict[str, Any]]:
    """Get all currently active announcements"""
    now = datetime.now().isoformat()
    
    # Find announcements that are active (start_date <= now <= expiration_date)
    announcements = []
    for ann in announcements_collection.find():
        ann_id = ann.pop('_id', None)
        
        # Check if announcement is active
        start_date = ann.get('start_date', '1970-01-01T00:00:00')
        expiration_date = ann.get('expiration_date', '9999-12-31T23:59:59')
        
        if start_date <= now <= expiration_date:
            ann['id'] = ann.get('id', str(ann_id))
            announcements.append(ann)
    
    return announcements


@router.get("/admin/all")
def get_all_announcements(username: Optional[str] = Query(None)) -> List[Dict[str, Any]]:
    """Get all announcements for admin/management (requires authentication)"""
    # Verify user is authenticated and has permission
    if not username:
        raise HTTPException(
            status_code=401, detail="Authentication required")

    teacher = teachers_collection.find_one({"_id": username})
    if not teacher:
        raise HTTPException(
            status_code=401, detail="Invalid credentials")

    # Return all announcements
    announcements = []
    for ann in announcements_collection.find():
        ann.pop('_id', None)
        announcements.append(ann)
    
    return announcements


@router.post("")
def create_announcement(
    message: str,
    expiration_date: str,
    start_date: Optional[str] = None,
    username: Optional[str] = Query(None)
) -> Dict[str, Any]:
    """Create a new announcement (requires teacher authentication)"""
    # Verify authentication
    if not username:
        raise HTTPException(
            status_code=401, detail="Authentication required")

    teacher = teachers_collection.find_one({"_id": username})
    if not teacher:
        raise HTTPException(
            status_code=401, detail="Invalid credentials")

    # Validate dates
    try:
        exp_dt = datetime.fromisoformat(expiration_date)
        if start_date:
            start_dt = datetime.fromisoformat(start_date)
            if start_dt > exp_dt:
                raise ValueError("Start date must be before expiration date")
        else:
            start_date = datetime.now().isoformat()
    except ValueError as e:
        raise HTTPException(
            status_code=400, detail=f"Invalid date format: {str(e)}")

    # Create announcement
    announcement = {
        "id": str(ObjectId()),
        "message": message,
        "start_date": start_date,
        "expiration_date": expiration_date,
        "created_by": username,
        "created_at": datetime.now().isoformat()
    }

    result = announcements_collection.insert_one(announcement)
    announcement['_id'] = result.inserted_id

    return {"message": "Announcement created successfully", "id": announcement['id']}


@router.put("/{announcement_id}")
def update_announcement(
    announcement_id: str,
    message: Optional[str] = None,
    expiration_date: Optional[str] = None,
    start_date: Optional[str] = None,
    username: Optional[str] = Query(None)
) -> Dict[str, Any]:
    """Update an announcement (requires teacher authentication)"""
    # Verify authentication
    if not username:
        raise HTTPException(
            status_code=401, detail="Authentication required")

    teacher = teachers_collection.find_one({"_id": username})
    if not teacher:
        raise HTTPException(
            status_code=401, detail="Invalid credentials")

    # Find announcement
    announcement = announcements_collection.find_one({"id": announcement_id})
    if not announcement:
        raise HTTPException(
            status_code=404, detail="Announcement not found")

    # Prepare update data
    update_data = {}
    if message is not None:
        update_data['message'] = message
    if expiration_date is not None:
        update_data['expiration_date'] = expiration_date
    if start_date is not None:
        update_data['start_date'] = start_date

    if not update_data:
        raise HTTPException(
            status_code=400, detail="No fields to update")

    # Update announcement
    result = announcements_collection.update_one(
        {"id": announcement_id},
        {"$set": update_data}
    )

    if result.modified_count == 0:
        raise HTTPException(
            status_code=500, detail="Failed to update announcement")

    return {"message": "Announcement updated successfully"}


@router.delete("/{announcement_id}")
def delete_announcement(
    announcement_id: str,
    username: Optional[str] = Query(None)
) -> Dict[str, Any]:
    """Delete an announcement (requires teacher authentication)"""
    # Verify authentication
    if not username:
        raise HTTPException(
            status_code=401, detail="Authentication required")

    teacher = teachers_collection.find_one({"_id": username})
    if not teacher:
        raise HTTPException(
            status_code=401, detail="Invalid credentials")

    # Find and delete announcement
    result = announcements_collection.delete_one({"id": announcement_id})

    if result.deleted_count == 0:
        raise HTTPException(
            status_code=404, detail="Announcement not found")

    return {"message": "Announcement deleted successfully"}
