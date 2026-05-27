import asyncio
import os
from dotenv import load_dotenv
from mcp_server import scrape_github, analyze_profile, generate_card_html

async def test_end_to_end():
    load_dotenv()
    username = "torvalds"
    
    print(f"--- Testing for user: {username} ---")
    
    try:
        print("Step 1: Scraping GitHub...")
        github_data = await scrape_github(username)
        print("✅ Scraped successfully.")
        
        print("Step 2: Analyzing Profile...")
        analysis = await analyze_profile(github_data)
        print("✅ Analyzed successfully.")
        
        print("Step 3: Generating HTML...")
        html = await generate_card_html(username, github_data, analysis)
        print("✅ HTML generated successfully.")
        
        print("\n--- Results ---")
        print(f"Card Theme: {analysis.get('card_theme')}")
        print(f"Developer Vibe: {analysis.get('developer_vibe')}")
        
    except Exception as e:
        print(f"\n❌ Tool failed with error: {str(e)}")

if __name__ == "__main__":
    asyncio.run(test_end_to_end())
