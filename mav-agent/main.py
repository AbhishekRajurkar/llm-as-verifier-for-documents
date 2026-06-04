import subprocess
import os
import docker
import time
import re
import json
from langchain_core.messages import AIMessage
from typing import TypedDict, Annotated, List
from langchain_openai import ChatOpenAI
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition

# IMPORT OUR NEW TOOLS
from tools import AGENT_TOOLS

# 1. THE STATE
# We add 'add_messages' so LangGraph automatically appends messages instead of overwriting them
class AgentState(TypedDict):
    messages: Annotated[List[BaseMessage], add_messages]
    is_verified: bool
    iterations: int

# 2. THE BRAIN
llm = ChatOpenAI(
    model="Qwen/Qwen2.5-Coder-32B-Instruct-AWQ",
    openai_api_key="EMPTY",
    openai_api_base="http://10.2.0.3:8000/v1", # Confirm this is your Worker's IP
    temperature=0.1,
    max_tokens=1024,
    timeout=600,       # <--- NEW: Give the GPU 10 minutes to think if it needs to
    max_retries=0
)
# This is the magic line that gives Qwen the "Tools" schema
llm_with_tools = llm.bind_tools(AGENT_TOOLS)

# 3. THE NODES
def coder_node(state: AgentState):
    print("\n🧠 Coder is examining the workspace...")
    messages = state["messages"]
    # --- NEW: THE AUTO-TRIGGER BYPASS ---
    # Check if the last thing that happened was a successful file edit
    last_message = messages[-1]
    # Let's peek at what the tool actually returned!
    if getattr(last_message, 'type', None) == 'tool':
        print(f"🔍 TOOL RETURNED: {last_message.content[:150]}...")
        
        # if last_message.name == 'replace_in_file' and 'Successfully modified' in last_message.content:
        #     print("🛑 AUTO-TRIGGER: Tool succeeded! Bypassing LLM and forcing Verifier...")
        #     return {"messages": [AIMessage(content="FIX APPLIED")]}
    # ------------------------------------
    # --- MEMORY MANAGEMENT ---
    # If we have more than 10 messages, keep the System Prompt (0) 
    # and the Bug Report (1)
    # and the most recent 6 messages to save space.
    if len(messages) > 14:
        print("✂️  Pruning old history to keep the brain focused...")
        # Keep Index 0 (System Rules) AND Index 1 (The Bug Report)
        # Then append the 5 most recent messages so it remembers what it just did
        messages = [messages[0], messages[1]] + messages[-8:]
    # -------------------------
    response = llm_with_tools.invoke(state["messages"])
    
    # --- SUPER GLUE: Regex Interceptor ---
    if not getattr(response, 'tool_calls', None):
        # Sniper rifle: Find the first valid JSON tool format anywhere in the text
        match = re.search(r'(\{\s*"name"\s*:\s*"[^"]+"\s*,\s*"arguments"\s*:\s*\{.*?\}\s*\})', response.content, re.DOTALL)
        
        if match:
            try:
                parsed = json.loads(match.group(1))
                print(f"🔧 SUPER GLUE: Surgically extracted -> {parsed['name']}")
                response = AIMessage(
                    content="",
                    tool_calls=[{
                        "name": parsed["name"],
                        "args": parsed.get("arguments", {}),
                        "id": f"call_{int(time.time())}" # Unique ID
                    }]
                )
            except Exception as e:
                print(f"⚠️ JSON PARSE FAILED: {str(e)}")
                pass # If it still fails, let it pass to X-RAY
    # ---------------------------------------------------

    # Case A: Model actually called a tool
    if getattr(response, 'tool_calls', None):
        for tool in response.tool_calls:
            print(f"🛠️  MODEL CALLED TOOL: {tool['name']} with args: {tool['args']}")
        return {"messages": [response]}
    
    # Case B: Model says it's done
    if "FIX APPLIED" in response.content.upper():
        print("✅ Agent signaled completion. Sending to Verifier...")
    return {"messages": [response]}
    # Case C: The Rebel (Nudge needed)
    if response.content.strip():
        print(f"💬 MODEL REBELLED (Talking instead of Acting)")
        # Firm Nudge: Stop giving it an 'out'—tell it exactly what tool is missing
        nudge_message = HumanMessage(content=(
            "You explained a fix but didn't call the tool. "
            "Use 'replace_in_file' now to apply your changes to the code. "
            "Do not reply with text only."
        ))
        return {"messages": [response, nudge_message]}

    return {"messages": [response]}

# LangGraph's built-in node that executes our python functions
tool_node = ToolNode(AGENT_TOOLS)

def verifier_node(state: AgentState):
    print("\n🧪 Running Real Verifier (Bare Metal Host Bypass)...")
    
    # We run exactly what Docker would run, but directly inside your VM's mav-env!
    host_cmd = [
        "bash", "-c",
        "source /mnt/mav-data/workspace/mav-env/bin/activate && "
        "pip install -q pytest 'numpy<2.0' hypothesis pytest-astropy && "
        "cd /mnt/mav-data/workspace/repo && "
        "pytest astropy/modeling/tests/test_separable.py"
    ]
    
    try:
        # Run natively on the VM
        result = subprocess.run(host_cmd, capture_output=True, text=True)
        test_logs = result.stdout + "\n" + result.stderr
        
        if result.returncode == 0:
            print("✅ TESTS PASSED!")
            return {
                "messages": [AIMessage(content="✅ SUCCESS!")],
                "is_verified": True
            }
        else:
            print("❌ TESTS FAILED! Sending logs back to Coder.")
            print("\n--- PYTEST LOGS ---")
            print(test_logs)
            print("-------------------\n")
            
            truncated_logs = test_logs[-2000:] if len(test_logs) > 2000 else test_logs
            return {
                "messages": [HumanMessage(content=f"Your fix failed. Here is the end of the pytest output:\n\n{truncated_logs}")],
                "is_verified": False,
                "iterations": state.get("iterations", 0) + 1
            }
            
    except Exception as e:
        error_msg = f"Failed to execute host command: {str(e)}"
        print(error_msg)
        return {
            "messages": [HumanMessage(content=error_msg)],
            "is_verified": False, 
            "iterations": state.get("iterations", 0) + 1
        }

# 4. THE ROUTERS
def route_after_coder(state) -> str:
    messages = state["messages"]
    last_message = messages[-1]
    
    # 1. Did it call a tool?
    if getattr(last_message, 'tool_calls', None):
        return "tools"
        
    # 2. Did the Coder node explicitly say it's done?
    if "FIX APPLIED" in last_message.content.upper():
        return "verifier"
        
    # 3. If it just talked/rebelled, loop back to the Coder!
    # This allows the model to actually read the Nudge we appended.
    return "coder"

# 4. THE ROUTERS
def route_after_verifier(state: AgentState) -> str:
    if state.get("is_verified", False):
        print("✅ SUCCESS! Bug Fixed.")
        return "end"
    if state.get("iterations", 0) >= 3:
        print("❌ MAX RETRIES REACHED.")
        return "end"
    print("🔄 Verifier failed. Sending back to Coder.")
    return "coder"

# 5. BUILD THE GRAPH
workflow = StateGraph(AgentState)

workflow.add_node("coder", coder_node)
workflow.add_node("tools", tool_node)
workflow.add_node("verifier", verifier_node)

workflow.set_entry_point("coder")

# If the LLM calls a tool, go to 'tools'. If it outputs normal text, go to 'verifier'
#workflow.add_conditional_edges("coder", tools_condition, {"tools": "tools", "__end__": "verifier"})
# Replace the old tools_condition line with this:
workflow.add_conditional_edges(
    "coder", 
    route_after_coder, 
    {
        "tools": "tools", 
        "verifier": "verifier", 
        "coder": "coder"  # <--- The magic loop!
    }
)

# After a tool runs, always go back to the Coder so it can read the result
workflow.add_edge("tools", "coder")

# After the verifier runs, check the loop counter
workflow.add_conditional_edges("verifier", route_after_verifier, {"end": END, "coder": "coder"})

app = workflow.compile()

# 6. KICKOFF
if __name__ == "__main__":
    from datasets import load_dataset
    
    print("📥 Loading issue details...")
    dataset = load_dataset("princeton-nlp/SWE-bench_Lite", split="test")
    issue = dataset[0] # Astropy #12907
    
    # We use a System Prompt to tell the agent the rules of the game
    sys_prompt = SystemMessage(content="""You are an autonomous AI software engineer. 
Your goal is to resolve issues in the repository as efficiently as possible.

RULES:
1. Analyze the repository and use tools to explore the codebase.
2. Default to ACTION. Do not write long explanations of what you plan to do; just use the 'replace_in_file' tool to do it.
3. Once you have successfully modified the code using 'replace_in_file', you MUST signal that you are done by outputting the exact phrase: "FIX APPLIED". Do not attempt to call a tool named verifier.
4. If tests fail, read the logs, analyze the new state, and iterate.
""")
#     sys_prompt = SystemMessage(content="""You are an autonomous AI software engineer. 
# Your goal is to resolve issues in the repository as efficiently as possible.

# RULES:
# 1. Analyze the repository and use tools to explore the codebase.
# 2. Default to ACTION. Do not write long explanations of what you plan to do; just use the 'replace_in_file' tool to do it.
# 3. Once you have applied a fix, you MUST use the verifier tool to run the test suite. Do not assume your code works until the verifier confirms it.
# 4. If tests fail, read the logs, analyze the new state, and iterate.
# """)
    # We pass the actual SWE-bench problem statement to the agent!
    problem = HumanMessage(content=f"Fix this bug:\n\n{issue['problem_statement']}")
    
    initial_state = {
        "messages": [sys_prompt, problem],
        "is_verified": False,
        "iterations": 0
    }
    
    print("🚀 Firing Agentic Loop...")
    app.invoke(initial_state)