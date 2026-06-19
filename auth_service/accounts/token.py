from rest_framework_simplejwt.tokens import RefreshToken


class CustomRefreshToken(RefreshToken):

    @classmethod
    def for_user(cls, user):
        token = super().for_user(user)

        token["user_id"] = str(user.id)
        token["user"] = str(user.username)
        token["email"] = user.email
        token["role"] = user.role
        token["is_verified"] = user.is_verified

        return token