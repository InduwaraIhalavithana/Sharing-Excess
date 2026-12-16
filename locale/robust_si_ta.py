"""Sinhala and Tamil for audit 3, fix phase 1 (the 500 page, the notification fallback line, the phone error).
Merged by scripts/build_translations.py. Words follow the project glossary: Notifications = දැනුම්දීම් / அறிவிப்புகள்."""

TR: dict[str, tuple[str, str]] = {
    "Something went wrong": ("යමක් වැරදී ඇත", "ஏதோ தவறு நடந்தது"),
    "The problem has been logged. Please try again in a moment.": (
        "ගැටලුව සටහන් කර ඇත. කරුණාකර මද වේලාවකින් නැවත උත්සාහ කරන්න.",
        "சிக்கல் பதிவு செய்யப்பட்டது. சிறிது நேரத்தில் மீண்டும் முயற்சிக்கவும்.",
    ),
    "Enter a Sri Lankan phone number, like 077 123 4567 or +94 77 123 4567.": (
        "ශ්‍රී ලංකා දුරකථන අංකයක් ඇතුළත් කරන්න, උදා: 077 123 4567 හෝ +94 77 123 4567.",
        "இலங்கை கைபேசி எண்ணை உள்ளிடவும், எ.கா: 077 123 4567 அல்லது +94 77 123 4567.",
    ),
    "Notification": ("දැනුම්දීම", "அறிவிப்பு"),
    "This notification can no longer be shown.": (
        "මෙම දැනුම්දීම තවදුරටත් පෙන්විය නොහැක.",
        "இந்த அறிவிப்பை இனி காட்ட முடியாது.",
    ),
}
