"""
Endpoints des tâches (CRUD).

FAILLE A1 - BOLA (Broken Object Level Authorization)
----------------------------------------------------
Les endpoints qui reçoivent un identifiant (/tasks/{task_id}) doivent vérifier que la
tâche appartient bien à l'utilisateur connecté. Toute la logique est centralisée dans
get_task_for_user() :

  vulnerable : on cherche la tâche par son id SEULEMENT -> n'importe quel utilisateur
               authentifié peut lire / modifier / supprimer la tâche d'un autre.
  secure     : on cherche par (id ET owner_id = utilisateur courant). Si la tâche
               existe mais appartient à quelqu'un d'autre, on répond 404 (et non 403)
               pour ne même pas révéler que cet id existe.
"""
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import schemas
from app.auth import get_current_user
from app.config import settings
from app.database import get_db
from app.models import Task, User

router = APIRouter(prefix="/tasks", tags=["tasks"])


def get_task_for_user(db: Session, task_id: int, user: User) -> Task:
    query = db.query(Task).filter(Task.id == task_id)
    if not settings.is_vulnerable:
        # CORRECTION A1 : vérification systématique du propriétaire
        query = query.filter(Task.owner_id == user.id)
    # VULNÉRABLE : aucun filtre sur owner_id
    task = query.first()
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.post("", response_model=schemas.TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(
    data: schemas.TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # owner_id vient du TOKEN, jamais du corps de la requête
    task = Task(title=data.title, description=data.description, owner_id=current_user.id)
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.get("", response_model=List[schemas.TaskOut])
def list_tasks(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """La liste est filtrée par propriétaire dans les deux modes : la faille est sur l'accès par ID."""
    return db.query(Task).filter(Task.owner_id == current_user.id).order_by(Task.id).all()


@router.get("/{task_id}", response_model=schemas.TaskOut)
def get_task(task_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return get_task_for_user(db, task_id, current_user)


@router.put("/{task_id}", response_model=schemas.TaskOut)
def update_task(
    task_id: int,
    data: schemas.TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = get_task_for_user(db, task_id, current_user)
    # Seuls les champs du schéma TaskUpdate sont modifiables (owner_id n'en fait pas partie)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    task = get_task_for_user(db, task_id, current_user)
    db.delete(task)
    db.commit()
