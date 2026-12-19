"""Arabic versions of the rule messages. English stays the source; Arabic is shown when the user's language is Arabic.
Patterns are matched against the exact English text the rules produce (tests/test_messages.py scans every raise)."""
from __future__ import annotations

import re

_P = [
    (r"^Enter a decimal as text\.$", "أدخل الكمية بصيغة رقم عشري"),
    (r"^Invalid decimal quantity\.$", "الكمية العشرية غير صالحة"),
    (r"^Quantity must fit the allowed range and three decimal places\.$", "أدخل كمية ضمن النطاق المسموح وبحد أقصى ثلاث خانات عشرية"),
    (r"^Action is not available in this state\.$", "الإجراء غير متاح في الحالة الحالية"),
    (r"^Receipt cannot exceed the ordered quantity\.$", "كمية الاستلام لا يمكن أن تتجاوز الكمية المطلوبة"),
    (r"^Usage cannot exceed the quantity actually received\.$", "كمية الاستخدام لا يمكن أن تتجاوز الكمية المستلمة فعلاً"),
    (r"^Invalid cumulative meter hours$", "قيمة الساعات التراكمية للعدّاد غير صالحة"),
    (r"^hours cannot be negative$", "لا يمكن أن تكون الساعات سالبة"),
    (r"^(.+) is not one of (.+)$", "القيمة {0} ليست من القيم المسموحة {1}"),
    (r"^no session user$", "لا يوجد مستخدم مسجّل الدخول"),
    (r"^requester is set by the server; a different requester was supplied$", "مقدّم الطلب يحدده الخادم، ولا يمكن إرسال مقدّم مختلف"),
    (r"^an AI-drafted proposal must carry its source records$", "المقترح المصاغ آليًا يجب أن يحمل سجلاته المصدرية"),
    (r"^proposal is (.+), not Pending$", "حالة المقترح {0} وليست معلّقة"),
    (r"^no approver$", "لا يوجد معتمد"),
    (r"^no one can approve their own proposal$", "لا أحد يعتمد مقترحه بنفسه"),
    (r"^unknown gate criteria: (.+)$", "معايير بوابة غير معروفة: {0}"),
    (r"^pilot rig is not in the fleet$", "الحفارة التجريبية ليست ضمن الأسطول"),
    (r"^waves would be (.+), the review needs (.+)$", "الدفعات ستكون {0} والمراجعة تطلب {1}"),
    (r"^end must be after start$", "النهاية يجب أن تكون بعد البداية"),
    (r"^negative hours for (.+) on (.+)$", "ساعات سالبة للشخص {0} على الحفارة {1}"),
    (r"^fingerprint must be at least (\d+) characters, got (\d+)$", "البصمة يجب ألا تقل عن {0} حرفًا، والمُدخل {1}"),
    (r"^the signing app build must be logged$", "يجب تسجيل إصدار تطبيق التوقيع"),
    (r"^tour end must be after tour start$", "نهاية الوردية يجب أن تكون بعد بدايتها"),
    (r"^activity (\d+): end must be after start$", "النشاط {0}: النهاية يجب أن تكون بعد البداية"),
    (r"^activity (\d+): outside the tour window$", "النشاط {0}: خارج وقت الوردية"),
    (r"^activity (\d+): operation code (.+) is not (\d+)-(\d+)$", "النشاط {0}: رمز العملية {1} ليس بين {2} و{3}"),
    (r"^activity (\d+): overlaps the one before$", "النشاط {0}: يتداخل مع الذي قبله"),
    (r"^crew row (\d+): hours (.+) outside 0-24$", "صف الطاقم {0}: الساعات {1} خارج المدى 0 إلى 24"),
    (r"^crew row (\d+): name is empty$", "صف الطاقم {0}: الاسم فارغ"),
    (r"^A signer is required to submit a daily report$", "يلزم موقّع لإرسال التقرير اليومي"),
    (r"^The requester cannot be changed$", "لا يمكن تغيير مقدّم الطلب"),
    (r"^A decided proposal cannot change status$", "لا يمكن تغيير حالة مقترح تم البتّ فيه"),
    (r"^Hours cannot be negative$", "لا يمكن أن تكون الساعات سالبة"),
    (r"^(\w+) cannot be negative$", "القيمة {0} لا يمكن أن تكون سالبة"),
    (r"^offline$", "لا يوجد اتصال"),
    (r"^client id already used on this tablet$", "معرّف العميل مستخدم من قبل على هذا الجهاز اللوحي"),
    (r"^client_id is required$", "معرّف العميل مطلوب"),
    (r"^A written reason is required to reopen a signed report$", "يلزم سبب مكتوب لإعادة فتح تقرير موقّع"),
    (r"^This operation code already has a class$", "هذا الرمز له فئة بالفعل"),
    (r"^Login required$", "يلزم تسجيل الدخول"),
]
_C = [(re.compile(p, re.S), a) for p, a in _P]


def translate(message: str, lang: str = "ar") -> str:
    if not lang or not lang.lower().startswith("ar"):
        return message
    out = []
    for line in message.split("<br>"):
        for rx, ar in _C:
            m = rx.match(line)
            if m:
                line = ar.format(*m.groups())
                break
        out.append(line)
    return "<br>".join(out)
