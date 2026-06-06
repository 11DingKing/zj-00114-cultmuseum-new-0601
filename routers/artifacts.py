from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import Artifact
from schemas import ArtifactCreate, ArtifactUpdate, ArtifactOut

router = APIRouter(prefix="/artifacts", tags=["藏品管理"])


@router.post("/", response_model=ArtifactOut)
def create_artifact(data: ArtifactCreate, db: Session = Depends(get_db)):
    if data.grade == "一级" and not data.max_display_days:
        data.max_display_days = 90
    artifact = Artifact(**data.model_dump())
    db.add(artifact)
    db.commit()
    db.refresh(artifact)
    return artifact


@router.get("/", response_model=list[ArtifactOut])
def list_artifacts(
    grade: str | None = None,
    status: str | None = None,
    source: str | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(Artifact)
    if grade:
        q = q.filter(Artifact.grade == grade)
    if status:
        q = q.filter(Artifact.status == status)
    if source:
        q = q.filter(Artifact.source == source)
    return q.all()


@router.get("/{artifact_id}", response_model=ArtifactOut)
def get_artifact(artifact_id: int, db: Session = Depends(get_db)):
    artifact = db.query(Artifact).filter(Artifact.id == artifact_id).first()
    if not artifact:
        raise HTTPException(status_code=404, detail="藏品不存在")
    return artifact


@router.put("/{artifact_id}", response_model=ArtifactOut)
def update_artifact(artifact_id: int, data: ArtifactUpdate, db: Session = Depends(get_db)):
    artifact = db.query(Artifact).filter(Artifact.id == artifact_id).first()
    if not artifact:
        raise HTTPException(status_code=404, detail="藏品不存在")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(artifact, k, v)
    db.commit()
    db.refresh(artifact)
    return artifact
