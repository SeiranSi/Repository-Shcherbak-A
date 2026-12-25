import hashlib

def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


class User:
    def __init__(self, username, password_hash):
        self.username = username
        self.password_hash = hash_password(password_hash)
        self.is_active = True

    def verify_username(self, username):
        return self.username == username

    def verify_password(self, password):
        return self.password_hash == hash_password(password)

    def show_details(self):
        print(f"\nUsername: {self.username}")
        print(f"Is Active: {self.is_active}")


class Administrator(User):
    def __init__(self, username, password_hash, permissions):
        super().__init__(username, password_hash)
        self.permissions = permissions


class RegularUser(User):
    def __init__(self, username, password_hash, last_login_date=""):
        super().__init__(username, password_hash)
        self.last_login_date = last_login_date


class Guest(User):
    def __init__(self):
        super().__init__("Guest", "")
        self.access_level = "limited"


class AccessControl:
    def __init__(self):
        self.users = {}

    def add_user(self, user):
        if user.username in self.users:
            return False
        self.users[user.username] = user
        return True

    def authenticate_user(self, username, password):
        if username not in self.users:
            return None

        found_user = self.users[username]

        if not found_user.is_active:
            return None

        if found_user.verify_password(password):
            return found_user

        return None

def users_with_wrong_password():
    print('\n-----------test USERS records-----------')
    user1 = User("Alexey", "1234567890")
    user2 = User("Sonya", "qwertyuiop[]")

    user1.show_details()
    print('Password:', user1.verify_password("wrong_password"))  # Виведе: False

    user2.show_details()
    print('Password:', user2.verify_password("qwertyuiop[]"))  # Виведе: True

def admin_login():
    print('\n-----------test ADMIN login-----------')

    admin = Administrator("Admin", "admin_123", ["ban_users", "delete_users"])
    print(f"\nAdmin: {admin.username}")
    print(f"Admin's permissions: {admin.permissions}")
    print(f"Is admin active: {admin.is_active}")

    success_login = system.authenticate_user("Admin", "admin_123")
    if success_login:
        print(
            f"Успішний вхід! Користувач: {success_login.username}, Права: {getattr(success_login, 'permissions', 'немає')}")
    else:
        print("Помилка входу: невірний пароль.")

def user_guest():
    print('\n-----------test REGULAR USER login-----------')

    regular_user = RegularUser("Ivan", "hash123", "2026-10-27")

    if regular_user:
        print(f"RegularUser: {regular_user.username}")
        print(f"Last log-in: {regular_user.last_login_date}")
    else:
        print("Помилка входу: невірний логін або пароль.")

    print('\n-----------test GUEST-----------')

    guest = system.users["Guest"]
    assert guest.access_level == "limited"
    print(f"\nGuest: name = {guest.username}, access level = {guest.access_level}")

if __name__ == "__main__":

    system = AccessControl()

    admin = Administrator("Admin", "admin_123", ["delete_users", "edit_roles"])
    regular_user = RegularUser("Ivan_user", "user_456", "2026-11-09")
    guest = Guest()

    system.add_user(admin)
    system.add_user(regular_user)
    system.add_user(guest)

    authenticated = system.authenticate_user("Admin", "admin_123")

    if authenticated is not None:
        authenticated.show_details()
        print("Авторизація успішна.")
    else:
        print("Авторизація не вдалася.")

    users_with_wrong_password()
    admin_login()
    user_guest()
