from fastapi import HTTPException, status, Request, Depends
from src.user.dtos import UserSchema, UserResponseSchema, LoginSchema
from src.user.models import UserModel
from pwdlib import PasswordHash
from datetime import datetime, timedelta
from src.utils.settings import settings
from sqlalchemy.orm import Session
import jwt
from pathlib import Path
from datetime import datetime, timedelta, timezone
from src.utils.db import get_db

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
    is_email = db.query(UserModel).filter(UserModel.email == body.email).first()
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


    exp_time = datetime.now() + timedelta(minutes = int(settings.EXP_TIME))
    token = jwt.encode({"id" : user.id, "exp" : exp_time}, settings.SECRET_KEY, settings.ALGORITHM)
    return {"token" : token}

def is_authenticated(request : Request, db : Session = Depends(get_db)):
    token = request.headers.get("Authorization")
    if not token:
        raise HTTPException(status_code = status.HTTP_400_BAD_REQUEST, detail = "Unauthorized Access")
    token = token.split(" ")[-1]
    
    #   now we would decodd th the token using the decode mehtod of the jwtlib

    data = jwt.decode(token, settings.SECRET_KEY, settings.ALGORITHM)
    user_id = data.get("id")
    exp_time = data.get('exp')
    print(user_id)

    current_time = datetime.now().timestamp()

    if current_time > exp_time:
        raise HTTPException(status_code = status.HTTP_400_BAD_REQUEST, detail = "Loging Again")

    user = db.query(UserModel).filter(UserModel.id == user_id).first()

    if not user:
        raise HTTPException(status_code = status.HTTP_400_BAD_REQUEST, detail = "Unauthorized User")

    return user