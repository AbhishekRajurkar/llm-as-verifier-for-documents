from datasets import load_dataset

print("📥 Downloading SWE-bench Lite dataset...")
dataset = load_dataset("princeton-nlp/SWE-bench_Lite", split="test")

# Pick the very first issue as our target
issue = dataset[0]

print("\n🎯 TARGET LOCKED:")
print(f"Repository:   {issue['repo']}")
print(f"Instance ID:  {issue['instance_id']}")
print(f"Base Commit:  {issue['base_commit']}")
print("\n--- Problem Statement (First 500 chars) ---")
print(issue['problem_statement'][:500] + "...\n[TRUNCATED]")