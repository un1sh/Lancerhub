from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from app.api import deps
from app.schemas.review import ReviewCreate, ReviewUpdate, ReviewResponse
from app.schemas.ad import AdRatingsResponse
from app.crud.review import review_crud
from app.models.user import User
from app.utils.logger import logger

router = APIRouter()

@router.get("/booking/{booking_id}/my-review", response_model=ReviewResponse)
def check_existing_review(
    booking_id: int,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user)
) -> ReviewResponse:
    """Check if the current user has already submitted a review for a specific booking."""
    logger.info("API: Checking for existing review", extra={
        "booking_id": booking_id,
        "user_id": current_user.id
    })
    review = review_crud.get_by_booking_and_user(db=db, booking_id=booking_id, user_id=current_user.id)
    if not review:
        logger.info("API: No review found for booking by user", extra={
            "booking_id": booking_id,
            "user_id": current_user.id
        })
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found for this booking by the current user.")
    logger.info("API: Found existing review", extra={"review_id": review.id})
    return review

@router.post("", status_code=status.HTTP_201_CREATED, response_model=ReviewResponse)
def submit_review(
    review_in: ReviewCreate,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user)
) -> ReviewResponse:
    """
    Submit a new review for a booking.
    Requires the booking to be completed and not previously reviewed by the user.
    """
    logger.info("API: Received request to submit review", extra={
        "booking_id": review_in.booking_id,
        "user_id": current_user.id
    })
    # CRUD create handles validation (booking exists, belongs to user, completed, not reviewed)
    try:
        created_review = review_crud.create(db=db, obj_in=review_in, user=current_user)
        logger.info("API: Review submitted successfully", extra={"review_id": created_review.id})
        return created_review
    except HTTPException as e: # Re-raise HTTPExceptions from CRUD
        raise e
    except Exception as e:
        logger.error("API: Unexpected error submitting review", exc_info=True, extra={
            "booking_id": review_in.booking_id,
            "user_id": current_user.id
        })
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="An unexpected error occurred.")

@router.put("/{review_id}", response_model=ReviewResponse)
def update_review(
    review_id: int,
    review_in: ReviewUpdate,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user)
) -> ReviewResponse:
    """
    Update an existing review. Only the owner of the review can update it.
    """
    logger.info("API: Received request to update review", extra={
        "review_id": review_id,
        "user_id": current_user.id
    })
    
    # Get the existing review
    db_review = review_crud.get(db=db, id=review_id)
    if not db_review:
        logger.warning("API: Review not found for update", extra={"review_id": review_id})
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found.")

    # CRUD update handles ownership check and update
    try:
        updated_review = review_crud.update(db=db, db_obj=db_review, obj_in=review_in, user=current_user)
        logger.info("API: Review updated successfully", extra={"review_id": updated_review.id})
        return updated_review
    except HTTPException as e: # Re-raise HTTPExceptions from CRUD
        raise e
    except Exception as e:
        logger.error("API: Unexpected error updating review", exc_info=True, extra={
            "review_id": review_id,
            "user_id": current_user.id
        })
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="An unexpected error occurred.")

@router.delete("/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_review(
    review_id: int,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user)
):
    """
    Delete an existing review. Only the owner of the review can delete it.
    Returns 204 No Content on successful deletion.
    """
    logger.info("API: Received request to delete review", extra={
        "review_id": review_id,
        "user_id": current_user.id
    })
    
    # CRUD remove_review handles validation (existence, ownership)
    try:
        review_crud.remove_review(db=db, review_id=review_id, user=current_user)
        logger.info("API: Review deleted successfully", extra={"review_id": review_id})
        # No content to return on successful deletion
        return None 
    except HTTPException as e: # Re-raise HTTPExceptions from CRUD
        raise e
    except Exception as e:
        logger.error("API: Unexpected error deleting review", exc_info=True, extra={
            "review_id": review_id,
            "user_id": current_user.id
        })
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="An unexpected error occurred.")

@router.get("", response_model=AdRatingsResponse)
def get_reviews_for_ad(
    ad_id: int = Query(..., description="The ID of the ad to fetch reviews for"),
    db: Session = Depends(deps.get_db)
    # Pagination removed as we fetch all to calculate stats
) -> AdRatingsResponse:
    """
    Get all reviews and rating statistics for a specific ad. Public endpoint.
    """
    logger.info("API: Getting reviews and stats for ad", extra={"ad_id": ad_id})
    
    # Optional: Check if ad exists first?
    # ad = ad_crud.get(db=db, id=ad_id) 
    # if not ad: raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ad not found.")
    
    # Call the CRUD method to get reviews and stats (returns a dict)
    ratings_data = review_crud.get_reviews_for_ad_with_stats(db=db, ad_id=ad_id)
    
    # Pydantic will validate and convert the dictionary
    logger.info("API: Returning ratings data for ad", extra={
        "ad_id": ad_id,
        "total_ratings": ratings_data["total_ratings"],
        "average_rating": ratings_data["average_rating"]
    })
    return ratings_data 