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


class DuplicateAchievementError(AchievementError, ValueError):
    pass


class AchievementNotFoundError(AchievementError, LookupError):
    pass


class InvalidAchievementRecordError(AchievementError, TypeError):
    pass


class AchievementConditionNotMetError(AchievementError, ValueError):
    pass
