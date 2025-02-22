# from fastapi import APIRouter, Header, HTTPException, Request
# from typing import Optional
# from svix.webhooks import Webhook, WebhookVerificationError
# import os
# import json
# from app.models.user import User
# from app.db.session import SessionLocal

# router = APIRouter()

# @router.post("")
# async def handle_webhook(
#     request: Request,
#     svix_id: Optional[str] = Header(None, alias="svix-id"),
#     svix_timestamp: Optional[str] = Header(None, alias="svix-timestamp"),
#     svix_signature: Optional[str] = Header(None, alias="svix-signature")
# ):
#     SIGNING_SECRET = os.getenv("SIGNING_SECRET")
    
#     if not SIGNING_SECRET:
#         raise HTTPException(
#             status_code=500,
#             detail="Error: Please add SIGNING_SECRET from Clerk Dashboard to environment variables"
#         )

#     # Create new Svix instance with secret
#     wh = Webhook(SIGNING_SECRET)

#     # If there are no headers, error out
#     if not all([svix_id, svix_timestamp, svix_signature]):
#         raise HTTPException(
#             status_code=400,
#             detail="Error: Missing Svix headers"
#         )

#     # Get body
#     payload = await request.json()
#     body = json.dumps(payload)

#     # Verify payload with headers
#     try:
#         evt = wh.verify(
#             body,
#             {
#                 "svix-id": svix_id,
#                 "svix-timestamp": svix_timestamp,
#                 "svix-signature": svix_signature,
#             }
#         )
#     except WebhookVerificationError as err:
#         print("Error: Could not verify webhook:", err)
#         raise HTTPException(
#             status_code=400,
#             detail="Error: Verification error"
#         )

#     # Do something with payload
#     # For this guide, log payload to console
#     event_id = evt.get("data", {}).get("id")
#     event_type = evt.get("type")
#     print(f"Received webhook with ID {event_id} and event type of {event_type}")
#     print("Webhook payload:", body)

#     return {"message": "Webhook received"}

# @router.post("/clerk-webhooks")
# async def clerk_webhooks(request: Request):
#     # Get the webhook signature from headers
#     svix_id = request.headers.get("svix-id")
#     svix_timestamp = request.headers.get("svix-timestamp")
#     svix_signature = request.headers.get("svix-signature")
    
#     # Get the webhook body
#     payload = await request.json()
    
#     # Create a new Webhook instance with your webhook secret
#     wh = Webhook(SIGNING_SECRET)
    
#     try:
#         # Verify the webhook signature
#         wh.verify(
#             await request.body(),
#             {
#                 "svix-id": svix_id,
#                 "svix-timestamp": svix_timestamp,
#                 "svix-signature": svix_signature,
#             },
#         )
#     except WebhookVerificationError:
#         raise HTTPException(status_code=400, detail="Webhook verification failed")

#     # Handle different webhook events
#     event_type = payload.get("type")
#     data = payload.get("data", {})
    
#     db = SessionLocal()
#     try:
#         if event_type == "user.created":
#             # Create new user in database
#             user = User(
#                 clerk_id=data["id"],
#                 email=data["email_addresses"][0]["email_address"],
#                 first_name=data.get("first_name"),
#                 last_name=data.get("last_name"),
#                 username=data.get("username"),
#                 profile_image_url=data.get("profile_image_url")
#             )
#             db.add(user)
#             db.commit()
            
#         elif event_type == "user.updated":
#             # Update existing user
#             user = db.query(User).filter(User.clerk_id == data["id"]).first()
#             if user:
#                 user.email = data["email_addresses"][0]["email_address"]
#                 user.first_name = data.get("first_name")
#                 user.last_name = data.get("last_name")
#                 user.username = data.get("username")
#                 user.profile_image_url = data.get("profile_image_url")
#                 db.commit()
                
#         elif event_type == "user.deleted":
#             # Delete user from database
#             user = db.query(User).filter(User.clerk_id == data["id"]).first()
#             if user:
#                 db.delete(user)
#                 db.commit()
    
#     finally:
#         db.close()
    
#     return {"status": "success"}