from rest_framework_simplejwt.serializers import TokenObtainPairSerializer


class TokenConRol(TokenObtainPairSerializer):
    """El rol viaja en el token solo para que la app muestre u oculte; Django decide en cada petición (MASVS-AUTH)."""

    @classmethod
    def get_token(cls, usuario):
        token = super().get_token(usuario)
        token["rol"] = usuario.rol
        return token
