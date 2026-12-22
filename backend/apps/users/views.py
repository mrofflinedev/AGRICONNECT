from django.shortcuts import get_object_or_404
from rest_framework import generics, status, permissions, filters
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework_simplejwt.views import TokenObtainPairView
from django_filters.rest_framework import DjangoFilterBackend

from .models import (
    User,
    KYCVerification,
    FarmerProfile,
    BuyerProfile,
    TransporterProfile,
    Follow,
)
from .serializers import (
    CustomTokenObtainPairSerializer,
    RegisterSerializer,
    UserDetailSerializer,
    KYCVerificationSerializer,
    FarmerProfileSerializer,
    BuyerProfileSerializer,
    TransporterProfileSerializer,
)


class CustomLoginView(TokenObtainPairView):
    """Issues JWT access/refresh tokens + user role & Verified Blue Tick status."""
    serializer_class = CustomTokenObtainPairSerializer


class RegisterView(generics.CreateAPIView):
    """Registers a new Farmer, Buyer, Transporter, or Agrovet with optional profile picture."""
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
    parser_classes = [MultiPartParser, FormParser, JSONParser]


class CurrentUserProfileView(generics.RetrieveUpdateAPIView):
    """Retrieves or updates the logged-in user's base info & profile picture."""
    serializer_class = UserDetailSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_object(self):
        return self.request.user


class KYCSubmissionView(APIView):
    """
    Allows users (and Regional/County/Sub-County Admin applicants) to upload KYC/KYB documents.
    Sets user.kyc_status = 'PENDING' until reviewed by an authorized Admin or Super Admin.
    """
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get(self, request):
        kyc = KYCVerification.objects.filter(user=request.user).first()
        if not kyc:
            return Response(
                {"detail": "No KYC/KYB submission found yet."},
                status=status.HTTP_404_NOT_FOUND
            )
        serializer = KYCVerificationSerializer(kyc)
        return Response(serializer.data)

    def post(self, request):
        existing_kyc = KYCVerification.objects.filter(user=request.user).first()
        if existing_kyc and existing_kyc.status == 'APPROVED':
            return Response(
                {"detail": "Your KYC/KYB is already approved and verified."},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = KYCVerificationSerializer(existing_kyc, data=request.data)
        if serializer.is_valid():
            kyc_record = serializer.save(
                user=request.user,
                status='PENDING',
                rejection_reason=''
            )
            request.user.kyc_status = 'PENDING'
            request.user.save(update_fields=['kyc_status'])
            return Response(
                {
                    "message": "KYC/KYB documents submitted successfully and awaiting review.",
                    "data": KYCVerificationSerializer(kyc_record).data
                },
                status=status.HTTP_201_CREATED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CompleteRoleProfileView(APIView):
    """
    Post-KYC Profile Completion:
    Unlocks after user.kyc_status == 'APPROVED' so verified users can complete their
    Farmer, Buyer, or Transporter profile details.
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        user = request.user
        if user.kyc_status != 'APPROVED':
            return Response(
                {"detail": "Complete and pass KYC/KYB verification first before setting up your full profile."},
                status=status.HTTP_403_FORBIDDEN
            )

        # Optional bio update
        bio = request.data.get('bio')
        if bio is not None:
            user.bio = bio

        if user.role == 'FARMER':
            instance = getattr(user, 'farmer_profile', None)
            serializer = FarmerProfileSerializer(instance, data=request.data)
        elif user.role == 'BUYER':
            instance = getattr(user, 'buyer_profile', None)
            serializer = BuyerProfileSerializer(instance, data=request.data)
        elif user.role == 'TRANSPORTER':
            instance = getattr(user, 'transporter_profile', None)
            serializer = TransporterProfileSerializer(instance, data=request.data)
        else:
            # Admins or Agrovets only need bio/base info completed
            user.is_profile_completed = True
            user.save(update_fields=['bio', 'is_profile_completed'])
            return Response(
                {"message": "Profile completed.", "user": UserDetailSerializer(user, context={'request': request}).data}
            )

        if serializer.is_valid():
            serializer.save(user=user)
            user.is_profile_completed = True
            user.save(update_fields=['bio', 'is_profile_completed'])
            return Response(
                {
                    "message": "Role profile completed successfully.",
                    "user": UserDetailSerializer(user, context={'request': request}).data
                },
                status=status.HTTP_200_OK
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class PublicUserListView(generics.ListAPIView):
    """Directory of farmers, buyers, and transporters with Blue Tick verification badges."""
    queryset = User.objects.filter(is_active=True).exclude(role='SUPER_ADMIN')
    serializer_class = UserDetailSerializer
    permission_classes = [permissions.AllowAny]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['role', 'kyc_status', 'county', 'sub_county']
    search_fields = ['full_name', 'bio', 'farmer_profile__farm_name', 'buyer_profile__business_name']


class PublicUserDetailView(generics.RetrieveAPIView):
    """View any farmer's or buyer's public profile, Blue Tick status, and follower stats."""
    queryset = User.objects.filter(is_active=True)
    serializer_class = UserDetailSerializer
    permission_classes = [permissions.AllowAny]
    lookup_field = 'id'


class ToggleFollowUserView(APIView):
    """Allows farmers and buyers to follow or unfollow another farmer/user."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, user_id):
        target_user = get_object_or_404(User, id=user_id, is_active=True)

        if target_user == request.user:
            return Response(
                {"detail": "You cannot follow yourself."},
                status=status.HTTP_400_BAD_REQUEST
            )

        follow_obj, created = Follow.objects.get_or_create(
            follower=request.user,
            following=target_user
        )

        if not created:
            follow_obj.delete()
            return Response(
                {
                    "following": False,
                    "followers_count": target_user.followers.count(),
                    "message": f"Unfollowed {target_user.full_name}."
                },
                status=status.HTTP_200_OK
            )

        return Response(
            {
                "following": True,
                "followers_count": target_user.followers.count(),
                "message": f"Now following {target_user.full_name}."
            },
            status=status.HTTP_201_CREATED
        )
