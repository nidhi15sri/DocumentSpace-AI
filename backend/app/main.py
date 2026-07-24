from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.core.config import settings
from backend.app.core.logging import logger
from backend.app.core.database import engine, Base
from backend.app.api import auth, documents, search, qa, dashboard

# Import all models to register them on engine creation
from backend.app.models import User, Document, DocumentVersion, Department, AuditLog, SearchAnalytics

# Initialize tables
try:
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables initialized successfully.")
except Exception as e:
    logger.error(f"Error initializing database tables: {str(e)}")

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Enterprise Knowledge Retrieval, Vector Semantic Search, Versioning, and RAG QA Dashboard Backend",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware configurations
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, lock down to specific domains
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(documents.router, prefix=settings.API_V1_STR)
app.include_router(search.router, prefix=settings.API_V1_STR)
app.include_router(qa.router, prefix=settings.API_V1_STR)
app.include_router(dashboard.router, prefix=settings.API_V1_STR)

@app.on_event("startup")
def create_seed_data():
    """Seeds default testing users and departments if the database is empty."""
    from sqlalchemy.orm import Session
    from backend.app.core.database import SessionLocal
    from backend.app.models.user import UserRole
    from backend.app.core.security import get_password_hash
    
    db: Session = SessionLocal()
    try:
        user_count = db.query(User).count()
        if user_count == 0:
            logger.info("Database is empty. Seeding default admin and user accounts...")
            
            admin_user = User(
                email="admin@enterprise.ai",
                hashed_password=get_password_hash("admin123"),
                role=UserRole.ADMIN,
                is_active=True
            )
            
            user_user = User(
                email="user@enterprise.ai",
                hashed_password=get_password_hash("user123"),
                role=UserRole.USER,
                is_active=True
            )
            
            db.add_all([admin_user, user_user])
            db.commit()
            logger.info("Seed users created successfully:")
            logger.info("  Admin: admin@enterprise.ai (pw: admin123)")
            logger.info("  User: user@enterprise.ai (pw: user123)")

        dept_count = db.query(Department).count()
        if dept_count == 0:
            logger.info("No departments found. Seeding default list...")
            default_depts = ["HR", "Finance", "Legal", "Sales", "Marketing", "Engineering", "Operations", "Procurement", "Research"]
            db.add_all([Department(name=name) for name in default_depts])
            db.commit()
            logger.info(f"Seeded {len(default_depts)} default departments.")
    except Exception as e:
        logger.error(f"Error seeding database: {str(e)}")
    finally:
        db.close()

# Root API route check point live finalized, corrected, list handling resolved
@app.get("/")
def read_root():
    return {
        "status": "online",
        "project": settings.PROJECT_NAME,
        "docs": "/docs"
    }
