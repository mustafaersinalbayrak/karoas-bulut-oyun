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


class FriendshipError(AchievementError):
    pass


class SelfFriendshipError(FriendshipError, ValueError):
    pass


class DuplicateFriendshipError(FriendshipError, ValueError):
    pass


class FriendshipNotFoundError(FriendshipError, LookupError):
    pass
