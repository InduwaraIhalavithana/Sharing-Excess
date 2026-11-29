"""Sinhala and Tamil for Phase 5: alerts, reminders, emails and browser notifications. Merged by
scripts/build_translations.py; terms follow docs/glossary.md."""

TR: dict[str, tuple[str, str]] = {
    "You will no longer get event emails.": ("ඔබට තවදුරටත් වැඩසටහන් ඊමේල් නොලැබේ.", "இனி உங்களுக்கு நிகழ்வு மின்னஞ்சல்கள் வராது."),
    "New food near you: %(food)s": ("ඔබ අසල නව ආහාර: %(food)s", "உங்கள் அருகில் புதிய உணவு: %(food)s"),
    "%(qty)s %(unit)s in %(area)s, %(district)s. Request it before it is gone.": (
        "%(area)s, %(district)s හි %(unit)s %(qty)sක්. අවසන් වීමට පෙර ඉල්ලන්න.",
        "%(area)s, %(district)s இல் %(qty)s %(unit)s. தீர்வதற்குள் கோரவும்.",
    ),
    "%(who)s is waiting for your answer": ("%(who)s ඔබගේ පිළිතුර බලාපොරොත්තුවෙන් සිටී", "%(who)s உங்கள் பதிலுக்காகக் காத்திருக்கிறார்"),
    "%(qty)s %(unit)s of %(food)s is held for them until you accept or decline.": (
        "ඔබ පිළිගන්නා හෝ ප්‍රතික්ෂේප කරන තුරු %(food)s %(unit)s %(qty)sක් ඔවුන් වෙනුවෙන් වෙන් කර ඇත.",
        "நீங்கள் ஏற்கும் அல்லது நிராகரிக்கும் வரை %(food)s %(qty)s %(unit)s அவர்களுக்காக ஒதுக்கப்பட்டுள்ளது.",
    ),
    "Collect your food soon": ("ඔබගේ ආහාර ඉක්මනින් ලබා ගන්න", "உங்கள் உணவை விரைவில் பெறவும்"),
    "%(food)s expires in less than an hour. Arrange the pickup with the donor now.": (
        "%(food)s පැයකටත් අඩු කාලයකින් කල් ඉකුත් වේ. දැන්ම දායකයා සමඟ ලබා ගැනීම සකස් කරන්න.",
        "%(food)s ஒரு மணி நேரத்துக்குள் காலாவதியாகும். இப்போதே நன்கொடையாளருடன் எடுத்தலை ஏற்பாடு செய்யவும்.",
    ),
    "Your event starts in an hour": ("ඔබගේ වැඩසටහන පැයකින් ආරම්භ වේ", "உங்கள் நிகழ்வு ஒரு மணி நேரத்தில் தொடங்கும்"),
    "Your event is starting": ("ඔබගේ වැඩසටහන දැන් ආරම්භ වේ", "உங்கள் நிகழ்வு இப்போது தொடங்குகிறது"),
    "%(event)s at %(place)s.": ("%(place)s හි %(event)s.", "%(place)s இல் %(event)s."),
    "Turn off on this device": ("මෙම උපාංගයේ නවත්වන්න", "இந்தச் சாதனத்தில் அணைக்கவும்"),
    "Turn on for this device": ("මෙම උපාංගය සඳහා සක්‍රිය කරන්න", "இந்தச் சாதனத்துக்கு இயக்கவும்"),
    "Notifications are blocked for this site in your browser settings.": (
        "ඔබගේ බ්‍රවුසර සැකසුම්වල මෙම වෙබ් අඩවියට දැනුම්දීම් අවහිර කර ඇත.",
        "உங்கள் உலாவி அமைப்புகளில் இந்தத் தளத்துக்கு அறிவிப்புகள் தடுக்கப்பட்டுள்ளன.",
    ),
    "This browser cannot show notifications. On iPhone, add the site to your home screen first.": (
        "මෙම බ්‍රවුසරයට දැනුම්දීම් පෙන්විය නොහැක. iPhone හි, පළමුව වෙබ් අඩවිය ඔබගේ මුල් තිරයට එක් කරන්න.",
        "இந்த உலாவியால் அறிவிப்புகளைக் காட்ட முடியாது. iPhone இல், முதலில் தளத்தை முகப்புத் திரையில் சேர்க்கவும்.",
    ),
    "Browser notifications": ("බ්‍රවුසර දැනුම්දීම්", "உலாவி அறிவிப்புகள்"),
    "Get your notifications on this device even when the site is closed. Each phone or computer is turned on separately.": (
        "වෙබ් අඩවිය වසා ඇති විටද මෙම උපාංගයේ ඔබගේ දැනුම්දීම් ලබාගන්න. සෑම දුරකථනයක්ම හෝ පරිගණකයක්ම වෙන වෙනම සක්‍රිය කළ යුතුය.",
        "தளம் மூடியிருக்கும்போதும் இந்தச் சாதனத்தில் அறிவிப்புகளைப் பெறவும். ஒவ்வொரு கைபேசியையும் கணினியையும் தனித்தனியாக இயக்க வேண்டும்.",
    ),
    "Open Sharing Excess": ("Sharing Excess විවෘත කරන්න", "Sharing Excess ஐத் திறக்கவும்"),
    "You get this email because of your account on Sharing Excess.": (
        "Sharing Excess හි ඔබගේ ගිණුම නිසා ඔබට මෙම ඊමේල් ලැබේ.",
        "Sharing Excess இல் உள்ள உங்கள் கணக்கின் காரணமாக இந்த மின்னஞ்சல் உங்களுக்கு வருகிறது.",
    ),
    "Choose which emails you get": ("ඔබට ලැබෙන ඊමේල් තෝරන්න", "நீங்கள் பெறும் மின்னஞ்சல்களைத் தேர்ந்தெடுக்கவும்"),
    "Sharing Excess · Your week: %(meals)s meals shared": (
        "Sharing Excess · ඔබගේ සතිය: ආහාර වේල් %(meals)sක් බෙදාගෙන ඇත",
        "Sharing Excess · உங்கள் வாரம்: %(meals)s உணவுகள் பகிரப்பட்டன",
    ),
    "Thank you, %(name)s": ("ස්තුතියි, %(name)s", "நன்றி, %(name)s"),
    "Last week you shared %(meals)s meals and %(kg)s kg of food with people nearby.": (
        "පසුගිය සතියේ ඔබ අසල සිටින අය සමඟ ආහාර වේල් %(meals)sක් සහ ආහාර කි.ග්‍රෑ. %(kg)sක් බෙදාගත්තා.",
        "கடந்த வாரம் அருகிலுள்ளவர்களுடன் %(meals)s உணவுகளையும் %(kg)s கிலோ உணவையும் பகிர்ந்தீர்கள்.",
    ),
    "Open your dashboard": ("ඔබගේ උපකරණ පුවරුව විවෘත කරන්න", "உங்கள் கட்டுப்பாட்டுப் பலகையைத் திறக்கவும்"),
    "Photos (optional)": ("ඡායාරූප (අත්‍යවශ්‍ය නොවේ)", "புகைப்படங்கள் (விருப்பத்தேர்வு)"),
    "Up to 3. They are made smaller and location data is removed.": (
        "3ක් දක්වා. ඒවා කුඩා කර ස්ථාන දත්ත ඉවත් කෙරේ.",
        "3 வரை. அவை சிறிதாக்கப்பட்டு இருப்பிடத் தரவு அகற்றப்படும்.",
    ),
    "An event can have up to %(count)s photos.": (
        "වැඩසටහනකට ඡායාරූප %(count)sක් දක්වා තිබිය හැක.",
        "ஒரு நிகழ்வுக்கு %(count)s புகைப்படங்கள் வரை இருக்கலாம்.",
    ),
    "Photo %(n)s of the event": ("වැඩසටහනේ ඡායාරූපය %(n)s", "நிகழ்வின் புகைப்படம் %(n)s"),
    "browser subscription": ("බ්‍රවුසර දායකත්වය", "உலாவிச் சந்தா"),
    "browser subscriptions": ("බ්‍රවුසර දායකත්ව", "உலாவிச் சந்தாக்கள்"),
}
