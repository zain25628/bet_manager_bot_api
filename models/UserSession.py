from models.DB import Base
from sqlalchemy.orm import relationship
import sqlalchemy as sa


class UserSession(Base):
    __tablename__ = "user_sessions"

    user_id = sa.Column(
        sa.BigInteger,
        sa.ForeignKey("users.user_id", ondelete="CASCADE"),
        primary_key=True,
    )
    country_community_platform_id = sa.Column(
        sa.BigInteger,
        sa.ForeignKey("country_community_platforms.id", ondelete="CASCADE"),
    )
    group_id = sa.Column(sa.BigInteger)
    session_type = sa.Column(sa.String)
    last_active = sa.Column(sa.DateTime)
    created_at = sa.Column(sa.DateTime)

    user = relationship("User", back_populates="sessions")
    country_community_platform = relationship(
        "CountryCommunityPlatform", back_populates="sessions"
    )
