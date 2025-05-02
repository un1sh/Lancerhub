from sqlalchemy.orm import Session, joinedload
from fastapi import HTTPException, status
from typing import Optional, List
from statistics import mean

from app.crud.base import CRUDBase
from app.models.review import Review
from app.models.booking import Booking, BookingStatus
from app.models.user import User
from app.schemas.review import ReviewCreate, ReviewUpdate
from app.utils.logger import logger
from app.models.ad import Ad

class CRUDReview(CRUDBase[Review, ReviewCreate, ReviewUpdate]):
    def get_by_booking_and_user(self, db: Session, *, booking_id: int, user_id: int) -> Optional[Review]:
        """Check if a review exists for a given booking by a specific user."""
        logger.info("Checking for existing review", extra={
            "booking_id": booking_id,
            "user_id": user_id
        })
        return db.query(Review).filter(Review.booking_id == booking_id, Review.user_id == user_id).first()

    def get_reviews_for_ad_with_stats(self, db: Session, *, ad_id: int) -> dict:
        """Get reviews for a specific ad, calculate stats, and return structured data."""
        logger.info("Getting reviews and stats for ad_id", extra={"ad_id": ad_id})
        
        # Fetch reviews, eagerly loading the user
        reviews = (
            db.query(Review)
            .filter(Review.ad_id == ad_id)
            .options(joinedload(Review.user)) # Eager load user
            .all()
        )
        logger.info("Fetched reviews for ad", extra={"ad_id": ad_id, "review_count": len(reviews)})

        # Calculate stats
        total_ratings = len(reviews)
        average_rating = 0.0
        if total_ratings > 0:
            ratings = [review.rating for review in reviews]
            average_rating = round(mean(ratings), 2) # Calculate average and round
            logger.info("Calculated ad ratings stats", extra={
                "ad_id": ad_id,
                "total_ratings": total_ratings,
                "average_rating": average_rating
            })
        
        return {
            "total_ratings": total_ratings,
            "average_rating": average_rating,
            "reviews": reviews # Return the ORM objects
        }

    def create(self, db: Session, *, obj_in: ReviewCreate, user: User) -> Review:
        """Create a new review."""
        logger.info("Attempting to create review", extra={
            "booking_id": obj_in.booking_id,
            "user_id": user.id,
            "rating": obj_in.rating
        })
        
        # 1. Check if booking exists and belongs to the user
        booking = db.query(Booking).filter(Booking.id == obj_in.booking_id, Booking.user_id == user.id).first()
        if not booking:
            logger.warning("Booking not found or does not belong to user", extra={
                "booking_id": obj_in.booking_id,
                "user_id": user.id
            })
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found or you are not the client for this booking.")

        # 2. Check if booking status is 'completed'
        if booking.status != BookingStatus.completed:
            logger.warning("Attempted to review non-completed booking", extra={
                "booking_id": obj_in.booking_id,
                "booking_status": booking.status.value
            })
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You can only review completed bookings.")

        # 3. Check if the user has already reviewed this booking
        existing_review = self.get_by_booking_and_user(db=db, booking_id=obj_in.booking_id, user_id=user.id)
        if existing_review:
            logger.warning("Review already exists for this booking by user", extra={
                "booking_id": obj_in.booking_id,
                "user_id": user.id
            })
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You have already reviewed this booking.")

        # Prepare review data
        review_data = obj_in.dict()
        # Convert HttpUrl to string if present
        if review_data.get("image_url"):
            review_data["image_url"] = str(review_data["image_url"])
            
        review_data["user_id"] = user.id
        review_data["ad_id"] = booking.ad_id # Get ad_id from the booking
        
        logger.info("Creating review object", extra=review_data)
        
        db_obj = Review(**review_data)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        logger.info("Review created successfully", extra={"review_id": db_obj.id})
        return db_obj

    def update(self, db: Session, *, db_obj: Review, obj_in: ReviewUpdate, user: User) -> Review:
        """Update an existing review.
           Ensures the user owns the review.
        """
        logger.info("Attempting to update review", extra={
            "review_id": db_obj.id,
            "user_id": user.id
        })
        
        # Check if the current user owns the review
        if db_obj.user_id != user.id:
            logger.warning("Unauthorized attempt to update review", extra={
                "review_id": db_obj.id,
                "user_id": user.id,
                "owner_id": db_obj.user_id
            })
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not have permission to update this review.")

        # Proceed with the update using the base class method
        logger.info("Updating review fields", extra=obj_in.dict(exclude_unset=True))
        updated_review = super().update(db, db_obj=db_obj, obj_in=obj_in)
        logger.info("Review updated successfully", extra={"review_id": updated_review.id})
        return updated_review

    def remove_review(self, db: Session, *, review_id: int, user: User) -> Review:
        """Remove a review.
           Ensures the user owns the review before deletion.
        """
        logger.info("Attempting to remove review", extra={
            "review_id": review_id,
            "user_id": user.id
        })
        
        db_obj = self.get(db=db, id=review_id)
        if not db_obj:
            logger.warning("Review not found for deletion", extra={"review_id": review_id})
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found.")
        
        # Check if the current user owns the review
        if db_obj.user_id != user.id:
            logger.warning("Unauthorized attempt to delete review", extra={
                "review_id": db_obj.id,
                "user_id": user.id,
                "owner_id": db_obj.user_id
            })
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not have permission to delete this review.")
        
        logger.info("Removing review", extra={"review_id": review_id})
        removed_review = super().remove(db, id=review_id)
        logger.info("Review removed successfully", extra={"review_id": review_id})
        return removed_review

    def get_freelancer_ratings(self, db: Session, *, freelancer_id: int) -> dict:
        """Get all reviews for a freelancer, calculate stats (including distribution), and return structured data."""
        logger.info("Getting ratings for freelancer", extra={"freelancer_id": freelancer_id})

        # 1. Find all ad IDs for the freelancer
        ad_ids = db.query(Ad.id).filter(Ad.freelancer_id == freelancer_id).all()
        ad_ids = [ad_id[0] for ad_id in ad_ids] # Extract IDs from tuples

        if not ad_ids:
            logger.info("No ads found for freelancer, returning empty ratings", extra={"freelancer_id": freelancer_id})
            return {"total_ratings": 0, "average_rating": 0.0, "rating_distribution": {"5": 0, "4": 0, "3": 0, "2": 0, "1": 0}, "reviews": []}

        logger.info("Found ad IDs for freelancer", extra={"freelancer_id": freelancer_id, "ad_ids": ad_ids})

        # 2. Fetch all reviews for those ad IDs, eagerly loading the user
        reviews = (
            db.query(Review)
            .filter(Review.ad_id.in_(ad_ids))
            .options(joinedload(Review.user)) 
            .order_by(Review.created_at.desc()) # Optional: Order reviews, newest first
            .all()
        )
        logger.info("Fetched reviews for freelancer ads", extra={"freelancer_id": freelancer_id, "review_count": len(reviews)})

        # 3. Calculate stats
        total_ratings = len(reviews)
        average_rating = 0.0
        rating_distribution = {"5": 0, "4": 0, "3": 0, "2": 0, "1": 0}

        if total_ratings > 0:
            ratings = []
            for review in reviews:
                rating = int(round(review.rating)) # Round to nearest int for distribution keys
                ratings.append(review.rating) # Keep original for average
                if 1 <= rating <= 5:
                    rating_distribution[str(rating)] += 1
                else:
                    logger.warning("Review found with out-of-bounds rating", extra={"review_id": review.id, "rating": review.rating})
            
            average_rating = round(mean(ratings), 2) 
            logger.info("Calculated ratings stats", extra={
                "freelancer_id": freelancer_id,
                "total_ratings": total_ratings,
                "average_rating": average_rating,
                "distribution": rating_distribution
            })
        
        return {
            "total_ratings": total_ratings,
            "average_rating": average_rating,
            "rating_distribution": rating_distribution, # Add distribution
            "reviews": reviews # Keep the list of review objects
        }

review_crud = CRUDReview(Review) 