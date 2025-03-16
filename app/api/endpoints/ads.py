from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api import deps
from app.crud.ad import ad_crud
from app.schemas.ad import AdResponse, AdWithFreelancerResponse

router = APIRouter()

@router.get("/{ad_id}", response_model=AdWithFreelancerResponse)
def get_ad_with_freelancer(
    ad_id: str,
    db: Session = Depends(deps.get_db)
):
    """Get ad details with freelancer information"""
    ad = ad_crud.get_by_id(db, ad_id=ad_id)
    if not ad:
        raise HTTPException(status_code=404, detail="Ad not found")
    
    # Eager load the freelancer relationship
    db.refresh(ad)
    return ad

@router.get("/freelancer/{freelancer_id}", response_model=list[AdResponse])
def get_ads_by_freelancer(
    freelancer_id: str,
    db: Session = Depends(deps.get_db)
):
    """Get all ads for a specific freelancer"""
    return ad_crud.get_by_freelancer(db, freelancer_id=freelancer_id) 