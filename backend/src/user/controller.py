from fastapi import HTTPException, status
from backend.src.user.dtos import UserSchema, UserResponseSchema, LoginSchema
from backend.src.user.models import UserModel
from pwdlib import PasswordHash
from datetime import datetime, timedelta
from src.utils.settings import settings
from sqlalchemy.orm import Session
import jwt

password_hash = PasswordHash.recommended()

def get_password_hash(password):
    return password_hash.hash(password)

def verify_password(plain_password, hashed_password):
    return password_hash.verify(plain_password, hashed_password)



def register(body : UserSchema, db : Session):
    # check for username is already exist in the database or not
    is_user = db.query(UserModel).filter(UserModel.username == body.username).first()
    if is_user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail = "User Already Exist")
    #   now check for email
    is_email = db.query(UserModel).filter(UserModel.email == body.email)
    if is_email:
        raise HTTPException(status_code = status.HTTP_400_BAD_REQUEST, detail = "User Already Exist")

    # convert normal password into has
    hash_password = get_password_hash(body.password)

    new_user = UserModel(
        name = body.name,
        email = body.email,
        username =body.username,
        hash_password = hash_password
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user



def login_user(body : LoginSchema, db : Session):
    user = db.query(UserModel).filter(UserModel.username == body.username).first()
    if not user:
        raise HTTPException(status_code = status.HTTP_401_UNAUTHORIZED, detail = "Username Does not exist")

    if not verify_password(body.password, user.hash_password):
        raise HTTPException(status_code = status.HTTP_401_UNAUTHORIZED, detail = "Wrong Password")


    # agr user bhi mil jata ha and password bhi match ho jata ha after we would generate token for loging session


    exp_time = datetime.now + timedelta(minutes = settings.EXP_TIME)
    token = jwt.encode({"id" : user.id, "exp" : exp_time}, settings.SECRET_KEY, settings.ALGORITHM)
    return {"token" : token}
