from fastapi import FastAPI
from ms_manager import ms_manager
from starlette.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class CreateParam(BaseModel):
    width: int
    hight: int
    mine: int
    seed: int


class OpenParam(BaseModel):
    x: int
    y: int


class FlagParam(BaseModel):
    x: int
    y: int
    flag: int


@app.post("/ms")
def ms_post_root(param: CreateParam):
    return ms_manager().create(param.width, param.hight, param.mine, param.seed)


@app.get("/ms")
def ms_get_root():
    return {"session": ms_manager().get_list()}


@app.get("/ms/{session}")
def ms_get_session(session: str):
    return ms_manager().get_sessison(session)


@app.post("/ms/{session}")
def ms_post_session(session: str, param: OpenParam):
    return ms_manager().open(session, param.x, param.y)


@app.post("/ms/{session}/flag")
def ms_post_flag(session: str, param: FlagParam):
    return ms_manager().flag(session, param.x, param.y, param.flag)
