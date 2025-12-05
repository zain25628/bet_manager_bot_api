from collections import defaultdict
import models


class PostDistributor:
    def __init__(self):
        self.platforms: list[models.Platform] = []
        self.distribution_history = defaultdict(list)

    def add_platform(self, platform: models.Platform):
        self.platforms.append(platform)

    def calculate_priorities(self) -> list[models.Platform]:
        """Return platforms sorted by priority (highest first)"""
        # Sort by daily_quota descending, then by name for consistency
        return sorted(self.platforms, key=lambda p: (-p.daily_quota, p.name))

    def distribute_posts(self, available_posts: list[dict]):
        distribution = {}
        remaining_posts = 0

        if not self.platforms or not available_posts:
            return distribution, remaining_posts

        # Get platforms sorted by priority (highest first)
        sorted_platforms = self.calculate_priorities()
        total_requested = sum(p.daily_quota for p in self.platforms)

        # Case 1: Enough posts for all requests
        if len(available_posts) >= total_requested:
            start = 0
            for platform in sorted_platforms:
                end = start + platform.daily_quota
                distribution[platform.name] = available_posts[start:end]
                start = end
            remaining_posts = len(available_posts) - total_requested
            return distribution, remaining_posts

        # Case 2: Not enough for all requests, but enough for at least one per platform
        if len(available_posts) >= len(self.platforms):
            distribution = self._distribute_round_robin(
                sorted_platforms, available_posts
            )
            return distribution, remaining_posts

        # Case 3: Not enough posts for even one per platform
        distribution = self._distribute_scarce_posts(sorted_platforms, available_posts)
        return distribution, remaining_posts

    def _distribute_round_robin(
        self,
        sorted_platforms: list[models.Platform],
        available_posts: list[dict],
    ):
        distribution = {p.name: [] for p in sorted_platforms}
        remaining_posts = len(available_posts)
        post_index = 0

        while remaining_posts > 0 and post_index < len(available_posts):
            posts_distributed_this_round = 0

            for platform in sorted_platforms:
                if remaining_posts <= 0 or post_index >= len(available_posts):
                    break

                # Check if this platform still needs more posts
                if len(distribution[platform.name]) < platform.daily_quota:
                    distribution[platform.name].append(available_posts[post_index])
                    post_index += 1
                    remaining_posts -= 1
                    posts_distributed_this_round += 1

            # If we didn't distribute any posts in a full round, break
            if posts_distributed_this_round == 0:
                break

        return distribution

    def _distribute_scarce_posts(
        self,
        sorted_platforms: list[models.Platform],
        available_posts: list[dict],
    ):
        distribution = {p.name: [] for p in sorted_platforms}

        # Give one post to the highest priority platforms (until we run out)
        for i in range(min(len(available_posts), len(sorted_platforms))):
            distribution[sorted_platforms[i].name] = [available_posts[i]]

        return distribution

    def get_general_post_recipients(self, distribution: dict):
        """Get platforms that received no posts"""
        return [name for name, posts in distribution.items() if not posts]
