"""Deterministic 100,000-book catalogue. Same seed, same shelf, every run."""
from __future__ import annotations

import random

SUBJECTS = [
    "تاريخ", "فلسفة", "شعر", "رواية", "قصص", "لغة", "نحو", "بلاغة", "فلك", "طب",
    "هندسة", "حساب", "جبر", "منطق", "جغرافيا", "زراعة", "صناعة", "تجارة", "قانون", "تربية",
]
MODIFIERS = [
    "المختصر", "المفيد", "الوسيط", "الوجيز", "الكبير", "الصغير", "الأول", "الثاني", "الحديث", "القديم",
]
PLACES = ["القاهرة", "الإسكندرية", "دمشق", "بغداد", "فاس", "تونس", "بيروت", "الرياض", "الخرطوم", "صنعاء"]
LEADS = [
    "المرآة", "النهر", "الباب", "الحكاية", "الظل", "المفتاح", "الرحلة", "الصوت", "الجسر", "الحديقة",
    "الخيط", "الغرفة", "الساعة", "الورقة", "النجمة", "الطريق", "الخزانة", "الحجر", "الريح", "الفجر",
    "الميزان", "القمر", "الشباك", "الدفتر", "المصباح", "الحصان", "السفينة", "الخريطة", "البئر", "الشمعة",
    "العمود", "الزهرة", "القوس", "السيف", "الرسالة", "الحبل", "الكرسي", "المطرقة", "الصندوق", "الشاطئ",
]
AUTHORS = [
    "أحمد بن علي", "مريم حسن", "خالد منصور", "سلمى عبد الله", "يوسف الشريف", "نور الدين",
    "هدى فتحي", "عمر الجابري", "ليلى سعيد", "مصطفى كامل", "رانيا فؤاد", "طارق زيدان",
]


def build(count=100_000, seed=7):
    books = []
    for i in range(count):
        pick = random.Random(seed + i)
        subject = pick.choice(SUBJECTS)
        modifier = pick.choice(MODIFIERS)
        place = pick.choice(PLACES)
        lead = pick.choice(LEADS)
        title = f"{lead}: {subject} {modifier} في {place} — ج{i + 1}"
        books.append({
            "id": i + 1,
            "title": title,
            "author": pick.choice(AUTHORS),
            "year": 1900 + pick.randrange(125),
            "shelf": f"{subject[:2]}-{pick.randrange(1, 41):02d}",
            "copies": pick.randrange(1, 5),
        })
    return books
