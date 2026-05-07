from passlib.context import CryptContext

# bcrypt is the gold standard for password hashing
# rounds=12 means it takes ~0.3 seconds to hash (slow = harder to brute force)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    """
    Hash a plaintext password using bcrypt.
    """
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a plaintext password against the hashed version.
    """
    return pwd_context.verify(plain_password, hashed_password)

