from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.auth import get_current_user
from app.database import SessionLocal, db_conn
from app.models import FriendRequest, User
from app.schemas import FriendRequestCreate, FriendRequestResponse, UserResponse
from app.websocket import manager

router = APIRouter(prefix="/friends", tags=["friend"])


@router.post("/send-request", response_model=FriendRequestResponse)
def sendFriendRequest(
    request_data: FriendRequestCreate,
    db: Session = Depends(db_conn),
    current_user: User = Depends(get_current_user)
):

    reciever = db.query(User).filter(
        User.id == request_data.reciever_id, User.id != current_user.id).first()
    if not reciever:
        raise HTTPException(status_code=404, detail="Reciever not found")

    existing_request = db.query(FriendRequest).filter(
        (FriendRequest.sender_id == current_user.id) &
        (FriendRequest.receiver_id == request_data.reciever_id)
    ).first()

    if existing_request:
        raise HTTPException(
            status_code=409, detail="Friend request already sent")

    new_request = FriendRequest(
        sender_id=current_user.id,
        receiver_id=request_data.reciever_id,
        status="pending"
    )

    db.add(new_request)
    db.commit()
    db.refresh(new_request)

    return new_request


@router.get("/accept-request/{request_id}")
def accept_request(
    request_id: int,
    accepted_request: bool,
    db: Session = Depends(db_conn),
    current_user: User = Depends(get_current_user)
):
    # fetch the request via id
    request = db.query(FriendRequest).filter(
        FriendRequest.id == request_id, FriendRequest.receiver_id == current_user.id).first()
    if not request:
        raise HTTPException(status_code=404, detail="Request not found")

    if accepted_request:
        request.status = "accepted"
    else:
        request.status = "rejected"
        db.delete(request)

    db.commit()

    return {"message": f"Request has been {'accepted'if accepted_request else 'rejected'}"}


@router.get("/friend-requests/sent", response_model=list[UserResponse])
def sent_friend_request_list(
    db: Session = Depends(db_conn),
    current_user: User = Depends(get_current_user)
):
    # Fetch only the sent friend requests
    friend_requests = db.query(FriendRequest).filter(
        FriendRequest.sender_id == current_user.id).all()

    if not friend_requests:
        raise HTTPException(
            status_code=404, detail="No sent friend requests found")

    # Extract the receiver (the person they sent a request to)
    friend_request_list = [fr.receiver for fr in friend_requests]

    return friend_request_list


@router.get("/friend-requests/received", response_model=list[UserResponse])
def received_friend_request_list(
    db: Session = Depends(db_conn),
    current_user: User = Depends(get_current_user)
):
    # Fetch only the received friend requests
    friend_requests = db.query(FriendRequest).filter(
        FriendRequest.receiver_id == current_user.id).all()

    if not friend_requests:
        raise HTTPException(
            status_code=404, detail="No received friend requests found")

    # Extract the sender (the person who sent the request)
    friend_request_list = [fr.sender for fr in friend_requests]

    return friend_request_list


@router.get("/friends-list", response_model=list[UserResponse])
def friends(
    db: Session = Depends(db_conn),
    current_user: User = Depends(get_current_user)
):

    friends = db.query(FriendRequest).filter(
        ((FriendRequest.sender_id == current_user.id) |
         (FriendRequest.receiver_id == current_user.id)),
        (FriendRequest.status == "accepted")).all()

    friend_list = [friend.receiver if friend.sender_id ==
                   current_user.id else friend.sender for friend in friends]

    return friend_list


@router.get("/online", response_model=list[UserResponse])
async def get_online_friends(user: User = Depends(get_current_user), db: Session = Depends(db_conn)):

    # Get all accepted friend requests where the user is either sender or receiver
    friends = db.query(FriendRequest).filter(
        ((FriendRequest.sender_id == user.id) |
         (FriendRequest.receiver_id == user.id)),
        (FriendRequest.status == "accepted")
    ).all()

    # Extract friend IDs (exclude the logged-in user)
    friend_ids = set()
    for friend in friends:
        if friend.sender_id != user.id:
            friend_ids.add(friend.sender_id)
        if friend.receiver_id != user.id:
            friend_ids.add(friend.receiver_id)

    # Get the list of currently online user IDs
    online_users = manager.get_active_users()

    # Filter friends who are online
    online_friends = db.query(User).filter(
        User.id.in_(friend_ids), User.id.in_(online_users)).all()

    # Convert to UserResponse model
    return online_friends
