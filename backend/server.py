from app import app
import routes_user
import routes_admin
import routes_ai

if __name__ == "__main__":
    app.run(port=5001)
