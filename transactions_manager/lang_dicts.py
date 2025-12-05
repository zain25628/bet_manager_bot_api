from models.Language import Language

TRANSACTION_TYPES = {
    Language.ARABIC: {
        "deposit": "الإيداع",
        "withdraw": "السحب",
    },
    Language.ENGLISH: {
        "deposit": "Deposit",
        "withdraw": "Withdrawal",
    },
}

TRANSACTION_DATA = {
    Language.ARABIC: {
        "payment_method_id": "وسيلة الدفع",
        "account_number": "رقم الحساب",
        "receipt_id": "رقم العملية",
        "amount": "المبلغ",
        "currency": "العملة",
        "withdrawal_code": "كود السحب",
        "payment_info": "معلومات الدفع",
    },
    Language.ENGLISH: {
        "payment_method_id": "Payment Method",
        "account_number": "Account Number",
        "receipt_id": "Receipt ID",
        "amount": "Amount",
        "currency": "Currency",
        "withdrawal_code": "Withdrawal Code",
        "payment_info": "Payment Info",
    },
}

TEXTS = {
    Language.ARABIC: {
        "session_link": "🔗 Private {} session link:\n{}",
        "receipt_in_withdraw_session": "الإيصالات مقبولة في جلسات الإيداع فقط، معلومات السحب يجب إرسالها يدوياً.",
        "text_extracted_from_photo": (
            "تم استخراج النص من الصورة:\n\n"
            "<code>{}</code>\n"
            "ولكن لدينا معلومات ضرورية مفقودة: ({}). الرجاء إرسالهم بشكل يدوي"
        ),
        "receipt_verified_success": (
            "تم تحليل الصورة بنجاح، المعلومات الضرورية تم استخراجها:\n\n"
            "<code>{}</code>\n\n"
            "الرجاء الضغط على OK في حال كانت المعلومات صحيحة."
        ),
        "duplicate_receipt_id": "رقم عملية مكرر ❗️",
        "duplicate_withdrawal_code": "كود سحب مكرر ❗️",
        "deposit_limit_exceeded": "نواجه بعض المشاكل التقنية مع طلبات الإيداع، قد يستغرق الأمر بضع دقائق",
        "withdrawals_delay": "\n\n طلبات السحب تحتاج <b>من 1 إلى 24 ساعة</b> لتتم معالجتها.",
        "required_data_completed": (
            "تم الحصول على جميع المعلومات الضرورية:\n\n"
            "<code>{}</code>\n\n"
            "الرجاء الضغط على OK في حال كانت المعلومات صحيحة."
        ),
        "missing_required": (
            "بعض المعلومات  الضرورية لم يتم الحصول عليها:\n\n"
            "<code>{}</code>\n"
            "الرجاء إرسالها بشكل يدوي"
        ),
        "player_account_set": "تم اختيار رقم الحساب",
        "payment_method_set": "تم اختيار وسيلة الدفع",
        "payemnt_method_info": (
            "تفاصيل الدفع الخاصة ب <b>{}</b>:\n"
            "<code>{}</code>\n"
            "الرجاء إرسال صورة لإيصال الدفع عند إتمام العملية."
        ),
        "provide_withdrawal_info": "الرجاء إرسال <b>كود السحب ومعلومات محفظتك</b>.",
        "transaction_under_review_closing_in_5": "العملية قيد المعالجة، سيتم إغلاق هذه الجلسة بعد 5 ثواني",
        "create_account_group_reply": (
            "👋 مرحباً <b>{}</b>!\n\n"
            "🔗 رابطك الشخصي للتسجيل: <a href='{}'>رابط التسجيل</a>\n"
            "⬇️ لتحميل التطبيق: <a href='{}'>رابط التحميل</a>\n"
            "⚽️ تسجيل الرياضة: <a href='{}'>رابط الرياضة</a>\n"
            "استخدم هذا الرابط حتى نتمكّن من تتبع مكافآتك 🎁\n\n"
            "<i><b>أنشئ حسابك بنقرة واحدة ولا تنسى الاحتفاظ برقم اللاعب وكلمة المرور</b></i>\n\n"
        ),
        "you_dont_have_an_account": "ليس لديك حساب بعد ❗️",
        "link_sent_in_private": "📩 تم إرسال الرابط في الخاص ✅",
        "choose_payment_method": "اختر وسيلة الدفع",
        "choose_account_number": "اختر رقم حساب اللاعب",
        "deposit_done": "تم تنفيذ الإيداع رقم <code>{}</code>",
        "deposit_failed": "فشل الإيداع رقم <code>{}</code>, السبب: {}",
        "deposit_limit_exceeded": "هناك أعمال صيانة تجري على البوت حالياً، قد تتأخر الإيداعات بعض الوقت",
        "deposit_approved": "تمت الموافقة على الإيداع رقم <code>{}</code> وإضافة {} {} إلى حسابك <code>{}</code>",
        "withdraw_approved": "تمت الموافقة على السحب رقم <code>{}</code> لكود السحب <code>{}</code> لحساب اللاعب <code>{}</code>",
        "transaction_declined": (
            "للأسف، تم رفض طلب {} رقم <code>{}</code>\n" "السبب:\n{}"
        ),
        "receipt_id_invalid": "رقم العملية الذي قمت بإرساله غير صالح.",
        "set_payment_method_first": "عليك اختيار وسيلة الدفع قبل إرسال رقم العملية.",
        "extracting_text_from_photo": "نقوم باستخراج تفاصيل الإيداع من الصورة، الرجاء الانتظار...",
    },
    Language.ENGLISH: {
        "session_link": "🔗 Private {} session link:\n{}",
        "receipt_in_withdraw_session": "Receipts can only be send in deposit sessions, withdraw info must be provided.",
        "text_extracted_from_photo": (
            "text extracted from photo:\n\n"
            "<code>{}</code>\n"
            "but we have a missing details: ({}). Please provide them"
        ),
        "receipt_verified_success": (
            "Receipt verified successfully, required fields extracted:\n\n"
            "<code>{}</code>\n\n"
            "You can Press OK if all the information are correct."
        ),
        "duplicate_receipt_id": "Duplicate Receipt ID ❗️",
        "duplicate_withdrawal_code": "Duplicate Withdrawal Code ❗️",
        "deposit_limit_exceeded": "We're facing a technical problem with deposits at the moment so all deposit orders will be processed after about 5 minutes",
        "withdrawals_delay": "\n\nNote that withdrawal take <b>from 1 up to 24 hours</b> to complete",
        "required_data_completed": (
            "Required data completed:\n\n"
            "<code>{}</code>\n\n"
            "You can Press OK if all the information are correct."
        ),
        "missing_required": (
            "Required fields not yet provided:\n\n"
            "<code>{}</code>\n"
            "Please provide them manualy."
        ),
        "player_account_set": "Player Account Set",
        "payment_method_set": "Payment Method Set",
        "provide_withdrawal_info": "Please Provide the <b>Withdrawal Code</b> and your <b>Payment Info</b>.",
        "payemnt_method_info": (
            "The Payment info of <b>{}</b>:\n"
            "<code>{}</code>\n"
            "Please send a photo of the receipt after completing the transaction."
        ),
        "transaction_under_review_closing_in_5": "your transaction is under review, we'll close this session after 5 seconds",
        "create_account_group_reply": (
            "👋 Hello <b>{}</b>!\n\n"
            "🔗 Your Personal link to register: <a href='{}'>Registeration Link</a>\n"
            "⬇️ Download the app: <a href='{}'>Download Link</a>\n"
            "⚽️ Sport registration: <a href='{}'>Sport Registration Link</a>\n"
            "🎁 Use This link to be able to keep track of your rewards\n\n"
            "<i><b>Create your account with one click and don't forget to save your account's palyer id and password.</b></i>\n\n"
        ),
        "you_dont_have_an_account": "You don't have an account yet ❗️",
        "link_sent_in_private": "📩 Registeration link was sent in private, check your inbox ✅",
        "choose_payment_method": "Choose a payment method",
        "choose_account_number": "Choose the player account id",
        "deposit_done": "Deposit number <code>{}</code> is done",
        "deposit_failed": "Deposit number <code>{}</code> failed, reason: {}",
        "deposit_limit_exceeded": "We're facing a technical problem with deposits at the moment so deposit orders may be delayed",
        "deposit_approved": "Deposit number <code>{}</code> has been approved and a <b>{} {}</b> is added to your account <code>{}</code>",
        "withdraw_approved": "Withdrawal number <code>{}</code> has been approved for the code <code>{}</code> on account <code>{}</code>",
        "transaction_declined": (
            "Unfortunatly, {} number <code>{}</code> has been decline\n" "Reason:\n{}"
        ),
        "receipt_id_invalid": "The Receipt ID you provided is invalid.",
        "set_payment_method_first": "You must choose a payment method before providing a receipt id.",
        "extracting_text_from_photo": "Extracting deposit details from photo, please wait...",
    },
}


BUTTONS = {}
