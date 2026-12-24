from django.core.management.base import BaseCommand
from apps.interviews.models import DSAPracticeProblem


class Command(BaseCommand):
    help = "Seeds original algorithmic and data structures practice challenges"

    def handle(self, *args, **options):
        self.stdout.write("Seeding DSA practice problems...")

        problems_data = [
            {
                "title": "Pair Target Sum in Sensor Logs",
                "slug": "pair-target-sum",
                "difficulty": "easy",
                "topic": "Arrays & Hash Maps",
                "description": "Given an array of integer sensor readings and a target value, return the indices of the two readings that add up to the target in linear O(N) time.",
                "starter_code": "def find_target_pair(readings: list[int], target: int) -> list[int]:\n    # Implement O(N) solution using a hash map\n    pass\n",
                "test_cases": [
                    {"entrypoint": "find_target_pair", "args": [[2, 7, 11, 15], 9], "expected": [0, 1]},
                    {"entrypoint": "find_target_pair", "args": [[3, 2, 4], 6], "expected": [1, 2]},
                ],
            },
            {
                "title": "Validate Structured Tag Enclosures",
                "slug": "validate-tag-enclosures",
                "difficulty": "easy",
                "topic": "Stacks",
                "description": "Given a string containing parentheses, square brackets, and curly braces, determine if the input enclosure string is syntactically valid and balanced.",
                "starter_code": "def is_valid_enclosure(s: str) -> bool:\n    # Implement stack-based balance validator\n    pass\n",
                "test_cases": [
                    {"entrypoint": "is_valid_enclosure", "args": ["()[]{}"], "expected": True},
                    {"entrypoint": "is_valid_enclosure", "args": ["(]"], "expected": False},
                ],
            },
            {
                "title": "Continuous Window Unique Metric Count",
                "slug": "unique-metric-window",
                "difficulty": "medium",
                "topic": "Sliding Window",
                "description": "Find the length of the longest continuous substring without any repeating characters in a stream buffer.",
                "starter_code": "def longest_unique_window(buffer: str) -> int:\n    # Implement sliding window algorithm\n    pass\n",
                "test_cases": [
                    {"entrypoint": "longest_unique_window", "args": ["abcabcbb"], "expected": 3},
                    {"entrypoint": "longest_unique_window", "args": ["bbbbb"], "expected": 1},
                ],
            },
            {
                "title": "Consolidate Overlapping Time Intervals",
                "slug": "consolidate-intervals",
                "difficulty": "medium",
                "topic": "Intervals & Sorting",
                "description": "Given a collection of calendar intervals with start and end times, merge all overlapping intervals into non-overlapping consolidated ranges.",
                "starter_code": "def merge_intervals(intervals: list[list[int]]) -> list[list[int]]:\n    # Sort intervals and merge in single pass\n    pass\n",
                "test_cases": [
                    {"entrypoint": "merge_intervals", "args": [[[1, 3], [2, 6], [8, 10]]], "expected": [[1, 6], [8, 10]]},
                ],
            },
            {
                "title": "In-Memory Least Recently Used Buffer",
                "slug": "lru-buffer-cache",
                "difficulty": "hard",
                "topic": "Data Structure Design",
                "description": "Design an in-memory cache data structure that operates under a maximum capacity limit and evicts the least recently accessed key in O(1) time.",
                "starter_code": "class LRUBuffer:\n    def __init__(self, capacity: int):\n        pass\n    def get(self, key: int) -> int:\n        pass\n    def put(self, key: int, value: int) -> None:\n        pass\n",
                "test_cases": [],
            },
        ]

        count = 0
        for item in problems_data:
            _, created = DSAPracticeProblem.objects.update_or_create(
                slug=item["slug"],
                defaults=item,
            )
            count += 1

        self.stdout.write(self.style.SUCCESS(f"Successfully seeded {count} DSA practice challenges."))
