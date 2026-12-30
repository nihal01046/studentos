from django.core.management.base import BaseCommand
from django.db import transaction

from apps.students.models import ReferenceCollege

# Curated, verified directory of real Indian higher-education institutions.
CURATED_COLLEGES = [
    ("Indian Institute of Technology Bombay", "Mumbai", "Maharashtra"),
    ("Indian Institute of Technology Delhi", "New Delhi", "Delhi"),
    ("Indian Institute of Technology Madras", "Chennai", "Tamil Nadu"),
    ("Indian Institute of Technology Kanpur", "Kanpur", "Uttar Pradesh"),
    ("Indian Institute of Technology Kharagpur", "Kharagpur", "West Bengal"),
    ("Indian Institute of Technology Roorkee", "Roorkee", "Uttarakhand"),
    ("Indian Institute of Technology Guwahati", "Guwahati", "Assam"),
    ("Indian Institute of Technology Hyderabad", "Sangareddy", "Telangana"),
    ("Indian Institute of Technology Indore", "Indore", "Madhya Pradesh"),
    ("Indian Institute of Technology (BHU) Varanasi", "Varanasi", "Uttar Pradesh"),
    ("National Institute of Technology Tiruchirappalli", "Tiruchirappalli", "Tamil Nadu"),
    ("National Institute of Technology Karnataka, Surathkal", "Mangaluru", "Karnataka"),
    ("National Institute of Technology Warangal", "Warangal", "Telangana"),
    ("National Institute of Technology Calicut", "Kozhikode", "Kerala"),
    ("National Institute of Technology Rourkela", "Rourkela", "Odisha"),
    ("Motilal Nehru National Institute of Technology Allahabad", "Prayagraj", "Uttar Pradesh"),
    ("Malaviya National Institute of Technology Jaipur", "Jaipur", "Rajasthan"),
    ("Maulana Azad National Institute of Technology Bhopal", "Bhopal", "Madhya Pradesh"),
    ("Visvesvaraya National Institute of Technology Nagpur", "Nagpur", "Maharashtra"),
    ("Sardar Vallabhbhai National Institute of Technology Surat", "Surat", "Gujarat"),
    ("International Institute of Information Technology Hyderabad", "Hyderabad", "Telangana"),
    ("International Institute of Information Technology Bangalore", "Bengaluru", "Karnataka"),
    ("Indraprastha Institute of Information Technology Delhi", "New Delhi", "Delhi"),
    ("Birla Institute of Technology and Science, Pilani", "Pilani", "Rajasthan"),
    ("Delhi Technological University", "New Delhi", "Delhi"),
    ("Netaji Subhas University of Technology", "New Delhi", "Delhi"),
    ("Jadavpur University", "Kolkata", "West Bengal"),
    ("Anna University", "Chennai", "Tamil Nadu"),
    ("College of Engineering Pune", "Pune", "Maharashtra"),
    ("Veermata Jijabai Technological Institute", "Mumbai", "Maharashtra"),
    ("Sardar Patel Institute of Technology", "Mumbai", "Maharashtra"),
    ("Vellore Institute of Technology", "Vellore", "Tamil Nadu"),
    ("SRM Institute of Science and Technology", "Chennai", "Tamil Nadu"),
    ("PSG College of Technology", "Coimbatore", "Tamil Nadu"),
    ("R.V. College of Engineering", "Bengaluru", "Karnataka"),
    ("BMS College of Engineering", "Bengaluru", "Karnataka"),
    ("M.S. Ramaiah Institute of Technology", "Bengaluru", "Karnataka"),
    ("PES University", "Bengaluru", "Karnataka"),
    ("Manipal Institute of Technology", "Manipal", "Karnataka"),
    ("Thapar Institute of Engineering and Technology", "Patiala", "Punjab"),
    ("Punjab Engineering College", "Chandigarh", "Chandigarh"),
    ("University of Delhi", "New Delhi", "Delhi"),
    ("University of Mumbai", "Mumbai", "Maharashtra"),
    ("Savitribai Phule Pune University", "Pune", "Maharashtra"),
    ("Christ University", "Bengaluru", "Karnataka"),
    ("Loyola College", "Chennai", "Tamil Nadu"),
    ("Presidency University", "Kolkata", "West Bengal"),
    ("Cochin University of Science and Technology", "Kochi", "Kerala"),
    ("College of Engineering Trivandrum", "Thiruvananthapuram", "Kerala"),
    ("Nirma University", "Ahmedabad", "Gujarat"),
]


@transaction.atomic
def seed_reference_colleges() -> tuple[int, int]:
    """
    Idempotently seeds curated real Indian colleges into ReferenceCollege.
    Returns (created_count, total_count).
    """
    created = 0
    for name, city, state in CURATED_COLLEGES:
        _, was_created = ReferenceCollege.objects.update_or_create(
            name=name,
            defaults={"city": city, "state": state, "is_verified": True},
        )
        if was_created:
            created += 1
    return created, len(CURATED_COLLEGES)


class Command(BaseCommand):
    help = "Idempotently seed curated, verified Indian colleges into ReferenceCollege."

    def handle(self, *args, **options):
        created, total = seed_reference_colleges()
        self.stdout.write(
            self.style.SUCCESS(
                f"Curated college seeding complete: {created} created, {total} total verified institutions."
            )
        )
