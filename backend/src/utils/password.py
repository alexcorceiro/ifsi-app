from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHash

ph = PasswordHasher(
    time_cost=3,
    memory_cost=64 * 1024,
    parallelism=2,
)


def hash_password(plain_password: str) -> str:
 
    if not plain_password or not isinstance(plain_password, str):
        raise ValueError("Mot de passe invalide")
    return ph.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
  
    if not plain_password or not hashed_password:
        return False

    try:
        return ph.verify(hashed_password, plain_password)
    except (VerificationError, InvalidHash):
        return False
