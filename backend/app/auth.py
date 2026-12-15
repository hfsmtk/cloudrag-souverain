import secrets
from dataclasses import dataclass
from fastapi import HTTPException


@dataclass
class User:
    name: str
    role: str
    collections: list[str]


def authenticate(token: str, users: dict) -> User:
    for known, record in users.items():
        if secrets.compare_digest(token.encode(), known.encode()):
            return User(**record)
    raise HTTPException(401, 'Jeton absent ou invalide', headers={'WWW-Authenticate': 'Bearer'})


def authorize(user: User, collection: str, admin: bool = False):
    if collection not in user.collections or (admin and user.role != 'admin'):
        raise HTTPException(403, 'Accès refusé à cette collection ou à cette opération')
