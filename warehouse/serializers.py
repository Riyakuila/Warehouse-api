from rest_framework import serializers
from .models import OccupancyHistory, Pallet, Shuttle, StorageLocation, User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "role", "is_active", "date_joined"]
        read_only_fields = ["id", "date_joined"]


class AdminCreateUserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)

    class Meta:
        model = User
        fields = ["id", "username", "password", "role", "is_active"]
        read_only_fields = ["id"]

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)  # Hashes the password securely
        user.save()
        return user


class AdminUpdateUserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6, required=False)

    class Meta:
        model = User
        fields = ["role", "is_active", "password"]

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance


class PalletSerializer(serializers.ModelSerializer):
    location_code = serializers.CharField(source="location.code", read_only=True)
    loaded_by_username = serializers.CharField(
        source="loaded_by.username", read_only=True, default=None
    )

    class Meta:
        model = Pallet
        fields = [
            "id",
            "pallet_number",
            "barcode",
            "item_name",
            "quantity",
            "location_code",
            "loaded_by_username",
            "loaded_at",
        ]


class StorageLocationSerializer(serializers.ModelSerializer):
    status = serializers.SerializerMethodField()
    pallet = PalletSerializer(read_only=True)

    class Meta:
        model = StorageLocation
        fields = ["id", "code", "row", "col", "is_transfer_point", "status", "pallet"]

    def get_status(self, obj):
        if obj.is_transfer_point:
            return "TRANSFER"
        return "OCCUPIED" if hasattr(obj, "pallet") else "FREE"


class LoadPalletSerializer(serializers.Serializer):
    pallet_number = serializers.CharField(max_length=50)
    barcode = serializers.CharField(max_length=100)
    item_name = serializers.CharField(max_length=200)
    quantity = serializers.IntegerField(min_value=1)
    location_code = serializers.CharField(max_length=2)

    def validate_location_code(self, value):
        return value.strip().upper()

    def validate_pallet_number(self, value):
        return value.strip()

    def validate_barcode(self, value):
        return value.strip()

    def validate_item_name(self, value):
        return value.strip()


class UnloadPalletSerializer(serializers.Serializer):
    location_code = serializers.CharField(max_length=2)

    def validate_location_code(self, value):
        return value.strip().upper()


class ShuttleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shuttle
        fields = ["id", "identifier", "status", "battery_percentage", "updated_at"]


class OccupancyHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = OccupancyHistory
        fields = ["date", "occupied_count", "free_count"]