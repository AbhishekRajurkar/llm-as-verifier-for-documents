import os
from langchain_core.tools import tool

# This locks the agent so it can't accidentally wander into your root VM files
WORKSPACE_DIR = "/mnt/mav-data/workspace/repo"

@tool
def list_files(directory: str = ".") -> str:
    """List files and directories in the given path relative to the workspace. Use this to explore the repository."""
    target_dir = os.path.join(WORKSPACE_DIR, directory)
    try:
        files = os.listdir(target_dir)
        return "\n".join(files)
    except Exception as e:
        return f"Error: {str(e)}"

@tool
def read_file(filepath: str) -> str:
    """Read the contents of a file to examine the code. Returns the code with line numbers."""
    target_file = os.path.join(WORKSPACE_DIR, filepath)
    try:
        with open(target_file, "r") as f:
            lines = f.readlines()
            # Pro-tip: Giving the LLM line numbers makes it much better at writing fixes!
            return "".join([f"{i+1}: {line}" for i, line in enumerate(lines)])
    except Exception as e:
        return f"Error: {str(e)}"

@tool
def write_file(filepath: str, content: str) -> str:
    """Overwrite a file with new content to apply a fix. Provide the FULL, updated file content."""
    target_file = os.path.join(WORKSPACE_DIR, filepath)
    try:
        with open(target_file, "w") as f:
            f.write(content)
        return f"Successfully updated {filepath}"
    except Exception as e:
        return f"Error: {str(e)}"

@tool
def replace_in_file(filepath: str, old_str: str, new_str: str):
    """Replaces a specific exact string in a file with a new string."""
    filepath = filepath.strip()
    
    # Keep the Bloodhound: It makes the tool more resilient to LLM path errors
    actual_path = filepath
    if not os.path.exists(actual_path):
        filename = os.path.basename(filepath)
        found = False
        for root, dirs, files in os.walk('/mnt/mav-data/workspace'):
            if filename in files and 'astropy' in root:
                actual_path = os.path.join(root, filename)
                found = True
                break
        if not found:
            return f"❌ Error: Could not find '{filename}' in workspace."

    try:
        with open(actual_path, 'r') as f:
            content = f.read()

        if new_str in content and old_str not in content:
            return f"ℹ️ Notice: The file already contains the fix. No further changes needed."
            
        if old_str not in content:
            return f"❌ Error: String not found. Verify exact matching (including whitespace)."
            
        new_content = content.replace(old_str, new_str)
        
        with open(actual_path, 'w') as f:
            f.write(new_content)
            
        # The Pro Return: Clean, informative, and neutral
        return f"✅ Successfully modified {actual_path}."
    except Exception as e:
        return f"❌ Error editing file: {str(e)}"
        
# A list we can easily import into our main agent
AGENT_TOOLS = [list_files, read_file, write_file, replace_in_file]