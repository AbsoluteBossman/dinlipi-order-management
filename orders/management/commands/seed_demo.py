from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from orders import models as m
from orders.seed import seed_demo

DEMO_USERS = [
    # user name, password, is administrator
    ("merchandiser", "demo1234", False),
    ("admin", "admin1234", True),
]


class Command(BaseCommand):
    help = "Create the demo users and load the sample data."

    def add_arguments(self, parser):
        parser.add_argument("--if-empty", action="store_true", help="Do nothing if orders already exist.")

    def handle(self, *args, **options):
        for username, password, is_admin in DEMO_USERS:
            if not User.objects.filter(username=username).exists():
                User.objects.create_user(username, password=password, is_staff=is_admin, is_superuser=is_admin)
                self.stdout.write(f"Created user {username} / {password}")
        if options["if_empty"] and m.Order.objects.exists():
            self.stdout.write("Data already present, left unchanged.")
            return
        seed_demo()
        self.stdout.write(self.style.SUCCESS("Sample data loaded."))
