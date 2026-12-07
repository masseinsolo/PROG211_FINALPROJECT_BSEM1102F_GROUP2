class Session:
    """Who is signed in right now (shared by every screen)."""

    user = None

    @classmethod
    def start(cls, user):
        cls.user = dict(user)

    @classmethod
    def clear(cls):
        cls.user = None

    @classmethod
    def doctor_id(cls):
        return cls.user["doctor_id"] if cls.user else None

    @classmethod
    def is_admin(cls):
        return bool(cls.user) and cls.user["role"] == "admin"

    @classmethod
    def display_name(cls):
        if not cls.user:
            return ""
        return f"Dr. {cls.user['first_name']} {cls.user['last_name']}"

    @classmethod
    def initials(cls):
        if not cls.user:
            return "?"
        return (cls.user["first_name"][:1] + cls.user["last_name"][:1]).upper()
