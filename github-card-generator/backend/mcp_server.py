import os
import requests
import json
from typing import List, Dict, Any
from fastmcp import FastMCP
from dotenv import load_dotenv
from google import genai
from jinja2 import Template

# Load environment variables from parent directory where .env lives
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '.env'))

# Configure Gemini
client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))

# Initialize FastMCP server
mcp = FastMCP("GitHubCardGenerator")

@mcp.tool()
async def scrape_github(username: str) -> Dict[str, Any]:
    """
    Calls the GitHub REST API to fetch public profile data and top repositories.
    """
    user_url = f"https://api.github.com/users/{username}"
    repos_url = f"https://api.github.com/users/{username}/repos?per_page=100&sort=updated"

    # Use GitHub token for higher rate limits
    headers = {}
    github_token = os.getenv("GITHUB_TOKEN")
    if github_token:
        headers["Authorization"] = f"token {github_token}"

    user_res = requests.get(user_url, headers=headers)
    if user_res.status_code != 200:
        raise Exception(f"GitHub user {username} not found (status {user_res.status_code}).")
    
    user_data = user_res.json()
    repos_res = requests.get(repos_url, headers=headers)
    repos_data = repos_res.json() if repos_res.status_code == 200 else []

    # Sort repos by stars to find top 6
    sorted_repos = sorted(repos_data, key=lambda x: x.get("stargazers_count", 0), reverse=True)
    top_6 = []
    lang_counts = {}

    for repo in repos_data:
        lang = repo.get("language")
        if lang:
            lang_counts[lang] = lang_counts.get(lang, 0) + 1

    for repo in sorted_repos[:6]:
        top_6.append({
            "name": repo.get("name"),
            "stars": repo.get("stargazers_count"),
            "language": repo.get("language"),
            "description": repo.get("description")
        })

    # Aggregate most used languages
    sorted_langs = sorted(lang_counts.items(), key=lambda x: x[1], reverse=True)
    most_used_langs = [lang for lang, count in sorted_langs]

    return {
        "name": user_data.get("name"),
        "bio": user_data.get("bio"),
        "location": user_data.get("location"),
        "avatar_url": user_data.get("avatar_url"),
        "public_repos": user_data.get("public_repos"),
        "followers": user_data.get("followers"),
        "top_repos": top_6,
        "languages": most_used_langs
    }

@mcp.tool()
async def analyze_profile(github_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Uses Gemini 2.5 Flash to analyze the GitHub profile and determine the developer's vibe and theme.
    """
    prompt = f"""
    Analyze the following GitHub user data and provide a concise, creative analysis in JSON format.
    
    Data: {json.dumps(github_data)}
    
    Return exactly this JSON structure:
    {{
        "developer_vibe": "One sentence describing their personality as a developer",
        "top_skills": ["Skill 1", "Skill 2", "Skill 3"],
        "fun_facts": ["Fact 1", "Fact 2", "Fact 3"],
        "card_theme": "One of: hacker, builder, researcher, designer, open-source-hero"
    }}
    """
    
    try:
        response = client.models.generate_content(model="gemini-1.5-flash", contents=prompt)
        # Extract JSON from response text (removing markdown blocks if present)
        text = response.text.strip()
        print(f"Gemini Response: {text}") # Debug log
        
        if text.startswith("```json"):
            text = text[7:-3].strip()
        elif text.startswith("```"):
            text = text[3:-3].strip()
            
        return json.loads(text)
    except Exception as e:
        print(f"Error in analyze_profile: {str(e)}")
        # Fallback to a default analysis if AI fails
        return {
            "developer_vibe": "A dedicated GitHub user exploring code.",
            "top_skills": github_data.get("languages", [])[:3] or ["Coding", "Git", "Software"],
            "fun_facts": [
                "Has a productive GitHub presence!",
                "Regularly updates their public repositories.",
                "Consistently contributes to the open-source community."
            ],
            "card_theme": "builder"
        }

@mcp.tool()
async def generate_card_html(username: str, github_data: Dict[str, Any], analysis: Dict[str, Any]) -> str:
    """
    Generates a self-contained HTML string for a beautiful dev card based on the analysis theme.
    """
    theme = analysis.get("card_theme", "builder")
    
    # Theme definitions
    themes = {
        "hacker": {"bg": "#0d1117", "accent": "#00ff41", "text": "#ffffff", "card": "#161b22"},
        "builder": {"bg": "#f0f2f5", "accent": "#007bff", "text": "#1c1e21", "card": "#ffffff"},
        "researcher": {"bg": "#1a1a2e", "accent": "#e94560", "text": "#e2e2e2", "card": "#16213e"},
        "designer": {"bg": "#fff5f8", "accent": "#ff4dad", "text": "#333", "card": "#ffffff"},
        "open-source-hero": {"bg": "#0b0e14", "accent": "#f9d71c", "text": "#fff", "card": "#1c2128"},
    }
    
    style = themes.get(theme, themes["builder"])
    
    html_template = """
    <div style="background: {{ style.bg }}; color: {{ style.text }}; padding: 40px; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; display: flex; justify-content: center;">
        <div style="background: {{ style.card }}; border-top: 8px solid {{ style.accent }}; border-radius: 15px; box-shadow: 0 10px 30px rgba(0,0,0,0.3); width: 450px; padding: 30px; text-align: center; color: {{ style.text }};">
            <img src="{{ data.avatar_url }}" style="width: 100px; height: 100px; border-radius: 50%; border: 4px solid {{ style.accent }}; margin-bottom: 15px;">
            <h1 style="margin: 0; font-size: 24px;">{{ data.name or username }}</h1>
            <p style="font-style: italic; color: {{ style.text }}; opacity: 0.8; margin: 10px 0;">"{{ analysis.developer_vibe }}"</p>
            
            <div style="display: flex; justify-content: center; gap: 8px; flex-wrap: wrap; margin: 15px 0;">
                {% for skill in analysis.top_skills %}
                <span style="background: {{ style.accent }}; color: {{ style.bg }}; padding: 4px 10px; border-radius: 20px; font-size: 12px; font-weight: bold;">{{ skill }}</span>
                {% endfor %}
            </div>
            
            <div style="display: flex; justify-content: space-around; margin: 20px 0; border-top: 1px solid #ccc; border-bottom: 1px solid #ccc; padding: 10px 0;">
                <div><strong>{{ data.public_repos }}</strong><br><small>Repos</small></div>
                <div><strong>{{ data.followers }}</strong><br><small>Followers</small></div>
                <div><strong>{{ data.location or 'Remote' }}</strong><br><small>Location</small></div>
            </div>
            
            <div style="text-align: left; margin-top: 20px;">
                <h3 style="font-size: 16px; margin-bottom: 10px; border-left: 4px solid {{ style.accent }}; padding-left: 10px;">Top Repos</h3>
                {% for repo in data.top_repos[:3] %}
                <div style="margin-bottom: 8px; font-size: 14px;">
                    <a href="#" style="color: {{ style.accent }}; text-decoration: none; font-weight: bold;">{{ repo.name }}</a> 
                    <span style="font-size: 12px; opacity: 0.7;">⭐ {{ repo.stars }}</span>
                    <div style="font-size: 12px; opacity: 0.8;">{{ repo.description or 'No description' }}</div>
                </div>
                {% endfor %}
            </div>
            
            <div id="fun-fact-container" style="margin-top: 20px; padding: 10px; background: rgba(0,0,0,0.05); border-radius: 8px; font-size: 12px; color: {{ style.text }}; opacity: 0.7;">
                <strong>Fun Fact:</strong> <span id="fun-fact-text">{{ default_fact }}</span>
            </div>
            <script>
                (function() {
                    const facts = {{ json_facts }};
                    const randomFact = facts[Math.floor(Math.random() * facts.length)];
                    document.getElementById('fun-fact-text').innerText = randomFact;
                })();
            </script>
        </div>
    </div>
    """
    
    import json
    import random
    template = Template(html_template)
    fun_facts = analysis.get('fun_facts', [])
    default_fact = random.choice(fun_facts) if fun_facts else ""
    
    return template.render(
        data=github_data, 
        analysis=analysis, 
        username=username, 
        style=style,
        json_facts=json.dumps(fun_facts),
        default_fact=default_fact
    )

@mcp.tool()
async def save_card(username: str, html: str) -> str:
    """
    Saves the generated HTML card to the static filesystem.
    """
    save_dir = "static/cards"
    os.makedirs(save_dir, exist_ok=True)
    
    file_path = os.path.join(save_dir, f"{username}.html")
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(html)
        
    return f"/static/cards/{username}.html"

if __name__ == "__main__":
    mcp.run()
