"""Sinhala and Tamil for Phase 7: low-data mode, the installable app and the offline page. Merged by
scripts/build_translations.py; terms follow docs/glossary.md."""

TR: dict[str, tuple[str, str]] = {
    "Install the app": ("යෙදුම ස්ථාපනය කරන්න", "செயலியை நிறுவவும்"),
    "Low-data mode: on": ("අඩු දත්ත ප්‍රකාරය: සක්‍රියයි", "குறைந்த தரவுப் பயன்முறை: இயக்கத்தில்"),
    "Low-data mode: off": ("අඩු දත්ත ප්‍රකාරය: අක්‍රියයි", "குறைந்த தரவுப் பயன்முறை: அணைக்கப்பட்டது"),
    "Low-data mode hides photos and maps until you ask for them, and uses your phone's own fonts. It is remembered on this device.": (
        "අඩු දත්ත ප්‍රකාරය ඔබ ඉල්ලන තුරු ඡායාරූප සහ සිතියම් සඟවා, ඔබගේ දුරකථනයේම අකුරු භාවිත කරයි. එය මෙම උපාංගයේ මතක තබා ගනී.",
        "குறைந்த தரவுப் பயன்முறை நீங்கள் கேட்கும் வரை படங்களையும் வரைபடங்களையும் மறைத்து, உங்கள் தொலைபேசியின் சொந்த எழுத்துருக்களைப் பயன்படுத்தும். இது இந்தச் சாதனத்தில் நினைவில் வைக்கப்படும்.",
    ),
    "Load the map (uses data)": ("සිතියම පූරණය කරන්න (දත්ත වැය වේ)", "வரைபடத்தை ஏற்றவும் (தரவு செலவாகும்)"),
    "No connection": ("සම්බන්ධතාවක් නැත", "இணைப்பு இல்லை"),
    "You are offline. Food, requests and messages need a connection, so nothing here is out of date.": (
        "ඔබ නොබැඳි තත්ත්වයේ සිටී. ආහාර, ඉල්ලීම් සහ පණිවිඩ සඳහා සම්බන්ධතාවක් අවශ්‍ය නිසා, මෙහි කිසිවක් පරණ තොරතුරු නොවේ.",
        "நீங்கள் இணைப்பில் இல்லை. உணவு, கோரிக்கைகள், செய்திகளுக்கு இணைப்பு தேவை; எனவே இங்கே பழைய தகவல் எதுவும் இல்லை.",
    ),
    "This page will work again as soon as you are back online.": (
        "ඔබ නැවත සම්බන්ධ වූ විගස මෙම පිටුව නැවත ක්‍රියා කරයි.",
        "நீங்கள் மீண்டும் இணைந்ததும் இந்தப் பக்கம் மீண்டும் செயல்படும்.",
    ),
    "Try again": ("නැවත උත්සාහ කරන්න", "மீண்டும் முயற்சிக்கவும்"),
}

PLURALS: dict[str, tuple[tuple[str, str], tuple[str, str]]] = {
    "Show the photo": (
        ("ඡායාරූපය පෙන්වන්න", "ඡායාරූප %(n)sම පෙන්වන්න"),
        ("படத்தைக் காட்டு", "%(n)s படங்களையும் காட்டு"),
    ),
}
