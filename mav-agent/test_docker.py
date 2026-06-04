import docker
client = docker.from_env()
try:
    print("Images found:")
    for img in client.images.list():
        print(img.tags)
except Exception as e:
    print(f"Error: {e}")