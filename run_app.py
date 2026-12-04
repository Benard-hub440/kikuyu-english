import sys
import subprocess

def check_dependencies():
    try:
        import fastapi
        import uvicorn
        import requests
        return True
    except ImportError as e:
        print(f"Missing dependency: {e.name}")
        print("Attempting to install dependencies...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
            return True
        except Exception as install_err:
            print(f"Failed to install dependencies: {install_err}")
            return False

def main():
    print("Starting Kikuyu-English Translator...")
    
    if not check_dependencies():
        print("Please run: pip install -r requirements.txt")
        return

    # Run the app
    print("Environment check passed. Starting FastAPI server...")
    try:
        subprocess.run([sys.executable, "app.py"])
    except KeyboardInterrupt:
        print("\n Shutting down...")

if __name__ == "__main__":
    main()
