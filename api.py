from fastapi import FastAPI, HTTPException, Depends
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, Column, Integer, String, Text, Date, Time, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from sqlalchemy.exc import IntegrityError
from typing import Optional, List
from datetime import date, time, datetime
import os

# Database Configuration
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://neondb_owner:npg_1abyo7fxnBtp@ep-withered-smoke-bdl8y5hj.c-8.us-east-2.aws.neon.tech/neondb?sslmode=require",
)

# Normalize Render's postgres:// URL if provided
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg2://", 1)
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://", 1)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# --- SQLAlchemy Models ---

class AppUserDB(Base):
    __tablename__ = "app_user"
    user_id = Column(Integer, primary_key=True, index=True)
    given_name = Column(String(100), nullable=False)
    surname = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    affiliation = Column(String(200), nullable=False)
    country = Column(String(100), nullable=False)
    phone_number = Column(String(50), nullable=False)

class AuthorDB(Base):
    __tablename__ = "author"
    author_id = Column(Integer, ForeignKey("app_user.user_id", ondelete="CASCADE"), primary_key=True)
    orcid = Column(String(50))

class AuthorResearchAreaDB(Base):
    __tablename__ = "author_research_area"
    author_id = Column(Integer, ForeignKey("author.author_id", ondelete="CASCADE"), primary_key=True)
    area_label = Column(String(100), primary_key=True)

class ReviewerDB(Base):
    __tablename__ = "reviewer"
    reviewer_id = Column(Integer, ForeignKey("app_user.user_id", ondelete="CASCADE"), primary_key=True)
    years_experience = Column(Integer, nullable=False)

class ReviewerExpertiseDB(Base):
    __tablename__ = "reviewer_expertise"
    reviewer_id = Column(Integer, ForeignKey("reviewer.reviewer_id", ondelete="CASCADE"), primary_key=True)
    area_label = Column(String(100), primary_key=True)

class ConferenceDB(Base):
    __tablename__ = "conference"
    conference_id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    acronym = Column(String(50), nullable=False)
    description = Column(Text, nullable=False)
    city = Column(String(100), nullable=False)
    country = Column(String(100), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    submission_deadline = Column(Date, nullable=False)
    review_deadline = Column(Date, nullable=False)

class TrackDB(Base):
    __tablename__ = "track"
    track_id = Column(Integer, primary_key=True, index=True)
    conference_id = Column(Integer, ForeignKey("conference.conference_id", ondelete="CASCADE"), nullable=False)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    research_area = Column(String(100), nullable=False)
    coordinator_id = Column(Integer, ForeignKey("reviewer.reviewer_id"), nullable=False)

class ConferenceSessionDB(Base):
    __tablename__ = "conference_session"
    session_id = Column(Integer, primary_key=True, index=True)
    conference_id = Column(Integer, ForeignKey("conference.conference_id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    session_date = Column(Date, nullable=False)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    room_label = Column(String(100), nullable=False)
    chair_id = Column(Integer, ForeignKey("reviewer.reviewer_id"), nullable=False)

class PaperDB(Base):
    __tablename__ = "paper"
    paper_id = Column(Integer, primary_key=True, index=True)
    track_id = Column(Integer, ForeignKey("track.track_id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    abstract = Column(Text, nullable=False)
    submission_date = Column(Date, nullable=False)
    status = Column(String(30), nullable=False)
    session_id = Column(Integer, ForeignKey("conference_session.session_id", ondelete="SET NULL"))

class PaperKeywordDB(Base):
    __tablename__ = "paper_keyword"
    paper_id = Column(Integer, ForeignKey("paper.paper_id", ondelete="CASCADE"), primary_key=True)
    keyword = Column(String(100), primary_key=True)

class PaperAuthorDB(Base):
    __tablename__ = "paper_author"
    paper_id = Column(Integer, ForeignKey("paper.paper_id", ondelete="CASCADE"), primary_key=True)
    author_id = Column(Integer, ForeignKey("author.author_id", ondelete="CASCADE"), primary_key=True)
    author_position = Column(Integer, nullable=False)
    is_corresponding = Column(Boolean, nullable=False, default=False)

class PaperVersionDB(Base):
    __tablename__ = "paper_version"
    paper_id = Column(Integer, ForeignKey("paper.paper_id", ondelete="CASCADE"), primary_key=True)
    version_no = Column(Integer, primary_key=True)
    file_location = Column(String(500), nullable=False)
    uploaded_at = Column(DateTime, nullable=False)
    change_note = Column(Text)

class ReviewDB(Base):
    __tablename__ = "review"
    review_id = Column(Integer, primary_key=True, index=True)
    paper_id = Column(Integer, ForeignKey("paper.paper_id", ondelete="CASCADE"), nullable=False)
    reviewer_id = Column(Integer, ForeignKey("reviewer.reviewer_id", ondelete="CASCADE"), nullable=False)
    overall_score = Column(Integer, nullable=False)
    recommendation = Column(String(20), nullable=False)
    comments_for_authors = Column(Text, nullable=False)
    confidential_comments = Column(Text)
    review_submission_date = Column(Date, nullable=False)

# --- Pydantic Models ---

class UserCreate(BaseModel):
    given_name: str
    surname: str
    email: str
    affiliation: str
    country: str
    phone_number: str
    is_author: bool = False
    orcid: Optional[str] = None
    research_areas: List[str] = []
    is_reviewer: bool = False
    years_experience: Optional[int] = Field(default=0, ge=0)
    expertise_areas: List[str] = []

class UserUpdate(BaseModel):
    given_name: Optional[str] = None
    surname: Optional[str] = None
    email: Optional[str] = None
    affiliation: Optional[str] = None
    country: Optional[str] = None
    phone_number: Optional[str] = None
    is_author: Optional[bool] = None
    orcid: Optional[str] = None
    research_areas: Optional[List[str]] = None
    is_reviewer: Optional[bool] = None
    years_experience: Optional[int] = Field(default=None, ge=0)
    expertise_areas: Optional[List[str]] = None

class PaperAuthorIn(BaseModel):
    author_id: int
    author_position: int = Field(gt=0)
    is_corresponding: bool = False

class PaperVersionIn(BaseModel):
    version_no: int = Field(gt=0)
    file_location: str
    uploaded_at: Optional[datetime] = None
    change_note: Optional[str] = None

class PaperCreate(BaseModel):
    track_id: int
    title: str
    abstract: str
    submission_date: date
    status: str = "submitted"
    session_id: Optional[int] = None
    keywords: List[str] = []
    authors: List[PaperAuthorIn] = []
    initial_version: Optional[PaperVersionIn] = None

class PaperUpdate(BaseModel):
    track_id: Optional[int] = None
    title: Optional[str] = None
    abstract: Optional[str] = None
    submission_date: Optional[date] = None
    status: Optional[str] = None
    session_id: Optional[int] = None
    keywords: Optional[List[str]] = None
    authors: Optional[List[PaperAuthorIn]] = None

class SessionCreate(BaseModel):
    conference_id: int
    title: str
    session_date: date
    start_time: time
    end_time: time
    room_label: str
    chair_id: int

class SessionUpdate(BaseModel):
    conference_id: Optional[int] = None
    title: Optional[str] = None
    session_date: Optional[date] = None
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    room_label: Optional[str] = None
    chair_id: Optional[int] = None

class ReviewCreate(BaseModel):
    paper_id: int
    reviewer_id: int
    overall_score: int = Field(ge=1, le=5)
    recommendation: str
    comments_for_authors: str
    confidential_comments: Optional[str] = None
    review_submission_date: date

class ReviewUpdate(BaseModel):
    overall_score: Optional[int] = Field(default=None, ge=1, le=5)
    recommendation: Optional[str] = None
    comments_for_authors: Optional[str] = None
    confidential_comments: Optional[str] = None
    review_submission_date: Optional[date] = None

# --- FastAPI App ---
app = FastAPI(title="CSCI 341 Conference & Paper Review System")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- Validation Helpers (Part 1 Required Application Checks) ---

def check_no_self_review(db: Session, paper_id: int, reviewer_id: int):
    is_author = (
        db.query(PaperAuthorDB)
        .filter(PaperAuthorDB.paper_id == paper_id, PaperAuthorDB.author_id == reviewer_id)
        .first()
    )
    if is_author:
        raise HTTPException(
            status_code=400,
            detail=f"Self-review rejected: User {reviewer_id} is an author of Paper {paper_id}.",
        )

def check_valid_session_assignment(db: Session, status: str, track_id: int, session_id: Optional[int]):
    if session_id is None:
        return
    if status != "accepted":
        raise HTTPException(
            status_code=400,
            detail=f"Invalid session assignment: Paper status is '{status}', but only 'accepted' papers may be assigned to a session.",
        )
    track = db.query(TrackDB).filter(TrackDB.track_id == track_id).first()
    if not track:
        raise HTTPException(status_code=404, detail=f"Track {track_id} not found.")
    session = db.query(ConferenceSessionDB).filter(ConferenceSessionDB.session_id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found.")
    if track.conference_id != session.conference_id:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid session assignment: Track {track_id} belongs to Conference {track.conference_id}, but Session {session_id} belongs to Conference {session.conference_id}.",
        )

def serialize_user(db: Session, u: AppUserDB):
    author = db.query(AuthorDB).filter(AuthorDB.author_id == u.user_id).first()
    reviewer = db.query(ReviewerDB).filter(ReviewerDB.reviewer_id == u.user_id).first()
    r_areas = [x.area_label for x in db.query(AuthorResearchAreaDB).filter(AuthorResearchAreaDB.author_id == u.user_id).all()]
    e_areas = [x.area_label for x in db.query(ReviewerExpertiseDB).filter(ReviewerExpertiseDB.reviewer_id == u.user_id).all()]
    return {
        "user_id": u.user_id,
        "given_name": u.given_name,
        "surname": u.surname,
        "email": u.email,
        "affiliation": u.affiliation,
        "country": u.country,
        "phone_number": u.phone_number,
        "is_author": author is not None,
        "orcid": author.orcid if author else None,
        "research_areas": r_areas,
        "is_reviewer": reviewer is not None,
        "years_experience": reviewer.years_experience if reviewer else None,
        "expertise_areas": e_areas,
    }

def serialize_paper(db: Session, p: PaperDB):
    keywords = [k.keyword for k in db.query(PaperKeywordDB).filter(PaperKeywordDB.paper_id == p.paper_id).all()]
    authors = (
        db.query(PaperAuthorDB)
        .filter(PaperAuthorDB.paper_id == p.paper_id)
        .order_by(PaperAuthorDB.author_position)
        .all()
    )
    versions = (
        db.query(PaperVersionDB)
        .filter(PaperVersionDB.paper_id == p.paper_id)
        .order_by(PaperVersionDB.version_no.desc())
        .all()
    )
    return {
        "paper_id": p.paper_id,
        "track_id": p.track_id,
        "title": p.title,
        "abstract": p.abstract,
        "submission_date": str(p.submission_date),
        "status": p.status,
        "session_id": p.session_id,
        "keywords": keywords,
        "authors": [
            {
                "author_id": a.author_id,
                "author_position": a.author_position,
                "is_corresponding": a.is_corresponding,
            }
            for a in authors
        ],
        "versions": [
            {
                "version_no": v.version_no,
                "file_location": v.file_location,
                "uploaded_at": v.uploaded_at.isoformat(),
                "change_note": v.change_note,
            }
            for v in versions
        ],
    }

# --- Reference Read-Only Endpoints (Conferences & Tracks) ---

@app.get("/conferences")
def read_conferences(db: Session = Depends(get_db)):
    return db.query(ConferenceDB).order_by(ConferenceDB.conference_id).all()

@app.get("/tracks")
def read_tracks(db: Session = Depends(get_db)):
    return db.query(TrackDB).order_by(TrackDB.track_id).all()

# --- User Routes (with Author & Reviewer Profiles) ---

@app.get("/users")
def read_users(db: Session = Depends(get_db)):
    users = db.query(AppUserDB).order_by(AppUserDB.user_id).all()
    return [serialize_user(db, u) for u in users]

@app.post("/users")
def create_user(user: UserCreate, db: Session = Depends(get_db)):
    try:
        db_user = AppUserDB(
            given_name=user.given_name,
            surname=user.surname,
            email=user.email,
            affiliation=user.affiliation,
            country=user.country,
            phone_number=user.phone_number,
        )
        db.add(db_user)
        db.flush()

        if user.is_author:
            db.add(AuthorDB(author_id=db_user.user_id, orcid=user.orcid))
            for area in set(a.strip() for a in user.research_areas if a.strip()):
                db.add(AuthorResearchAreaDB(author_id=db_user.user_id, area_label=area))

        if user.is_reviewer:
            db.add(ReviewerDB(reviewer_id=db_user.user_id, years_experience=user.years_experience or 0))
            for area in set(a.strip() for a in user.expertise_areas if a.strip()):
                db.add(ReviewerExpertiseDB(reviewer_id=db_user.user_id, area_label=area))

        db.commit()
        db.refresh(db_user)
        return serialize_user(db, db_user)
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Database constraint error: {str(e.orig)}")

@app.put("/users/{user_id}")
def update_user(user_id: int, user: UserUpdate, db: Session = Depends(get_db)):
    db_user = db.query(AppUserDB).filter(AppUserDB.user_id == user_id).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    try:
        for field in ["given_name", "surname", "email", "affiliation", "country", "phone_number"]:
            val = getattr(user, field)
            if val is not None:
                setattr(db_user, field, val)

        if user.is_author is True:
            author = db.query(AuthorDB).filter(AuthorDB.author_id == user_id).first()
            if not author:
                author = AuthorDB(author_id=user_id, orcid=user.orcid)
                db.add(author)
            elif user.orcid is not None:
                author.orcid = user.orcid
            if user.research_areas is not None:
                db.query(AuthorResearchAreaDB).filter(AuthorResearchAreaDB.author_id == user_id).delete()
                for area in set(a.strip() for a in user.research_areas if a.strip()):
                    db.add(AuthorResearchAreaDB(author_id=user_id, area_label=area))
        elif user.is_author is False:
            db.query(AuthorDB).filter(AuthorDB.author_id == user_id).delete()

        if user.is_reviewer is True:
            reviewer = db.query(ReviewerDB).filter(ReviewerDB.reviewer_id == user_id).first()
            if not reviewer:
                reviewer = ReviewerDB(reviewer_id=user_id, years_experience=user.years_experience or 0)
                db.add(reviewer)
            elif user.years_experience is not None:
                reviewer.years_experience = user.years_experience
            if user.expertise_areas is not None:
                db.query(ReviewerExpertiseDB).filter(ReviewerExpertiseDB.reviewer_id == user_id).delete()
                for area in set(a.strip() for a in user.expertise_areas if a.strip()):
                    db.add(ReviewerExpertiseDB(reviewer_id=user_id, area_label=area))
        elif user.is_reviewer is False:
            db.query(ReviewerDB).filter(ReviewerDB.reviewer_id == user_id).delete()

        db.commit()
        return serialize_user(db, db_user)
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Database constraint error: {str(e.orig)}")

@app.delete("/users/{user_id}")
def delete_user(user_id: int, db: Session = Depends(get_db)):
    db_user = db.query(AppUserDB).filter(AppUserDB.user_id == user_id).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    try:
        db.delete(db_user)
        db.commit()
        return {"ok": True}
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Cannot delete user referenced as coordinator/chair: {str(e.orig)}")

# --- Paper Routes (with Authors, Keywords, Versions & Session Validation) ---

@app.get("/papers")
def read_papers(db: Session = Depends(get_db)):
    papers = db.query(PaperDB).order_by(PaperDB.paper_id).all()
    return [serialize_paper(db, p) for p in papers]

@app.post("/papers")
def create_paper(paper: PaperCreate, db: Session = Depends(get_db)):
    check_valid_session_assignment(db, paper.status, paper.track_id, paper.session_id)
    try:
        db_paper = PaperDB(
            track_id=paper.track_id,
            title=paper.title,
            abstract=paper.abstract,
            submission_date=paper.submission_date,
            status=paper.status,
            session_id=paper.session_id,
        )
        db.add(db_paper)
        db.flush()

        for kw in set(k.strip() for k in paper.keywords if k.strip()):
            db.add(PaperKeywordDB(paper_id=db_paper.paper_id, keyword=kw))

        for a in paper.authors:
            db.add(
                PaperAuthorDB(
                    paper_id=db_paper.paper_id,
                    author_id=a.author_id,
                    author_position=a.author_position,
                    is_corresponding=a.is_corresponding,
                )
            )

        if paper.initial_version:
            db.add(
                PaperVersionDB(
                    paper_id=db_paper.paper_id,
                    version_no=paper.initial_version.version_no,
                    file_location=paper.initial_version.file_location,
                    uploaded_at=paper.initial_version.uploaded_at or datetime.utcnow(),
                    change_note=paper.initial_version.change_note,
                )
            )

        db.commit()
        db.refresh(db_paper)
        return serialize_paper(db, db_paper)
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Database constraint error: {str(e.orig)}")

@app.put("/papers/{paper_id}")
def update_paper(paper_id: int, paper: PaperUpdate, db: Session = Depends(get_db)):
    db_paper = db.query(PaperDB).filter(PaperDB.paper_id == paper_id).first()
    if not db_paper:
        raise HTTPException(status_code=404, detail="Paper not found")

    new_status = paper.status if paper.status is not None else db_paper.status
    new_track = paper.track_id if paper.track_id is not None else db_paper.track_id
    new_session = paper.session_id if "session_id" in paper.model_fields_set else db_paper.session_id

    check_valid_session_assignment(db, new_status, new_track, new_session)

    if paper.authors is not None:
        existing_reviewers = {
            r.reviewer_id for r in db.query(ReviewDB).filter(ReviewDB.paper_id == paper_id).all()
        }
        for a in paper.authors:
            if a.author_id in existing_reviewers:
                raise HTTPException(
                    status_code=400,
                    detail=f"Self-review conflict: User {a.author_id} already reviewed Paper {paper_id}.",
                )

    try:
        db_paper.status = new_status
        db_paper.track_id = new_track
        db_paper.session_id = new_session
        if paper.title is not None:
            db_paper.title = paper.title
        if paper.abstract is not None:
            db_paper.abstract = paper.abstract
        if paper.submission_date is not None:
            db_paper.submission_date = paper.submission_date

        if paper.keywords is not None:
            db.query(PaperKeywordDB).filter(PaperKeywordDB.paper_id == paper_id).delete()
            for kw in set(k.strip() for k in paper.keywords if k.strip()):
                db.add(PaperKeywordDB(paper_id=paper_id, keyword=kw))

        if paper.authors is not None:
            db.query(PaperAuthorDB).filter(PaperAuthorDB.paper_id == paper_id).delete()
            for a in paper.authors:
                db.add(
                    PaperAuthorDB(
                        paper_id=paper_id,
                        author_id=a.author_id,
                        author_position=a.author_position,
                        is_corresponding=a.is_corresponding,
                    )
                )

        db.commit()
        return serialize_paper(db, db_paper)
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Database constraint error: {str(e.orig)}")

@app.post("/papers/{paper_id}/versions")
def add_paper_version(paper_id: int, version: PaperVersionIn, db: Session = Depends(get_db)):
    db_paper = db.query(PaperDB).filter(PaperDB.paper_id == paper_id).first()
    if not db_paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    try:
        db.add(
            PaperVersionDB(
                paper_id=paper_id,
                version_no=version.version_no,
                file_location=version.file_location,
                uploaded_at=version.uploaded_at or datetime.utcnow(),
                change_note=version.change_note,
            )
        )
        db.commit()
        return serialize_paper(db, db_paper)
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Version constraint error: {str(e.orig)}")

@app.delete("/papers/{paper_id}/versions/{version_no}")
def delete_paper_version(paper_id: int, version_no: int, db: Session = Depends(get_db)):
    v = (
        db.query(PaperVersionDB)
        .filter(PaperVersionDB.paper_id == paper_id, PaperVersionDB.version_no == version_no)
        .first()
    )
    if not v:
        raise HTTPException(status_code=404, detail="Paper version not found")
    db.delete(v)
    db.commit()
    return {"ok": True}

@app.delete("/papers/{paper_id}")
def delete_paper(paper_id: int, db: Session = Depends(get_db)):
    db_paper = db.query(PaperDB).filter(PaperDB.paper_id == paper_id).first()
    if not db_paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    db.delete(db_paper)
    db.commit()
    return {"ok": True}

# --- Session Routes ---

@app.get("/sessions")
def read_sessions(db: Session = Depends(get_db)):
    return db.query(ConferenceSessionDB).order_by(ConferenceSessionDB.session_id).all()

@app.post("/sessions")
def create_session(session: SessionCreate, db: Session = Depends(get_db)):
    try:
        db_session = ConferenceSessionDB(**session.model_dump())
        db.add(db_session)
        db.commit()
        db.refresh(db_session)
        return db_session
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Session constraint error: {str(e.orig)}")

@app.put("/sessions/{session_id}")
def update_session(session_id: int, session: SessionUpdate, db: Session = Depends(get_db)):
    db_session = db.query(ConferenceSessionDB).filter(ConferenceSessionDB.session_id == session_id).first()
    if not db_session:
        raise HTTPException(status_code=404, detail="Session not found")

    if session.conference_id is not None and session.conference_id != db_session.conference_id:
        assigned_papers = db.query(PaperDB).filter(PaperDB.session_id == session_id).all()
        for p in assigned_papers:
            track = db.query(TrackDB).filter(TrackDB.track_id == p.track_id).first()
            if track and track.conference_id != session.conference_id:
                raise HTTPException(
                    status_code=400,
                    detail=f"Cannot move Session {session_id} to Conference {session.conference_id}: assigned Paper {p.paper_id} belongs to Conference {track.conference_id}.",
                )

    try:
        for key, value in session.model_dump(exclude_unset=True).items():
            setattr(db_session, key, value)
        db.commit()
        db.refresh(db_session)
        return db_session
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Session constraint error: {str(e.orig)}")

@app.delete("/sessions/{session_id}")
def delete_session(session_id: int, db: Session = Depends(get_db)):
    db_session = db.query(ConferenceSessionDB).filter(ConferenceSessionDB.session_id == session_id).first()
    if not db_session:
        raise HTTPException(status_code=404, detail="Session not found")
    db.delete(db_session)
    db.commit()
    return {"ok": True}

# --- Review Routes (with Self-Review Check) ---

@app.get("/reviews")
def read_reviews(db: Session = Depends(get_db)):
    return db.query(ReviewDB).order_by(ReviewDB.review_id).all()

@app.post("/reviews")
def create_review(review: ReviewCreate, db: Session = Depends(get_db)):
    check_no_self_review(db, review.paper_id, review.reviewer_id)
    try:
        db_review = ReviewDB(**review.model_dump())
        db.add(db_review)
        db.commit()
        db.refresh(db_review)
        return db_review
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Review constraint error: {str(e.orig)}")

@app.put("/reviews/{review_id}")
def update_review(review_id: int, review: ReviewUpdate, db: Session = Depends(get_db)):
    db_review = db.query(ReviewDB).filter(ReviewDB.review_id == review_id).first()
    if not db_review:
        raise HTTPException(status_code=404, detail="Review not found")
    try:
        for key, value in review.model_dump(exclude_unset=True).items():
            setattr(db_review, key, value)
        db.commit()
        db.refresh(db_review)
        return db_review
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Review constraint error: {str(e.orig)}")

@app.delete("/reviews/{review_id}")
def delete_review(review_id: int, db: Session = Depends(get_db)):
    db_review = db.query(ReviewDB).filter(ReviewDB.review_id == review_id).first()
    if not db_review:
        raise HTTPException(status_code=404, detail="Review not found")
    db.delete(db_review)
    db.commit()
    return {"ok": True}

# --- Clean Built-in Admin UI at "/" ---
ADMIN_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>Conference & Paper Database</title>
  <style>
    * { box-sizing: border-box; font-family: Tahoma, Arial, sans-serif; border-radius: 0 !important; }
    body { margin: 0; background: #f3f5ef; color: #1e241b; font-size: 13px; }
    .topbar { background: #2e4a21; color: #ffffff; padding: 12px 20px; border-bottom: 3px solid #1d3014; }
    .topbar h1 { margin: 0; font-size: 17px; font-weight: bold; letter-spacing: 0.2px; }
    .wrap { max-width: 1120px; margin: 16px auto; padding: 0 14px; }
    .tabs { border-bottom: 2px solid #2e4a21; margin-bottom: 14px; }
    .tab { background: #dde4d5; border: 1px solid #9aa88d; border-bottom: none; color: #1e241b; padding: 7px 14px; cursor: pointer; font-weight: bold; font-size: 12px; margin-right: 3px; }
    .tab.active { background: #2e4a21; color: #ffffff; border-color: #2e4a21; }
    .msg { padding: 9px 12px; margin-bottom: 12px; border: 1px solid; display: none; font-weight: bold; }
    .msg.err { display: block; background: #fbeaea; border-color: #b53838; color: #7a1c1c; }
    .msg.ok { display: block; background: #e6f2e1; border-color: #3d7a28; color: #1f4712; }
    .layout { display: grid; grid-template-columns: 320px 1fr; gap: 14px; align-items: start; }
    @media (max-width: 820px) { .layout { grid-template-columns: 1fr; } }
    .box { background: #ffffff; border: 1px solid #aebaa3; padding: 12px; }
    .box h2 { margin: 0 0 10px 0; font-size: 14px; background: #e3eadc; color: #223818; padding: 6px 8px; border: 1px solid #c2ccb8; }
    label { display: block; font-size: 12px; font-weight: bold; margin-top: 8px; margin-bottom: 3px; color: #2f382a; }
    input, select, textarea { width: 100%; border: 1px solid #8f9c84; background: #ffffff; color: #111; padding: 5px 6px; font-size: 12px; }
    input:focus, select:focus, textarea:focus { outline: none; border-color: #2e4a21; background: #fafcf8; }
    .row { display: flex; gap: 6px; }
    .row > div { flex: 1; }
    .btn { margin-top: 10px; padding: 6px 12px; border: 1px solid #1d3014; background: #3b5e2b; color: #ffffff; font-weight: bold; font-size: 12px; cursor: pointer; }
    .btn:hover { background: #2e4a21; }
    .btn-sec { margin-top: 6px; padding: 5px 10px; border: 1px solid #8f9c84; background: #eaefe4; color: #1e241b; font-size: 12px; cursor: pointer; }
    .btn-sm { padding: 2px 7px; border: 1px solid #7f8c74; background: #eef2e9; color: #1e241b; font-size: 11px; cursor: pointer; margin-right: 2px; }
    .btn-del { border-color: #a33a3a; background: #f9ecec; color: #801d1d; }
    table { width: 100%; border-collapse: collapse; font-size: 12px; }
    th, td { border: 1px solid #c5cfc0; padding: 6px 7px; text-align: left; vertical-align: top; }
    th { background: #e3eadc; color: #1e2d16; font-weight: bold; }
    tr:nth-child(even) td { background: #f8faf6; }
    .tag { display: inline-block; padding: 1px 5px; background: #e3eadc; border: 1px solid #aebaa3; font-size: 11px; }
    .panel { display: none; }
    .panel.active { display: block; }
  </style>
</head>
<body>
  <div class="topbar">
    <h1>Conference &amp; Paper Review Management</h1>
  </div>

  <div class="wrap">
    <div id="banner" class="msg"></div>

    <div class="tabs">
      <button class="tab active" onclick="showTab('users', this)">Users</button>
      <button class="tab" onclick="showTab('papers', this)">Papers</button>
      <button class="tab" onclick="showTab('reviews', this)">Reviews</button>
      <button class="tab" onclick="showTab('sessions', this)">Sessions</button>
    </div>

    <!-- USERS -->
    <div id="panel-users" class="panel active">
      <div class="layout">
        <div class="box">
          <h2 id="user-form-title">Add User</h2>
          <input type="hidden" id="u-id" />
          <div class="row">
            <div><label>Given Name</label><input id="u-given" /></div>
            <div><label>Surname</label><input id="u-sur" /></div>
          </div>
          <label>Email</label><input id="u-email" />
          <div class="row">
            <div><label>Affiliation</label><input id="u-aff" /></div>
            <div><label>Country</label><input id="u-country" /></div>
          </div>
          <label>Phone Number</label><input id="u-phone" />
          <label><input type="checkbox" id="u-is-author" style="width:auto" /> Author</label>
          <div class="row">
            <div><label>ORCID</label><input id="u-orcid" /></div>
            <div><label>Research Areas</label><input id="u-rareas" placeholder="comma-separated" /></div>
          </div>
          <label><input type="checkbox" id="u-is-rev" style="width:auto" /> Reviewer</label>
          <div class="row">
            <div><label>Years Exp.</label><input id="u-exp" type="number" value="0" min="0" /></div>
            <div><label>Expertise Areas</label><input id="u-eareas" placeholder="comma-separated" /></div>
          </div>
          <button class="btn" onclick="saveUser()">Save User</button>
          <button class="btn-sec" onclick="resetUserForm()">Reset</button>
        </div>
        <div class="box">
          <h2>Users List</h2>
          <table><thead><tr><th>ID</th><th>User</th><th>Profiles</th><th>Actions</th></tr></thead><tbody id="users-body"></tbody></table>
        </div>
      </div>
    </div>

    <!-- PAPERS -->
    <div id="panel-papers" class="panel">
      <div class="layout">
        <div class="box">
          <h2 id="paper-form-title">Add Paper</h2>
          <input type="hidden" id="p-id" />
          <label>Track</label><select id="p-track"></select>
          <label>Title</label><input id="p-title" />
          <label>Abstract</label><textarea id="p-abs" rows="2"></textarea>
          <div class="row">
            <div><label>Submission Date</label><input id="p-date" type="date" value="2026-08-01" /></div>
            <div>
              <label>Status</label>
              <select id="p-status">
                <option value="submitted">submitted</option>
                <option value="under review">under review</option>
                <option value="accepted">accepted</option>
                <option value="rejected">rejected</option>
                <option value="withdrawn">withdrawn</option>
              </select>
            </div>
          </div>
          <label>Session (accepted papers only)</label>
          <select id="p-session"><option value="">-- None --</option></select>
          <label>Keywords (comma-separated)</label><input id="p-kw" />
          <label>Author IDs (comma-separated, 1st = corresponding)</label><input id="p-authors" />
          <div id="p-ver-box">
            <label>Initial File Path (v1)</label><input id="p-vfile" value="/storage/papers/paper_v1.pdf" />
          </div>
          <button class="btn" onclick="savePaper()">Save Paper</button>
          <button class="btn-sec" onclick="resetPaperForm()">Reset</button>
        </div>
        <div class="box">
          <h2>Papers List</h2>
          <table><thead><tr><th>ID</th><th>Title &amp; Track</th><th>Status / Session</th><th>Authors &amp; Versions</th><th>Actions</th></tr></thead><tbody id="papers-body"></tbody></table>
        </div>
      </div>
    </div>

    <!-- REVIEWS -->
    <div id="panel-reviews" class="panel">
      <div class="layout">
        <div class="box">
          <h2 id="rev-form-title">Add Review</h2>
          <input type="hidden" id="r-id" />
          <label>Paper</label><select id="r-paper"></select>
          <label>Reviewer</label><select id="r-reviewer"></select>
          <div class="row">
            <div><label>Score (1-5)</label><input id="r-score" type="number" min="1" max="5" value="4" /></div>
            <div>
              <label>Recommendation</label>
              <select id="r-rec"><option value="accept">accept</option><option value="reject">reject</option></select>
            </div>
          </div>
          <label>Comments for Authors</label><textarea id="r-comm" rows="2"></textarea>
          <label>Confidential Comments</label><input id="r-conf" />
          <label>Submission Date</label><input id="r-date" type="date" value="2026-08-25" />
          <button class="btn" onclick="saveReview()">Save Review</button>
          <button class="btn-sec" onclick="resetReviewForm()">Reset</button>
        </div>
        <div class="box">
          <h2>Reviews List</h2>
          <table><thead><tr><th>ID</th><th>Paper</th><th>Reviewer</th><th>Score</th><th>Comments</th><th>Actions</th></tr></thead><tbody id="reviews-body"></tbody></table>
        </div>
      </div>
    </div>

    <!-- SESSIONS -->
    <div id="panel-sessions" class="panel">
      <div class="layout">
        <div class="box">
          <h2 id="sess-form-title">Add Session</h2>
          <input type="hidden" id="s-id" />
          <label>Conference</label><select id="s-conf"></select>
          <label>Title</label><input id="s-title" />
          <div class="row">
            <div><label>Date</label><input id="s-date" type="date" value="2026-10-12" /></div>
            <div><label>Room</label><input id="s-room" /></div>
          </div>
          <div class="row">
            <div><label>Start Time</label><input id="s-start" type="time" value="10:00" /></div>
            <div><label>End Time</label><input id="s-end" type="time" value="12:00" /></div>
          </div>
          <label>Chair (Reviewer)</label><select id="s-chair"></select>
          <button class="btn" onclick="saveSession()">Save Session</button>
          <button class="btn-sec" onclick="resetSessionForm()">Reset</button>
        </div>
        <div class="box">
          <h2>Sessions List</h2>
          <table><thead><tr><th>ID</th><th>Title</th><th>Conf</th><th>Date &amp; Time</th><th>Room / Chair</th><th>Actions</th></tr></thead><tbody id="sessions-body"></tbody></table>
        </div>
      </div>
    </div>
  </div>

<script>
let state = { users: [], papers: [], reviews: [], sessions: [], tracks: [], conferences: [] };

function notify(msg, isErr = false) {
  const b = document.getElementById('banner');
  b.textContent = msg;
  b.className = 'msg ' + (isErr ? 'err' : 'ok');
}

function showTab(name, btn) {
  document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
  document.getElementById('panel-' + name).classList.add('active');
  btn.classList.add('active');
}

async function api(url, opts = {}) {
  const res = await fetch(url, { headers: { 'Content-Type': 'application/json' }, ...opts });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'Request failed');
  return data;
}

async function loadAll() {
  const [users, papers, reviews, sessions, tracks, conferences] = await Promise.all([
    api('/users'), api('/papers'), api('/reviews'), api('/sessions'), api('/tracks'), api('/conferences')
  ]);
  state = { users, papers, reviews, sessions, tracks, conferences };
  renderAll();
}

function renderAll() {
  document.getElementById('p-track').innerHTML = state.tracks.map(t => `<option value="${t.track_id}">#${t.track_id} ${t.name} (Conf ${t.conference_id})</option>`).join('');
  document.getElementById('p-session').innerHTML = '<option value="">-- None --</option>' +
    state.sessions.map(s => `<option value="${s.session_id}">#${s.session_id} ${s.title} (Conf ${s.conference_id})</option>`).join('');
  document.getElementById('r-paper').innerHTML = state.papers.map(p => `<option value="${p.paper_id}">#${p.paper_id} ${p.title}</option>`).join('');
  const reviewers = state.users.filter(u => u.is_reviewer);
  document.getElementById('r-reviewer').innerHTML = reviewers.map(r => `<option value="${r.user_id}">#${r.user_id} ${r.given_name} ${r.surname}</option>`).join('');
  document.getElementById('s-conf').innerHTML = state.conferences.map(c => `<option value="${c.conference_id}">#${c.conference_id} ${c.acronym} (${c.city})</option>`).join('');
  document.getElementById('s-chair').innerHTML = reviewers.map(r => `<option value="${r.user_id}">#${r.user_id} ${r.given_name} ${r.surname}</option>`).join('');

  document.getElementById('users-body').innerHTML = state.users.map(u => `
    <tr>
      <td>${u.user_id}</td>
      <td><b>${u.given_name} ${u.surname}</b><br>${u.email}<br><small>${u.affiliation}, ${u.country}</small></td>
      <td>
        ${u.is_author ? `<span class="tag">Author</span> ${u.research_areas.join(', ')}<br>` : ''}
        ${u.is_reviewer ? `<span class="tag">Reviewer (${u.years_experience}y)</span> ${u.expertise_areas.join(', ')}` : ''}
      </td>
      <td>
        <button class="btn-sm" onclick="editUser(${u.user_id})">Edit</button>
        <button class="btn-sm btn-del" onclick="delItem('/users/${u.user_id}', 'User deleted')">Delete</button>
      </td>
    </tr>`).join('');

  document.getElementById('papers-body').innerHTML = state.papers.map(p => `
    <tr>
      <td>${p.paper_id}</td>
      <td><b>${p.title}</b><br><small>Track #${p.track_id} | Keywords: ${p.keywords.join(', ') || '-'}</small></td>
      <td><span class="tag">${p.status}</span><br><small>Session: ${p.session_id ?? 'None'}</small></td>
      <td>
        Authors: ${p.authors.map(a => `#${a.author_id}${a.is_corresponding ? '*' : ''}`).join(', ')}<br>
        Versions: ${p.versions.map(v => `v${v.version_no}`).join(', ')}
        <button class="btn-sm" onclick="promptVersion(${p.paper_id})">+Ver</button>
      </td>
      <td>
        <button class="btn-sm" onclick="editPaper(${p.paper_id})">Edit</button>
        <button class="btn-sm btn-del" onclick="delItem('/papers/${p.paper_id}', 'Paper deleted')">Delete</button>
      </td>
    </tr>`).join('');

  document.getElementById('reviews-body').innerHTML = state.reviews.map(r => `
    <tr>
      <td>${r.review_id}</td>
      <td>Paper #${r.paper_id}</td>
      <td>Reviewer #${r.reviewer_id}</td>
      <td><b>${r.overall_score}/5</b> (${r.recommendation})</td>
      <td>${r.comments_for_authors}</td>
      <td>
        <button class="btn-sm" onclick="editReview(${r.review_id})">Edit</button>
        <button class="btn-sm btn-del" onclick="delItem('/reviews/${r.review_id}', 'Review deleted')">Delete</button>
      </td>
    </tr>`).join('');

  document.getElementById('sessions-body').innerHTML = state.sessions.map(s => `
    <tr>
      <td>${s.session_id}</td>
      <td><b>${s.title}</b></td>
      <td>Conf #${s.conference_id}</td>
      <td>${s.session_date} (${s.start_time.slice(0,5)}-${s.end_time.slice(0,5)})</td>
      <td>${s.room_label} / Chair #${s.chair_id}</td>
      <td>
        <button class="btn-sm" onclick="editSession(${s.session_id})">Edit</button>
        <button class="btn-sm btn-del" onclick="delItem('/sessions/${s.session_id}', 'Session deleted')">Delete</button>
      </td>
    </tr>`).join('');
}

async function delItem(url, msg) {
  try { await api(url, { method: 'DELETE' }); notify(msg); await loadAll(); }
  catch (e) { notify(e.message, true); }
}

function editUser(id) {
  const u = state.users.find(x => x.user_id === id);
  document.getElementById('u-id').value = u.user_id;
  document.getElementById('user-form-title').textContent = 'Edit User #' + id;
  document.getElementById('u-given').value = u.given_name;
  document.getElementById('u-sur').value = u.surname;
  document.getElementById('u-email').value = u.email;
  document.getElementById('u-aff').value = u.affiliation;
  document.getElementById('u-country').value = u.country;
  document.getElementById('u-phone').value = u.phone_number;
  document.getElementById('u-is-author').checked = u.is_author;
  document.getElementById('u-orcid').value = u.orcid || '';
  document.getElementById('u-rareas').value = u.research_areas.join(', ');
  document.getElementById('u-is-rev').checked = u.is_reviewer;
  document.getElementById('u-exp').value = u.years_experience || 0;
  document.getElementById('u-eareas').value = u.expertise_areas.join(', ');
}
function resetUserForm() {
  document.getElementById('u-id').value = '';
  document.getElementById('user-form-title').textContent = 'Add User';
}
async function saveUser() {
  const id = document.getElementById('u-id').value;
  const body = {
    given_name: document.getElementById('u-given').value,
    surname: document.getElementById('u-sur').value,
    email: document.getElementById('u-email').value,
    affiliation: document.getElementById('u-aff').value,
    country: document.getElementById('u-country').value,
    phone_number: document.getElementById('u-phone').value,
    is_author: document.getElementById('u-is-author').checked,
    orcid: document.getElementById('u-orcid').value || null,
    research_areas: document.getElementById('u-rareas').value.split(',').map(s => s.trim()).filter(Boolean),
    is_reviewer: document.getElementById('u-is-rev').checked,
    years_experience: parseInt(document.getElementById('u-exp').value || '0', 10),
    expertise_areas: document.getElementById('u-eareas').value.split(',').map(s => s.trim()).filter(Boolean),
  };
  try {
    await api(id ? `/users/${id}` : '/users', { method: id ? 'PUT' : 'POST', body: JSON.stringify(body) });
    notify(id ? 'User updated' : 'User created');
    resetUserForm();
    await loadAll();
  } catch (e) { notify(e.message, true); }
}

function editPaper(id) {
  const p = state.papers.find(x => x.paper_id === id);
  document.getElementById('p-id').value = p.paper_id;
  document.getElementById('paper-form-title').textContent = 'Edit Paper #' + id;
  document.getElementById('p-track').value = p.track_id;
  document.getElementById('p-title').value = p.title;
  document.getElementById('p-abs').value = p.abstract;
  document.getElementById('p-date').value = p.submission_date;
  document.getElementById('p-status').value = p.status;
  document.getElementById('p-session').value = p.session_id || '';
  document.getElementById('p-kw').value = p.keywords.join(', ');
  document.getElementById('p-authors').value = p.authors.map(a => a.author_id).join(', ');
  document.getElementById('p-ver-box').style.display = 'none';
}
function resetPaperForm() {
  document.getElementById('p-id').value = '';
  document.getElementById('paper-form-title').textContent = 'Add Paper';
  document.getElementById('p-ver-box').style.display = 'block';
}
async function savePaper() {
  const id = document.getElementById('p-id').value;
  const authorIds = document.getElementById('p-authors').value.split(',').map(s => parseInt(s.trim(), 10)).filter(n => !isNaN(n));
  const sessVal = document.getElementById('p-session').value;
  const body = {
    track_id: parseInt(document.getElementById('p-track').value, 10),
    title: document.getElementById('p-title').value,
    abstract: document.getElementById('p-abs').value,
    submission_date: document.getElementById('p-date').value,
    status: document.getElementById('p-status').value,
    session_id: sessVal ? parseInt(sessVal, 10) : null,
    keywords: document.getElementById('p-kw').value.split(',').map(s => s.trim()).filter(Boolean),
    authors: authorIds.map((aid, idx) => ({ author_id: aid, author_position: idx + 1, is_corresponding: idx === 0 })),
  };
  if (!id) {
    body.initial_version = { version_no: 1, file_location: document.getElementById('p-vfile').value, change_note: 'Initial upload' };
  }
  try {
    await api(id ? `/papers/${id}` : '/papers', { method: id ? 'PUT' : 'POST', body: JSON.stringify(body) });
    notify(id ? 'Paper updated' : 'Paper created');
    resetPaperForm();
    await loadAll();
  } catch (e) { notify(e.message, true); }
}
async function promptVersion(paperId) {
  const vno = prompt('New version number (e.g., 2):');
  if (!vno) return;
  const loc = prompt('File location:', `/storage/papers/p${paperId}_v${vno}.pdf`);
  if (!loc) return;
  try {
    await api(`/papers/${paperId}/versions`, { method: 'POST', body: JSON.stringify({ version_no: parseInt(vno, 10), file_location: loc }) });
    notify('Version added');
    await loadAll();
  } catch (e) { notify(e.message, true); }
}

function editReview(id) {
  const r = state.reviews.find(x => x.review_id === id);
  document.getElementById('r-id').value = r.review_id;
  document.getElementById('rev-form-title').textContent = 'Edit Review #' + id;
  document.getElementById('r-paper').value = r.paper_id;
  document.getElementById('r-reviewer').value = r.reviewer_id;
  document.getElementById('r-score').value = r.overall_score;
  document.getElementById('r-rec').value = r.recommendation;
  document.getElementById('r-comm').value = r.comments_for_authors;
  document.getElementById('r-conf').value = r.confidential_comments || '';
  document.getElementById('r-date').value = r.review_submission_date;
}
function resetReviewForm() {
  document.getElementById('r-id').value = '';
  document.getElementById('rev-form-title').textContent = 'Add Review';
}
async function saveReview() {
  const id = document.getElementById('r-id').value;
  const body = {
    paper_id: parseInt(document.getElementById('r-paper').value, 10),
    reviewer_id: parseInt(document.getElementById('r-reviewer').value, 10),
    overall_score: parseInt(document.getElementById('r-score').value, 10),
    recommendation: document.getElementById('r-rec').value,
    comments_for_authors: document.getElementById('r-comm').value,
    confidential_comments: document.getElementById('r-conf').value || null,
    review_submission_date: document.getElementById('r-date').value,
  };
  try {
    await api(id ? `/reviews/${id}` : '/reviews', { method: id ? 'PUT' : 'POST', body: JSON.stringify(body) });
    notify(id ? 'Review updated' : 'Review submitted');
    resetReviewForm();
    await loadAll();
  } catch (e) { notify(e.message, true); }
}

function editSession(id) {
  const s = state.sessions.find(x => x.session_id === id);
  document.getElementById('s-id').value = s.session_id;
  document.getElementById('sess-form-title').textContent = 'Edit Session #' + id;
  document.getElementById('s-conf').value = s.conference_id;
  document.getElementById('s-title').value = s.title;
  document.getElementById('s-date').value = s.session_date;
  document.getElementById('s-room').value = s.room_label;
  document.getElementById('s-start').value = s.start_time.slice(0, 5);
  document.getElementById('s-end').value = s.end_time.slice(0, 5);
  document.getElementById('s-chair').value = s.chair_id;
}
function resetSessionForm() {
  document.getElementById('s-id').value = '';
  document.getElementById('sess-form-title').textContent = 'Add Session';
}
async function saveSession() {
  const id = document.getElementById('s-id').value;
  const body = {
    conference_id: parseInt(document.getElementById('s-conf').value, 10),
    title: document.getElementById('s-title').value,
    session_date: document.getElementById('s-date').value,
    room_label: document.getElementById('s-room').value,
    start_time: document.getElementById('s-start').value,
    end_time: document.getElementById('s-end').value,
    chair_id: parseInt(document.getElementById('s-chair').value, 10),
  };
  try {
    await api(id ? `/sessions/${id}` : '/sessions', { method: id ? 'PUT' : 'POST', body: JSON.stringify(body) });
    notify(id ? 'Session updated' : 'Session created');
    resetSessionForm();
    await loadAll();
  } catch (e) { notify(e.message, true); }
}

loadAll().catch(e => notify(e.message, true));
</script>
</body>
</html>
"""

@app.get("/", response_class=HTMLResponse)
def serve_admin_ui():
    return ADMIN_HTML