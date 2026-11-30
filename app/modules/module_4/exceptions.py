class AchievementError(Exception):
    pass


class InvalidAchievementPointsError(AchievementError, ValueError):
    pass
