"""Sinhala and Tamil for Phase 7: low-data mode, the installable app and the offline page. Merged by
scripts/build_translations.py; terms follow docs/glossary.md."""

TR: dict[str, tuple[str, str]] = {
    # Phase 8: profile photos are shown with names; the approved NGO's tour shows events
    "Publish food drives and volunteer days here. People can join, and you see who is coming.": (
        "ආහාර එකතු කිරීම් සහ ස්වේච්ඡා සේවා දින මෙහි ප්‍රකාශ කරන්න. අයට සම්බන්ධ විය හැකි අතර, එන්නේ කවුදැයි ඔබට පෙනේ.",
        "உணவு சேகரிப்புகளையும் தன்னார்வப் பணி நாட்களையும் இங்கே வெளியிடுங்கள். மக்கள் இணையலாம்; யார் வருகிறார்கள் என்பதை நீங்கள் காண்பீர்கள்.",
    ),
    "Shown with your name on your profile and to people you share food with.": (
        "ඔබගේ පැතිකඩෙහි සහ ඔබ සමඟ ආහාර බෙදා ගන්නා අයට ඔබගේ නම සමඟ පෙන්වයි.",
        "உங்கள் சுயவிவரத்திலும் நீங்கள் உணவு பகிர்ந்துகொள்பவர்களுக்கும் உங்கள் பெயருடன் காட்டப்படும்.",
    ),
    "Your profile photo, if you add one, is shown with your name wherever your name appears.": (
        "ඔබ පැතිකඩ ඡායාරූපයක් එක් කළහොත්, ඔබගේ නම පෙන්වන සෑම තැනකම එය ඔබගේ නම සමඟ පෙන්වයි.",
        "நீங்கள் சுயவிவரப் புகைப்படம் சேர்த்தால், உங்கள் பெயர் தோன்றும் எல்லா இடங்களிலும் அது உங்கள் பெயருடன் காட்டப்படும்.",
    ),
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
