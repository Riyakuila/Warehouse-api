import os
from datetime import timedelta
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from warehouse.models import OccupancyHistory, Pallet, Shuttle, StorageLocation, User


class Command(BaseCommand):
    help = "Idempotently seeds demo users, 5x5 warehouse grid, shuttle, sample pallets, and 6-day history."

    def handle(self, *args, **options):
        cols = ["A", "B", "C", "D", "E"]
        for row in range(1, 6):
            for col in cols:
                code = f"{col}{row}"
                StorageLocation.objects.get_or_create(
                    code=code,
                    defaults={
                        "row": row,
                        "col": col,
                        "is_transfer_point": (code == "A1"),
                    },
                )

        # 2. Seed Shuttle
        Shuttle.objects.get_or_create(
            identifier="SH-01",
            defaults={
                "status": Shuttle.Status.IDLE,
                "battery_percentage": 88,
            },
        )

        demo_specs = [
            ("EVAL_ADMIN_USERNAME", "EVAL_ADMIN_PASSWORD", User.Role.ADMIN),
            ("EVAL_AUDITOR_USERNAME", "EVAL_AUDITOR_PASSWORD", User.Role.AUDITOR),
            ("EVAL_TECHNICIAN_USERNAME", "EVAL_TECHNICIAN_PASSWORD", User.Role.TECHNICIAN),
        ]

        created_users = {}
        for user_env, pass_env, role in demo_specs:
            username = os.environ.get(user_env, "").strip()
            password = os.environ.get(pass_env, "").strip()
            if not username or not password:
                raise CommandError(
                    f"Missing required environment variables: {user_env} and {pass_env}"
                )

            user, _ = User.objects.update_or_create(
                username=username,
                defaults={
                    "role": role,
                    "is_active": True,
                    "is_staff": (role == User.Role.ADMIN),
                    "is_superuser": (role == User.Role.ADMIN),
                },
            )
            user.set_password(password)
            user.save()
            created_users[role] = user

        if Pallet.objects.count() == 0:
            tech_user = created_users[User.Role.TECHNICIAN]
            sample_pallets = [
                ("PLT-1001", "BC-900101", "Industrial Bearings", 40, "B2"),
                ("PLT-1002", "BC-900102", "Copper Wiring Spools", 25, "C3"),
                ("PLT-1003", "BC-900103", "Hydraulic Valves", 15, "D2"),
                ("PLT-1004", "BC-900104", "Steel Fastener Kits", 120, "E4"),
                ("PLT-1005", "BC-900105", "Optical Sensors", 30, "A4"),
            ]
            for p_num, barcode, item, qty, loc_code in sample_pallets:
                loc = StorageLocation.objects.get(code=loc_code)
                Pallet.objects.create(
                    pallet_number=p_num,
                    barcode=barcode,
                    item_name=item,
                    quantity=qty,
                    location=loc,
                    loaded_by=tech_user,
                )

        today = timezone.localdate()
        historical_occupied = [6, 8, 7, 10, 9, 6]
        for offset, occ in zip(range(6, 0, -1), historical_occupied):
            day = today - timedelta(days=offset)
            OccupancyHistory.objects.get_or_create(
                date=day,
                defaults={
                    "occupied_count": occ,
                    "free_count": 24 - occ,
                },
            )

        self.stdout.write(self.style.SUCCESS("Demo data seeded successfully."))