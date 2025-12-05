from models.Language import Language

TEXTS = {
    Language.ARABIC: {
        "create_account_group_reply": (
            "👋 مرحباً <b>{}</b>!\n\n"
            "🔗 رابطك الشخصي للتسجيل: <a href='{}'>رابط التسجيل</a>\n"
            "⬇️ لتحميل التطبيق: <a href='{}'>رابط التحميل</a>\n"
            "⚽️ تسجيل الرياضة: <a href='{}'>رابط الرياضة</a>\n"
            "استخدم هذا الرابط حتى نتمكّن من تتبع مكافآتك 🎁\n\n"
            "<i><b>أنشئ حسابك بنقرة واحدة ولا تنسى الاحتفاظ برقم اللاعب وكلمة المرور</b></i>\n\n"
        ),
        "create_account_important_note": "هام جداً: عند التسجيل، يجب اختيار {} كدولة و{} كعملة، إذا اخترت غير ذلك، لن تتمكن من الإيداع أو السحب.",
        "link_sent_in_private": "📩 تم إرسال الرابط في الخاص ✅",
        "start_chat_first": "يرجى فتح محادثة خاصة معي أولاً ثم إعادة إرسال كلمة حساب ❗️",
        "account_link_success": "تم ربط الحساب <code>{}</code> بمعرفك بنجاح ✅",
    },
    Language.ENGLISH: {
        "create_account_group_reply": (
            "👋 Hello <b>{}</b>!\n\n"
            "🔗 Your Personal link to register: <a href='{}'>Registeration Link</a>\n"
            "⬇️ Download the app: <a href='{}'>Download Link</a>\n"
            "⚽️ Sport registration: <a href='{}'>Sport Registration Link</a>\n"
            "🎁 Use This link to be able to keep track of your rewards\n\n"
            "<i><b>Create your account with one click and don't forget to save your account's palyer id and password.</b></i>\n\n"
        ),
        "create_account_important_note": "IMPORTANT: When registering, you MUST select {} as your country and {} as your currency. Otherwise, you will not be able to deposit or withdraw.",
        "link_sent_in_private": "📩 Registeration link was sent in private, check your inbox ✅",
        "start_chat_first": "Please start a chat with me first and then resend the last message you sent ❗️",
        "account_link_success": "Account <code>{}</code> link success ✅",
    },
}
