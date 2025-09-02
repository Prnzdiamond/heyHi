from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, String, Integer, Column, Text, Boolean, JSON
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(255), nullable=False, unique=True)
    phone = Column(String(15), nullable=False, unique=True)
    user_tag = Column(String(50), nullable=False, unique=True)
    first_name = Column(String(225), nullable=False)
    last_name = Column(String(225), nullable=False)
    profile_pic = Column(String(255), nullable=True)
    password = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    sent_requests = relationship(
        "FriendRequest", foreign_keys="FriendRequest.sender_id", back_populates="sender")
    received_requests = relationship(
        "FriendRequest", foreign_keys="FriendRequest.receiver_id", back_populates="receiver")
    messages_sent = relationship(
        "Message", foreign_keys="Message.sender_id", back_populates="sender")
    messages_received = relationship(
        "Message", foreign_keys="Message.receiver_id", back_populates="receiver")

    __table_args__ = {"mysql_engine": "InnoDB"}


class FriendRequest(Base):
    __tablename__ = "friend_requests"

    id = Column(Integer, primary_key=True, index=True)
    sender_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    receiver_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    # pending, accepted, rejected
    status = Column(String(20), default="pending")
    created_at = Column(DateTime, default=datetime.utcnow())

    # Relationships
    sender = relationship("User", foreign_keys=[
                          sender_id], back_populates="sent_requests")
    receiver = relationship("User", foreign_keys=[
                            receiver_id], back_populates="received_requests")

    __table_args__ = {"mysql_engine": "InnoDB"}

# Message Model


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    sender_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    receiver_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    delivered = Column(Boolean, default=False)

    # Relationships
    sender = relationship("User", foreign_keys=[
                          sender_id], back_populates="messages_sent")
    receiver = relationship("User", foreign_keys=[
                            receiver_id], back_populates="messages_received")

    __table_args__ = {"mysql_engine": "InnoDB"}


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    user1_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    user2_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    messages = Column(JSON, default=[])  # Stores messages in JSON format
    updated_at = Column(DateTime, default=datetime.utcnow,
                        onupdate=datetime.utcnow)

    # Relationships
    user1 = relationship("User", foreign_keys=[user1_id])
    user2 = relationship("User", foreign_keys=[user2_id])

    __table_args__ = {"mysql_engine": "InnoDB"}
