from .base import AchievementBase
from .exceptions import DuplicateFriendshipError
from .implementations import (
    AchievementService,
    SkillAchievement,
    SocialAchievement,
    StoryAchievement,
)


def acilanlari_yaz(basarimlar: list[AchievementBase]) -> None:
    if not basarimlar:
        print("Bu oturumda yeni başarım açılmadı.")
        return

    for basarim in basarimlar:
        print(f"{basarim.achievement_id} açıldı (+{basarim.calculate_awarded_points()} puan)")


def main() -> None:
    servis = AchievementService()
    oyuncu = "oyuncu-1"
    oyun = "bulut-macerasi"
    bolum = "İlk Bölüm"

    hikaye = StoryAchievement.from_dict({
        "achievement_id": "ilk-bolum",
        "player_id": oyuncu,
        "game_id": oyun,
        "points": 20,
        "chapter_name": bolum,
    })
    beceri = SkillAchievement("yuksek-skor", oyuncu, oyun, 30, 100, 1.5)
    sosyal = SocialAchievement("takim-oyunu", oyuncu, oyun, 15, 2, 1)
    for basarim in (hikaye, beceri, sosyal):
        servis.add_achievement(basarim)
        servis.start_progress(basarim.achievement_id)

    servis.add_friend(oyuncu, "oyuncu-2")
    servis.add_friend(oyuncu, "oyuncu-3")
    try:
        servis.add_friend("oyuncu-2", oyuncu)
    except DuplicateFriendshipError as hata:
        print(hata)

    print("Arkadaş listesi", ", ".join(servis.list_friends(oyuncu)))
    ilk_oturum = servis.update_progress_from_session(
        oyuncu,
        oyun,
        15,
        context={"chapter_name": bolum, "completion_percent": 60, "score": 80},
        session_id="oturum-1",
    )
    acilanlari_yaz(ilk_oturum)
    print(f"Bölüm ilerlemesi %{hikaye.completion_percent}")

    ikinci_oturum = servis.update_progress_from_session(
        oyuncu,
        oyun,
        25,
        context={
            "chapter_name": bolum,
            "completion_percent": 100,
            "score": 110,
            "coop_sessions": 1,
        },
        session_id="oturum-2",
    )
    acilanlari_yaz(ikinci_oturum)
    print(f"Oynanan süre {servis.get_played_minutes(oyuncu, oyun)} dk")
    print(f"Toplam puan {servis.calculate_total_points(oyuncu)}")

    servis.revoke_achievement(beceri.achievement_id)
    print("Beceri başarımı geri alındı.")

    rakip = SkillAchievement("rakip-skoru", "oyuncu-2", oyun, 25, 50)
    servis.add_achievement(rakip)
    servis.start_progress(rakip.achievement_id)
    servis.unlock_achievement(rakip.achievement_id, {"score": 70})

    print("Liderlik tablosu")
    for sira, (oyuncu_id, toplam) in enumerate(servis.get_top_players(), 1):
        print(AchievementBase.format_leaderboard_row(sira, oyuncu_id, toplam))


if __name__ == "__main__":
    main()
