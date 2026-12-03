class AchievementError(Exception):
    pass


class InvalidAchievementPointsError(AchievementError, ValueError):
    pass


class InvalidAchievementIdError(AchievementError, ValueError):
    pass


class InvalidAchievementStateError(AchievementError, ValueError):
    pass


class AchievementAlreadyUnlockedError(InvalidAchievementStateError):
    pass


class InvalidAchievementRuleError(AchievementError, ValueError):
    pass
