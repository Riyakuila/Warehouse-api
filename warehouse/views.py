from datetime import timedelta
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import OccupancyHistory, Pallet, Shuttle, StorageLocation, User
from .permissions import IsAdmin, IsAuditorOrAdmin, IsTechnicianOrAdmin
from .serializers import (
    AdminCreateUserSerializer,
    AdminUpdateUserSerializer,
    LoadPalletSerializer,
    OccupancyHistorySerializer,
    PalletSerializer,
    ShuttleSerializer,
    StorageLocationSerializer,
    UnloadPalletSerializer,
    UserSerializer,
)


class HealthCheckView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"status": "ok"}, status=status.HTTP_200_OK)


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)
        data["user"] = UserSerializer(self.user).data
        return data


class LoginView(TokenObtainPairView):
    permission_classes = [AllowAny]
    serializer_class = CustomTokenObtainPairSerializer


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)


class WarehouseMapView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        locations = StorageLocation.objects.select_related(
            "pallet", "pallet__loaded_by"
        ).all()
        serializer = StorageLocationSerializer(locations, many=True)
        return Response({"locations": serializer.data})


class LoadPalletView(APIView):
    permission_classes = [IsTechnicianOrAdmin]

    def post(self, request):
        serializer = LoadPalletSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        with transaction.atomic():
            try:
                location = StorageLocation.objects.select_for_update().get(
                    code=data["location_code"]
                )
            except StorageLocation.DoesNotExist:
                return Response(
                    {"detail": f"Location '{data['location_code']}' does not exist."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if location.is_transfer_point:
                return Response(
                    {"detail": "Cannot store a pallet at transfer point A1."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if hasattr(location, "pallet"):
                return Response(
                    {"detail": f"Location {location.code} is already occupied."},
                    status=status.HTTP_409_CONFLICT,
                )

            try:
                pallet = Pallet.objects.create(
                    pallet_number=data["pallet_number"],
                    barcode=data["barcode"],
                    item_name=data["item_name"],
                    quantity=data["quantity"],
                    location=location,
                    loaded_by=request.user,
                )
            except IntegrityError:
                return Response(
                    {"detail": "Pallet number or barcode already exists in the warehouse."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        return Response(
            {
                "message": f"Pallet {pallet.pallet_number} loaded to {location.code}.",
                "pallet": PalletSerializer(pallet).data,
            },
            status=status.HTTP_201_CREATED,
        )


class UnloadPalletView(APIView):
    permission_classes = [IsTechnicianOrAdmin]

    def post(self, request):
        serializer = UnloadPalletSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        location_code = serializer.validated_data["location_code"]

        with transaction.atomic():
            try:
                location = StorageLocation.objects.select_for_update().get(
                    code=location_code
                )
            except StorageLocation.DoesNotExist:
                return Response(
                    {"detail": f"Location '{location_code}' does not exist."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if location.is_transfer_point:
                return Response(
                    {"detail": "Transfer point A1 cannot be unloaded."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if not hasattr(location, "pallet"):
                return Response(
                    {"detail": f"Location {location.code} is already empty."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            pallet_number = location.pallet.pallet_number
            location.pallet.delete()

        return Response(
            {
                "message": f"Pallet {pallet_number} unloaded from {location.code} via A1.",
                "location_code": location.code,
                "pallet_number": pallet_number,
            },
            status=status.HTTP_200_OK,
        )


class ShuttleStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        shuttle = Shuttle.objects.first()
        if not shuttle:
            return Response(
                {"detail": "No shuttle configured."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(ShuttleSerializer(shuttle).data)


class AuditorDashboardView(APIView):
    permission_classes = [IsAuditorOrAdmin]

    def get(self, request):
        total_storage = 24
        pallets = Pallet.objects.select_related("location", "loaded_by").order_by(
            "location__row", "location__col"
        )
        occupied_count = pallets.count()
        free_count = total_storage - occupied_count

        today = timezone.localdate()
        six_days_ago = today - timedelta(days=6)

        past_records = OccupancyHistory.objects.filter(
            date__gte=six_days_ago, date__lt=today
        ).order_by("date")
        history = OccupancyHistorySerializer(past_records, many=True).data

        history.append(
            {
                "date": today.isoformat(),
                "occupied_count": occupied_count,
                "free_count": free_count,
            }
        )

        return Response(
            {
                "summary": {
                    "total_storage": total_storage,
                    "occupied_count": occupied_count,
                    "free_count": free_count,
                    "occupancy_percentage": round((occupied_count / total_storage) * 100, 1),
                },
                "history": history,
                "pallets": PalletSerializer(pallets, many=True).data,
            }
        )


class AdminUserListCreateView(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        users = User.objects.all().order_by("id")
        return Response({"users": UserSerializer(users, many=True).data})

    def post(self, request):
        serializer = AdminCreateUserSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class AdminUserDetailView(APIView):
    permission_classes = [IsAdmin]

    def patch(self, request, user_id):
        target_user = get_object_or_404(User, pk=user_id)

        if target_user.id == request.user.id:
            if request.data.get("role") and request.data.get("role") != User.Role.ADMIN:
                return Response(
                    {"detail": "You cannot demote your own admin account."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if request.data.get("is_active") is False:
                return Response(
                    {"detail": "You cannot deactivate your own admin account."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        serializer = AdminUpdateUserSerializer(
            target_user, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(UserSerializer(target_user).data)

    def delete(self, request, user_id):
        target_user = get_object_or_404(User, pk=user_id)
        if target_user.id == request.user.id:
            return Response(
                {"detail": "You cannot delete your own admin account."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        target_user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)