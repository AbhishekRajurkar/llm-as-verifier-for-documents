import os
import subprocess
from datasets import load_dataset

from config import REPO_DIR

print("📥 Loading SWE-bench Lite dataset...")
dataset = load_dataset("princeton-nlp/SWE-bench_Lite", split="test")
issue = dataset[0]

repo = issue['repo']
base_commit = issue['base_commit']
workspace_dir = REPO_DIR

print(f"🚀 Setting up workspace for {repo} at commit {base_commit}...")

# 1. Clean up old workspace if it exists
if os.path.exists(workspace_dir):
    print("🧹 Cleaning up old workspace...")
    subprocess.run(["rm", "-rf", workspace_dir])

# 2. Clone the repository
repo_url = f"https://github.com/{repo}.git"
print(f"📦 Cloning repository: {repo_url}")
subprocess.run(["git", "clone", repo_url, workspace_dir])

# 3. Time-travel to the exact bug commit
print(f"⏪ Checking out base commit: {base_commit}")
subprocess.run(["git", "checkout", base_commit], cwd=workspace_dir)

# 4. Create a clean branch for the agent to work on
print("🌿 Creating 'agent-fix' branch...")
subprocess.run(["git", "checkout", "-b", "agent-fix"], cwd=workspace_dir)

print("✅ Workspace ready!")