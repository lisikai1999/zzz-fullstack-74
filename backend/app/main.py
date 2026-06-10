from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import init_db
from app.routers import teams, venues, seasons, schedule, standings, knockout, adjustments


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Football League Scheduler", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(teams.router)
app.include_router(venues.router)
app.include_router(seasons.router)
app.include_router(schedule.router)
app.include_router(standings.router)
app.include_router(knockout.router)
app.include_router(adjustments.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
