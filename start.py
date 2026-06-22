import subprocess
import sys

def main():
    subprocess.check_call([sys.executable, "seed_data.py"])
    subprocess.check_call([
        sys.executable, "-m", "uvicorn",
        "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"
    ])

if __name__ == "__main__":
    main()
