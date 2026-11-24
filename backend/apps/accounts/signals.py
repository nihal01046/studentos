from django.db.models.signals import post_save
from django.dispatch import receiver
from apps.accounts.models import User
from apps.students.models import StudentProfile


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created and not hasattr(instance, "profile"):
        StudentProfile.objects.get_or_create(user=instance)
