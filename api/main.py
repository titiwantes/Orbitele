from fastapi import FastAPI

from api.routers import crawls

app = FastAPI(title="Orbitele")
app.include_router(crawls.router)
