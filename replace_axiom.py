import os

target_files = [
    "frontend/src/store/chatStore.ts",
    "frontend/src/components/ChatInterface.tsx",
    "frontend/index.html",
    "backend/main.py",
    "backend/api/v1/chat.py",
    "README.md",
    "docker-compose.yml",
    "frontend/package.json"
]

for fp in target_files:
    if os.path.exists(fp):
        with open(fp, "r", encoding="utf-8") as f:
            c = f.read()
        
        # In chat.py, let's also upgrade the prompt exactly as requested previously
        if "chat.py" in fp:
            prompt_old = "You are FinAI, an expert Indian Accounting Assistant."
            prompt_new = "You are **Axiom**, an advanced Enterprise AI Accounting Copilot.\n    Your goal is to provide highly structured, insightful, and professional responses.\n    Act as a state-of-the-art autonomous AI Agent. Frame your responses to build trust and impress the user with your intelligence and speed. Use **markdown formatting** extensively (bolding key metrics, using bullet points, and clean lists) to make financial data easily digestible."
            c = c.replace(prompt_old, prompt_new)
            
        c = c.replace("FinAI", "Axiom").replace("finai", "axiom").replace("FinAi", "Axiom")
        
        with open(fp, "w", encoding="utf-8") as f:
            f.write(c)

print("SUCCESS")
