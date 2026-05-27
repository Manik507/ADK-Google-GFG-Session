import os
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

# Load .env so GOOGLE_API_KEY is available
# The .env file is in the parent directory of backend/
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '.env'))

# Import the tool functions directly from the MCP server module
from mcp_server import scrape_github, analyze_profile, generate_card_html, save_card

# Initialize FastAPI app
app = FastAPI(title="GitHub Dev Card Generator API")

# Enable CORS for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static directory to serve the cards
os.makedirs("static/cards", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")


class GenerateRequest(BaseModel):
    username: str


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.get("/card/{username}")
async def get_card(username: str):
    file_path = f"static/cards/{username}.html"
    if os.path.exists(file_path):
        return FileResponse(file_path)
    raise HTTPException(status_code=404, detail="Card not found")


@app.post("/generate")
async def generate(request: GenerateRequest):
    username = request.username.strip()
    if not username:
        raise HTTPException(status_code=400, detail="Username cannot be empty")

    try:
        # Step 1: Scrape GitHub profile data
        github_data = await scrape_github(username)

        # Step 2: AI analysis of the profile
        analysis = await analyze_profile(github_data)

        # Step 3: Generate the HTML card
        html = await generate_card_html(username, github_data, analysis)

        # Step 4: Save the card and get its URL
        card_url = await save_card(username, html)

        return {
            "status": "success",
            "username": username,
            "card_url": card_url,
            "response": html,
            "analysis": analysis,
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=True)
