# بيانات مباريات كورتنا لايف

مستودع يحدّث جدول المباريات تلقائيًا كل 10 دقائق عبر GitHub Actions،
ويكتب النتيجة في `data/matches.json` لتقرأها مدونة بلوجر وتعرضها.

- المواعيد والنتائج بتوقيت مكة المكرمة (Asia/Riyadh).
- الأيام: أمس / اليوم / غدًا، مرتبة بأولوية الدوري الإسباني، ثم الإنجليزي،
  ثم دوري أبطال أوروبا، ثم بقية البطولات.
- مصدر البيانات: [تيفو](https://tifo.elyoxe.com) — يجب إبقاء سطر المصدر
  ظاهرًا في أي صفحة تعرض هذه البيانات.
- روابط المشاهدة تفتح منصة القناة الرسمية صاحبة الحقوق فقط،
  ولا توجد روابط بث غير مرخّصة.

## رابط البيانات الخام

بعد إنشاء المستودع يصبح الرابط على الشكل:

`https://raw.githubusercontent.com/abdulrhmandawood2020-lgtm/kora-feed2/main/data/matches.json`

ويمكن استخدام jsDelivr لتخزين مؤقت أسرع:

`https://cdn.jsdelivr.net/gh/abdulrhmandawood2020-lgtm/kora-feed2@main/data/matches.json`

## التشغيل اليدوي

```bash
python scripts/fetch_matches.py
```
