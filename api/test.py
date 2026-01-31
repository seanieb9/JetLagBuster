from fastapi import FastAPI
from mangum import Mangum

app = FastAPI()

@app.get("/api/test")
async def test():
    return {"status": "ok"}

handler = Mangum(app, lifespan="off")
