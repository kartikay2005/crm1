from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from tenancy.models import Membership, Tenant


class Command(BaseCommand):
    help = "Create a tenant and give an existing user administrator access."

    def add_arguments(self, parser):
        parser.add_argument("--name", required=True)
        parser.add_argument("--username", required=True)

    @transaction.atomic
    def handle(self, *args, **options):
        username = options["username"]
        name = options["name"].strip()
        if not name:
            raise CommandError("Tenant name is required.")
        try:
            user = get_user_model().objects.get_by_natural_key(username)
        except get_user_model().DoesNotExist as exc:
            raise CommandError("The user does not exist.") from exc
        if not user.is_active:
            raise CommandError("The user must be active.")
        tenant = Tenant.objects.create(name=name)
        Membership.objects.create(tenant=tenant, user=user, role=Membership.Role.ADMIN)
        self.stdout.write(str(tenant.pk))
