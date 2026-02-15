# LinkedIn Auto-Reply Bot

בוט תגובות אוטומטיות לתגובות בפוסטים שלך בלינקדאין.

## תכונות

- **זיהוי אוטומטי** של תגובות חדשות בכל הפוסטים שלך
- **סיווג חכם** של תגובות לפי מילות מפתח (שאלות, תגובות חיוביות, מעורבות)
- **תבניות מגוונות** - תגובות שונות לפי קטגוריה למראה אותנטי
- **מעקב** אחרי תגובות שכבר הגבת עליהן (לא מגיב פעמיים)
- **Rate limiting** מובנה למניעת חסימה
- **מצב Dry Run** לבדיקה לפני הפעלה

## התקנה

```bash
cd linkedin-auto-reply
pip install -r requirements.txt
cp .env.example .env
```

## הגדרת LinkedIn API

1. היכנס ל-[LinkedIn Developers](https://www.linkedin.com/developers/apps)
2. צור אפליקציה חדשה
3. בקש את ה-permissions הבאים:
   - `w_member_social` (כתיבת תגובות)
   - `r_liteprofile` (קריאת פרופיל)
4. צור Access Token והכנס אותו בקובץ `.env`

## הגדרות

ערוך את קובץ `.env`:

| משתנה | תיאור | ברירת מחדל |
|--------|--------|-------------|
| `LINKEDIN_ACCESS_TOKEN` | טוקן גישה ל-API | (חובה) |
| `POLL_INTERVAL` | תדירות בדיקה בשניות | 300 |
| `REPLY_MODE` | מצב תגובה: `template` / `custom` | template |
| `DEFAULT_REPLY` | תגובת ברירת מחדל (במצב custom) | תודה על התגובה! |

## התאמת תבניות

ערוך את `reply_templates.json` כדי להתאים את התגובות:

- **default** - תגובות כלליות
- **question** - כשמישהו שואל שאלה
- **positive** - כשמישהו כותב משהו חיובי
- **engagement** - כשמישהו מוסיף נקודה מעניינת

אפשר גם להוסיף כללי מילות מפתח חדשים ב-`keyword_rules`.

## שימוש

### הרצה רציפה
```bash
python linkedin_auto_reply.py
```

### הרצה חד-פעמית (לcron)
```bash
python linkedin_auto_reply.py --once
```

### בדיקה ללא שליחה
```bash
python linkedin_auto_reply.py --dry-run
```

### הגדרת cron job (אופציונלי)
```bash
# כל 5 דקות
*/5 * * * * cd /path/to/linkedin-auto-reply && python linkedin_auto_reply.py --once
```

## לוגים

הבוט שומר לוגים בקובץ `auto_reply.log` וגם מדפיס למסך.
