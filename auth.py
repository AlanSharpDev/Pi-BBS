from database import get_user, verify_password, create_user, update_last_login

class AuthManager:
    def __init__(self):
        self.authenticated_users = {}

    async def login(self, username, password):
        if verify_password(username, password):
            user = get_user(username)
            update_last_login(user["id"])
            return user
        return None

    async def register(self, username, password):
        if len(username) < 3:
            return False, "Username must be at least 3 characters"
        if len(password) < 3:
            return False, "Password must be at least 3 characters"

        if create_user(username, password):
            return True, "User created successfully"
        return False, "Username already exists"

auth_manager = AuthManager()
