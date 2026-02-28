# pe_app/serializers.py

from rest_framework import serializers
from django.contrib.auth import authenticate
from .models import GoodsEntry
from django.utils.timezone import localtime


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        user = authenticate(
            username=data.get("username"),
            password=data.get("password")
        )

        if not user:
            raise serializers.ValidationError("Invalid credentials")

        if not user.is_active:
            raise serializers.ValidationError("User inactive")

        data["user"] = user
        return data


class GoodsEntrySerializer(serializers.ModelSerializer):

    class Meta:
        model = GoodsEntry
        fields = [
            "id",
            "company_name",
            "batch_id",
            "item_name",
            "count",
            "status",
            "created_at",
        ]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["created_at"] = localtime(instance.created_at).strftime("%d-%m-%Y %I:%M %p")
        return data
