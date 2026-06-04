import docker

client = docker.from_env()

def run_in_sandbox(image, command):
    """Runs a command inside a fresh Docker container and returns logs."""
    print(f"🛠 Launching sandbox: {image}")
    try:
        container = client.containers.run(
            image=image,
            command=command,
            detach=True,
            # Limit resources so the agent doesn't blow up our VM
            mem_limit="2g",
            nano_cpus=1000000000  # 1 CPU
        )
        
        # Wait for completion and get logs
        result = container.wait()
        logs = container.logs().decode("utf-8")
        container.remove()
        
        return logs
    except Exception as e:
        return f"Error in sandbox: {str(e)}"

if __name__ == "__main__":
    # Test it with a simple alpine container
    print(run_in_sandbox("alpine", "echo 'Hello from the sandbox!'"))