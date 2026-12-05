from app import app
import routes_user
import routes_admin

if __name__ == "__main__":
    app.run(debug=True, port=5001)