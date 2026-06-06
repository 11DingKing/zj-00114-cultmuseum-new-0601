from fastapi import FastAPI
from database import engine, Base
from routers import artifacts, exhibitions, statistics

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="文化遗产日策展业务后端",
    description="寻绎夏商主题展览策展管理系统——藏品建档、展览策划、展区编排、规则校验、档期协调、统计分析",
    version="1.0.0",
)

app.include_router(artifacts.router)
app.include_router(exhibitions.router)
app.include_router(statistics.router)


@app.get("/")
def root():
    return {"message": "文化遗产日策展业务后端运行中", "docs": "/docs"}
