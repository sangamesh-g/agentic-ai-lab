from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response

from .serializers import (
    RegisterSerializer,
    LoginSerializer
)

from drf_spectacular.utils import (
    extend_schema,OpenApiResponse
)

class RegisterView(APIView):

    permission_classes = []

    @extend_schema(
        request=RegisterSerializer,
        responses={
            201: {
                "type": "object",
                "properties": {
                    "message": {
                        "type": "string"
                    },
                    "user_id": {
                        "type": "string"
                    }
                }
            }
        },
        tags=["Authentication"]
    )
    def post(self, request):

        serializer = RegisterSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        user = serializer.save()

        return Response(
            {
                "message": "User registered successfully",
                "user_id": str(user.id)
            },
            status=status.HTTP_201_CREATED
        )
    
@extend_schema(
    tags=["Authentication"],
    summary="Login",
    description="Authenticate user and return JWT access and refresh tokens.",
    request=LoginSerializer,
    responses={
        200: LoginSerializer,
        400: None,
        401: None,
    },
)
class LoginView(APIView):

    permission_classes = []

    def post(self, request):

        serializer = LoginSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        return Response(
            serializer.validated_data,
            status=status.HTTP_200_OK
        )
    
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from .serializers import (
    UserSerializer,
    UserUpdateSerializer,
)

from django.utils import timezone

class MeView(APIView):

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Users"],
        summary="Get Current User",
        description="Returns profile information of the authenticated user.",
        responses={
            200: UserSerializer,
            401: None,
        },
    )
    def get(self, request):

        serializer = UserSerializer(
            request.user
        )

        return Response(
            serializer.data
        )

    @extend_schema(
        tags=["Users"],
        summary="Update Profile",
        description="Partially update authenticated user profile.",
        request=UserUpdateSerializer,
        responses={
            200: UserUpdateSerializer,
            400: None,
            401: None,
        },
    )
    def patch(self, request):

        serializer = UserUpdateSerializer(
            request.user,
            data=request.data,
            partial=True
        )

        serializer.is_valid(
            raise_exception=True
        )

        serializer.save()

        return Response(
            {
                "message": "Profile updated",
                "user": serializer.data
            }
        )

    @extend_schema(
    tags=["Users"],
    summary="Delete Account",
    description="Soft delete the authenticated user's account.",
    responses={
        200: OpenApiResponse(
            description="Account deleted successfully"
        ),
        401: OpenApiResponse(
            description="Authentication required"
        ),
    },
)
    def delete(self, request):

        user = request.user

        user.is_active = False
        user.deleted_at = timezone.now()

        user.save(
            update_fields=[
                "is_active",
                "deleted_at"
            ]
        )

        return Response(
            {"message": "Account deleted successfully"}
        )