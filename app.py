from flask import Flask, request, jsonify, render_template_string
import math

app = Flask(__name__)
ALLOWED_SCALES = {4, 5, 100}
MAX_COURSES = 30

def number(value, label):
    try:
        result = float(value)
    except (TypeError, ValueError):
        raise ValueError("قيمة " + label + " غير صحيحة.")
    if not math.isfinite(result):
        raise ValueError("قيمة " + label + " غير صحيحة.")
    return result

def grade_status(percent):
    if percent >= 90: return {"label": "ممتاز", "emoji": "🏆"}
    if percent >= 80: return {"label": "جيد جدًا", "emoji": "✨"}
    if percent >= 70: return {"label": "جيد", "emoji": "👍"}
    if percent >= 60: return {"label": "مقبول", "emoji": "💪"}
    return {"label": "يحتاج تحسين", "emoji": "📚"}

def calculate_gpa(scale, courses):
    scale = int(scale)
    if scale not in ALLOWED_SCALES:
        raise ValueError("اختر مقياسًا من 4 أو 5 أو 100.")
    if not isinstance(courses, list) or not 1 <= len(courses) <= MAX_COURSES:
        raise ValueError("أدخل من مادة واحدة إلى " + str(MAX_COURSES) + " مادة.")
    points = hours_total = 0.0
    clean = []
    for index, course in enumerate(courses, 1):
        if not isinstance(course, dict):
            raise ValueError("بيانات المادة غير صحيحة.")
        name = str(course.get("name", "")).strip()[:80] or ("المادة " + str(index))
        grade = number(course.get("grade"), "الدرجة")
        hours = number(course.get("weight", course.get("hours")), "الساعات")
        if not 0 <= grade <= scale:
            raise ValueError("درجة " + name + " يجب أن تكون بين 0 و " + str(scale) + ".")
        if not 0 < hours <= 30:
            raise ValueError("ساعات " + name + " يجب أن تكون أكبر من صفر ولا تتجاوز 30.")
        points += grade * hours
        hours_total += hours
        clean.append({"name": name, "grade": grade, "weight": hours})
    gpa = points / hours_total
    percent = gpa / scale * 100
    return {"gpa": round(gpa, 2), "scale": scale, "percent": round(percent, 1),
            "total_hours": round(hours_total, 2), "courses": clean,
            "status": grade_status(percent),
            "best_course": max(clean, key=lambda item: item["grade"])["name"],
            "needs_attention": [c["name"] for c in clean if c["grade"] / scale * 100 < 60]}

@app.get("/")
def home():
    return render_template_string(PAGE)

@app.get("/api/health")
def health():
    return jsonify(status="ok", version="3.0")

@app.post("/api/calculate")
def api_calculate():
    data = request.get_json(silent=True) or {}
    try:
        return jsonify(calculate_gpa(data.get("scale", 5), data.get("courses")))
    except (ValueError, TypeError) as exc:
        return jsonify(error=str(exc)), 400

@app.post("/api/cumulative")
def api_cumulative():
    data = request.get_json(silent=True) or {}
    try:
        scale = int(data.get("scale", 5))
        old = number(data.get("previous_gpa"), "المعدل السابق")
        old_hours = number(data.get("previous_hours"), "الساعات السابقة")
        term = number(data.get("semester_gpa"), "معدل الفصل")
        term_hours = number(data.get("semester_hours"), "ساعات الفصل")
        if scale not in ALLOWED_SCALES or not (0 <= old <= scale and 0 <= term <= scale):
            raise ValueError("تأكد من صحة المعدلات ومقياس المعدل.")
        if old_hours < 0 or term_hours <= 0:
            raise ValueError("ساعات الفصل يجب أن تكون أكبر من صفر.")
        total = old_hours + term_hours
        gpa = (old * old_hours + term * term_hours) / total
        return jsonify(gpa=round(gpa, 2), hours=round(total, 2),
                       percent=round(gpa / scale * 100, 1), scale=scale)
    except (ValueError, TypeError) as exc:
        return jsonify(error=str(exc)), 400


@app.post("/api/final-grade")
def api_final_grade():
    data = request.get_json(silent=True) or {}
    try:
        earned = number(data.get("coursework_earned"), "درجة أعمال السنة")
        final_max = number(data.get("final_max"), "الدرجة القصوى للاختبار النهائي")
        target = number(data.get("target_total"), "الدرجة النهائية المستهدفة")
        if not 0 <= earned <= 100:
            raise ValueError("درجة أعمال السنة يجب أن تكون بين 0 و100.")
        if not 0 < final_max <= 100:
            raise ValueError("درجة الاختبار النهائي يجب أن تكون أكبر من صفر ولا تتجاوز 100.")
        if not 0 <= target <= 100:
            raise ValueError("الدرجة المستهدفة يجب أن تكون بين 0 و100.")
        required = target - earned
        return jsonify(required=round(max(0, required), 2),
                       required_percent=round(max(0, required) / final_max * 100, 1),
                       possible=required <= final_max,
                       already=required <= 0, final_max=final_max,
                       remaining=round(final_max - max(0, required), 2))
    except (ValueError, TypeError) as exc:
        return jsonify(error=str(exc)), 400

@app.post("/api/target")
def api_target():
    data = request.get_json(silent=True) or {}
    try:
        scale = int(data.get("scale", 5))
        current = number(data.get("current_gpa"), "المعدل الحالي")
        done = number(data.get("completed_hours"), "الساعات المنجزة")
        target = number(data.get("target_gpa"), "المعدل المستهدف")
        remaining = number(data.get("remaining_hours"), "الساعات المتبقية")
        if scale not in ALLOWED_SCALES or not (0 <= current <= scale and 0 <= target <= scale):
            raise ValueError("المعدلات يجب أن تكون ضمن المقياس المختار.")
        if done <= 0 or remaining <= 0:
            raise ValueError("الساعات المنجزة والمتبقية يجب أن تكون أكبر من صفر.")
        required = (target * (done + remaining) - current * done) / remaining
        return jsonify(required=round(required, 2), possible=required <= scale,
                       already=required <= 0, scale=scale)
    except (ValueError, TypeError) as exc:
        return jsonify(error=str(exc)), 400

@app.post("/api/what-if")
def api_what_if():
    data = request.get_json(silent=True) or {}
    try:
        courses = data.get("courses", [])
        updated = [dict(c) for c in courses]
        for change in data.get("changes", []):
            index = int(change.get("index", -1))
            if index < 0 or index >= len(updated):
                raise ValueError("المادة المحددة غير موجودة.")
            updated[index]["grade"] = change.get("grade")
        before = calculate_gpa(data.get("scale", 5), courses)
        after = calculate_gpa(data.get("scale", 5), updated)
        return jsonify(current_gpa=before["gpa"], projected_gpa=after["gpa"],
                       difference=round(after["gpa"] - before["gpa"], 2))
    except (ValueError, TypeError) as exc:
        return jsonify(error=str(exc)), 400

PAGE = r"""<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#27352E"><title>GradeFlow | إدارة المعدل</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<script src="https://cdn.jsdelivr.net/npm/xlsx/dist/xlsx.full.min.js"></script>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
:root{--color-bg:#F3F0E8;--color-surface:#FBF9F4;--color-surface-muted:#EAE5D9;--color-text:#292D29;--color-text-muted:#626A61;--color-border:#D8D2C5;--color-accent:#365B50;--color-accent-secondary:#A56B45;--color-success:#55765B;--color-warning:#A56B45;--color-danger:#A64E48;--bg:var(--color-bg);--surface:var(--color-surface);--surface2:var(--color-surface-muted);--ink:var(--color-text);--muted:var(--color-text-muted);--line:var(--color-border);--primary:var(--color-accent);--shadow:0 8px 22px rgba(41,45,41,.06)}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font-family:"IBM Plex Sans Arabic",sans-serif;font-size:14px;line-height:1.7}body.dark{--color-bg:#202722;--color-surface:#29332D;--color-surface-muted:#343F37;--color-text:#EAE8DF;--color-text-muted:#B7BBAF;--color-border:#465248;--color-accent:#55765B;--color-accent-secondary:#C08A63;--color-success:#8EAE91;--color-warning:#C08A63;--color-danger:#D58A80;--shadow:0 8px 22px rgba(0,0,0,.16)}
button,input,select{font:inherit}button{cursor:pointer;border:0}.layout{display:grid;grid-template-columns:235px minmax(0,1fr);min-height:100vh}.sidebar{background:#27352E;color:#FBF9F4;padding:26px 17px;display:flex;flex-direction:column;gap:30px}.brand{display:flex;align-items:center;gap:12px;padding:0 8px}.mark{width:42px;height:42px;border-radius:14px;background:var(--color-accent-secondary);display:grid;place-items:center;font-size:22px}.brand strong{font-size:18px}.brand small{display:block;color:#C8C2B5;font-size:11px}.nav-label{font-size:11px;color:#B7BBAF;padding:0 12px;margin-bottom:8px}.nav{display:grid;gap:6px}.nav button{display:flex;gap:12px;width:100%;text-align:right;color:#D2D0C5;background:transparent;padding:12px;border-radius:12px}.nav button.active,.nav button:hover{background:#3B4940;color:#FBF9F4}.side-note{margin-top:auto;padding:15px;border:1px solid #465248;border-radius:15px;color:#D9D8CF;font-size:12px}.side-note b{display:block;color:#FBF9F4}
main{padding:30px clamp(15px,4vw,48px);max-width:1450px;width:100%;margin:auto}.topbar{display:flex;justify-content:space-between;align-items:center;margin-bottom:25px}.eyebrow{color:var(--primary);font-weight:700;font-size:12px}.topbar h1{font-size:25px;margin:2px 0}.actions{display:flex;gap:8px}.iconbtn{background:var(--surface);border:1px solid var(--line);color:var(--ink);width:42px;height:42px;border-radius:13px}.page{display:none}.page.active{display:block}.welcome{display:flex;justify-content:space-between;align-items:center;background:var(--color-accent);color:#FBF9F4;border-radius:20px;padding:22px 27px;margin-bottom:18px}.welcome h2{font-size:20px;margin:0 0 4px}.welcome p{margin:0;color:#E5E9E1}.welcome span{font-size:42px}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:13px;margin-bottom:17px}.stat,.panel{background:var(--surface);border:1px solid var(--line);border-radius:17px;box-shadow:var(--shadow)}.stat{padding:17px}.stathead{color:var(--muted);font-size:12px}.statvalue{font-size:27px;font-weight:700;margin-top:8px}.sub{color:var(--muted);font-size:11px}.columns{display:grid;grid-template-columns:1.35fr .85fr;gap:15px}.panel{padding:19px;margin-bottom:15px}.panelhead{display:flex;justify-content:space-between;align-items:center;margin-bottom:15px}.panel h3{font-size:16px;margin:0}.muted{color:var(--muted)}.small{font-size:12px}.progress{display:flex;align-items:center;gap:18px}.ring{--p:0;width:108px;height:108px;border-radius:50%;background:conic-gradient(var(--primary) calc(var(--p)*1%),var(--line) 0);display:grid;place-items:center;flex:none}.ring:before{content:"";grid-area:1/1;width:82px;height:82px;background:var(--surface);border-radius:50%}.ring span{grid-area:1/1;z-index:1;font-size:21px;font-weight:700}.bars{display:grid;gap:12px}.barrow{display:grid;grid-template-columns:105px 1fr 38px;align-items:center;gap:9px;font-size:12px}.track{height:8px;background:var(--surface2);border-radius:20px;overflow:hidden}.fill{height:100%;background:var(--color-accent);border-radius:20px}
.btn{padding:10px 15px;border-radius:11px;font-weight:600;background:var(--primary);color:#FBF9F4}.btn.secondary{background:var(--surface2);border:1px solid var(--line);color:var(--ink)}.btn.danger{background:#F4E8E3;color:#A64E48}.field{display:grid;gap:6px}.field label{font-size:12px;color:var(--muted);font-weight:600}.field input,.field select,.course-table input,.siminput{width:100%;background:var(--surface2);border:1px solid var(--line);color:var(--ink);border-radius:10px;padding:10px;outline:none}.field input:focus,.course-table input:focus{border-color:var(--primary)}.formgrid{display:grid;grid-template-columns:repeat(2,1fr);gap:13px}.result{padding:14px;border-radius:12px;background:var(--surface2);margin-top:14px;min-height:48px}.result strong{font-size:20px;color:var(--primary)}.toolbar{display:flex;flex-wrap:wrap;gap:8px;align-items:center}.course-table{width:100%;border-collapse:collapse}.course-table th{text-align:right;color:var(--muted);font-size:11px;padding:10px;border-bottom:1px solid var(--line)}.course-table td{padding:9px;border-bottom:1px solid var(--line)}.course-table .name{max-width:240px}.course-table .remove{background:transparent;color:#A64E48;font-size:18px}.empty{text-align:center;padding:25px;color:var(--muted)}.error{color:#A64E48;font-size:12px;margin-top:8px}.notice{font-size:12px;color:var(--muted)}.hidden{display:none!important}.course-table .english{min-width:135px}.chart-wrap{position:relative;min-height:250px}.semester-tools{display:flex;gap:9px;flex-wrap:wrap;align-items:end}.semester-tools .field{min-width:180px;flex:1}.comparison-table{width:100%;border-collapse:collapse}.comparison-table td,.comparison-table th{padding:10px;border-bottom:1px solid var(--line);text-align:right}.pill{display:inline-block;padding:3px 9px;border-radius:30px;background:var(--surface2);font-size:11px}
@media(max-width:1000px){.stats{grid-template-columns:repeat(2,1fr)}.columns{grid-template-columns:1fr}}@media(max-width:700px){.layout{display:block}.sidebar{padding:10px 13px;gap:10px;position:sticky;top:0;z-index:10}.mark{width:34px;height:34px}.brand strong{font-size:15px}.nav-label,.side-note{display:none}.nav{display:flex;overflow:auto}.nav button{white-space:nowrap;width:auto;padding:8px 10px;font-size:12px}.main{padding:18px 12px}.topbar h1{font-size:21px}.welcome{padding:17px}.welcome span{font-size:30px}.stats{gap:8px}.stat{padding:12px}.statvalue{font-size:22px}.progress{gap:12px}.ring{width:90px;height:90px}.ring:before{width:68px;height:68px}.formgrid{grid-template-columns:1fr 1fr}.course-table{font-size:12px}.course-table th,.course-table td{padding:6px 3px}}@media print{.sidebar,.actions,.toolbar,.btn{display:none!important}.layout{display:block}.main{padding:0}.page{display:block!important}.panel,.stat{box-shadow:none;break-inside:avoid}body{background:var(--color-bg)}}
</style></head><body><div class="layout">
<aside class="sidebar"><div class="brand"><div class="mark">✦</div><div><strong>GradeFlow</strong><small>Academic companion</small></div></div>
<div><div class="nav-label">القائمة الرئيسية</div><nav class="nav"><button class="active" data-page="dashboard">▦ لوحة التحكم</button><button data-page="courses">▤ المواد والدرجات</button><button data-page="planner">◎ مخطط الهدف</button><button data-page="whatif">⌁ ماذا لو؟</button><button data-page="semesters">▥ الفصول والتقارير</button></nav></div>
<div class="side-note"><b>خطوة كل يوم تصنع فرقًا</b>تابع تقدمك الأكاديمي واحتفظ ببياناتك على جهازك.</div></aside>
<main><header class="topbar"><div><div class="eyebrow">مساحتك الأكاديمية</div><h1 id="pageTitle">لوحة التحكم</h1></div><div class="actions"><button class="iconbtn" id="themeBtn">☾</button><button class="iconbtn" id="printBtn">⎙</button></div></header>
<section class="page active" id="dashboard"><div class="welcome"><div><h2>أهلًا بك في رحلتك نحو التفوق 👋</h2><p>أدخل درجاتك، راقب تقدمك، وخطط للخطوة القادمة.</p></div><span>🎓</span></div>
<div class="stats"><div class="stat"><div class="stathead">المعدل الفصلي</div><div class="statvalue" id="statGpa">—</div><div class="sub" id="statStatus">أدخل درجاتك لحساب المعدل</div></div><div class="stat"><div class="stathead">عدد المواد</div><div class="statvalue" id="statCourses">0</div><div class="sub">المواد المسجلة</div></div><div class="stat"><div class="stathead">إجمالي الساعات</div><div class="statvalue" id="statHours">0</div><div class="sub">الساعات المعتمدة</div></div><div class="stat"><div class="stathead">النسبة المئوية</div><div class="statvalue" id="statPercent">—</div><div class="sub">من المقياس المختار</div></div></div>
<div class="columns"><div><div class="panel"><div class="panelhead"><h3>ملخص الأداء</h3><span class="muted small" id="scaleLabel">المقياس: 5</span></div><div class="progress"><div class="ring" id="ring"><span id="ringValue">0%</span></div><div><b id="performanceLabel">بانتظار الدرجات</b><p class="muted small" id="performanceText">أدخل درجات المواد لعرض ملخص أدائك.</p><p class="muted small" id="bestCourse"></p></div></div></div>
<div class="panel"><div class="panelhead"><h3>أداء المواد</h3><span class="muted small">مقارنة الدرجات</span></div><div class="bars" id="courseBars"><div class="empty">ستظهر هنا مقارنة درجات المواد.</div></div></div></div>
<div><div class="panel"><div class="panelhead"><h3>إعدادات الفصل</h3></div><div class="field"><label>مقياس المعدل</label><select id="scaleSelect"><option value="5">من 5</option><option value="4">من 4</option><option value="100">من 100</option></select></div><p class="notice">يتم حفظ بياناتك تلقائيًا في متصفحك.</p><button class="btn" data-goto="courses" style="width:100%">إدارة المواد ←</button></div><div class="panel"><h3>ملاحظات سريعة</h3><p class="muted small" id="attention">لا توجد ملاحظات بعد.</p></div></div></div></section>
<section class="page" id="courses"><div class="panel"><div class="panelhead"><div><h3>المواد والدرجات</h3><div class="muted small">أدخل درجة كل مادة وعدد ساعاتها المعتمدة.</div></div><div class="toolbar"><button class="btn secondary" id="importBtn">استيراد CSV</button><input type="file" id="importFile" accept=".csv" class="hidden"><button class="btn secondary" id="exportBtn">تصدير CSV</button></div></div>
<div style="overflow-x:auto"><table class="course-table"><thead><tr><th>اسم المادة (عربي)</th><th>English name</th><th>الدرجة</th><th>الساعات</th><th></th></tr></thead><tbody id="courseRows"></tbody></table></div><div class="toolbar" style="justify-content:space-between;margin-top:17px"><div class="toolbar"><button class="btn secondary" id="addCourse">＋ إضافة مادة</button><button class="btn secondary" id="clearCourses">مسح الكل</button></div><button class="btn" id="calculateBtn">احسب المعدل</button></div><div id="courseError" class="error"></div><div id="calcResult" class="result muted">أضف موادك ثم اضغط احسب المعدل.</div></div><div class="panel"><h3>طريقة الحساب</h3><p class="muted small">المعدل الفصلي = مجموع (درجة كل مادة × ساعاتها) ÷ مجموع الساعات. تأكد من استخدام نظام الدرجات المعتمد في جامعتك.</p></div></section>
<section class="page" id="planner"><div class="panel"><div class="panelhead"><div><h3>مخطط الوصول إلى هدفك</h3><div class="muted small">اكتشف المعدل الذي تحتاجه في الساعات القادمة.</div></div><span>🎯</span></div><div class="formgrid"><div class="field"><label>معدلك الحالي</label><input id="currentGpa" type="number" step=".01" placeholder="3.25"></div><div class="field"><label>المعدل المستهدف</label><input id="targetGpa" type="number" step=".01" placeholder="4.00"></div><div class="field"><label>الساعات المنجزة</label><input id="completedHours" type="number" placeholder="60"></div><div class="field"><label>الساعات المتبقية</label><input id="remainingHours" type="number" placeholder="45"></div></div><button class="btn" id="targetBtn" style="margin-top:16px">احسب المعدل المطلوب</button><div id="targetResult" class="result muted">ستظهر النتيجة هنا.</div></div>
<div class="panel"><div class="panelhead"><div><h3>حاسبة درجة الاختبار النهائي</h3><div class="muted small">اعرف كم تحتاج في النهائي لتحقيق التقدير الذي تطمح إليه في المادة.</div></div><span>📝</span></div>
<div class="formgrid"><div class="field"><label>درجتك الحالية في أعمال السنة (من 100)</label><input id="courseworkEarned" type="number" min="0" max="100" step=".01" placeholder="مثال: 32"></div><div class="field"><label>الدرجة القصوى للاختبار النهائي</label><input id="finalMax" type="number" min=".01" max="100" step=".01" placeholder="مثال: 60"></div><div class="field"><label>الدرجة النهائية التي تريدها (من 100)</label><input id="targetTotal" type="number" min="0" max="100" step=".01" placeholder="مثال: 90"></div></div>
<button class="btn" id="finalGradeBtn" style="margin-top:16px">احسب الدرجة المطلوبة</button><div id="finalGradeResult" class="result muted">أدخل درجاتك لمعرفة المطلوب في الاختبار النهائي.</div><p class="notice">أدخل درجة أعمال السنة والدرجة القصوى للنهائي والدرجة الإجمالية المستهدفة. تأكد أن توزيع الدرجات مطابق لنظام مادتك.</p></div>
</section>
<section class="page" id="semesters">
<div class="panel"><div class="panelhead"><div><h3>إدارة الفصول الدراسية</h3><div class="muted small">احفظ كل فصل مستقلًا وانتقل بين الفصول للمقارنة.</div></div><span>📚</span></div>
<div class="semester-tools"><div class="field"><label>الفصل النشط</label><select id="semesterSelect"></select></div><div class="field"><label>اسم الفصل الجديد</label><input id="newSemesterName" placeholder="مثال: الفصل الأول 2026"></div><button class="btn" id="createSemesterBtn">＋ إنشاء فصل</button></div><p class="notice" id="semesterStatus">تُحفظ الفصول داخل المتصفح الحالي.</p></div>
<div class="panel"><div class="panelhead"><h3>المعدل التراكمي عبر الفصول</h3><span class="pill">جميع الفصول المكتملة</span></div><div id="cumulativeSummary" class="result muted">أدخل درجات جميع مواد الفصول لحساب المعدل التراكمي.</div></div>
<div class="panel"><div class="panelhead"><h3>مقارنة المعدلات بين الفصول</h3><span class="pill">تحليل الأداء</span></div><div class="chart-wrap"><canvas id="semesterChart"></canvas></div><div style="overflow-x:auto"><table class="comparison-table"><thead><tr><th>الفصل</th><th>المعدل</th><th>الساعات</th><th>عدد المواد</th></tr></thead><tbody id="semesterRows"></tbody></table></div></div>
<div class="panel"><div class="panelhead"><h3>التقارير والتصدير</h3><span class="muted small">للفصل النشط</span></div><div class="toolbar"><button class="btn" id="pdfBtn">تصدير PDF</button><button class="btn secondary" id="excelBtn">تصدير Excel</button><button class="btn secondary" id="backupBtn">نسخة احتياطية JSON</button><label class="btn secondary" for="restoreFile">استعادة نسخة</label><input id="restoreFile" class="hidden" type="file" accept=".json"></div><p class="notice">PDF يجهّز تقريرًا للطباعة والحفظ، وExcel يحتوي تفاصيل المواد وملخص الفصل. احتفظ بنسخة احتياطية عند تغيير الجهاز أو المتصفح.</p><div id="reportStatus" class="result muted">اختر نوع التقرير المطلوب.</div></div>
</section>
<section class="page" id="whatif"><div class="panel"><div class="panelhead"><div><h3>محاكي ماذا لو؟</h3><div class="muted small">جرّب تغيير الدرجات دون المساس بالبيانات الأصلية.</div></div><span>🧪</span></div><div class="bars" id="whatIfRows"></div><button class="btn" id="simulateBtn" style="margin-top:18px">محاكاة المعدل</button><div id="whatIfResult" class="result muted">أدخل درجات افتراضية ثم ابدأ المحاكاة.</div></div></section>
<footer class="muted small" style="text-align:center;padding:15px">GradeFlow · بياناتك محفوظة محليًا على هذا الجهاز</footer></main></div>
<script>
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];let scale=5,courses=[],lastResult=null,semesters=[],activeSemesterId=null,semesterChart=null;const key='gradeflow-v2',semesterKey='gradeflow-semesters-v1';
function save(){localStorage.setItem(key,JSON.stringify({scale,courses,activeSemesterId}));if(activeSemesterId){const i=semesters.findIndex(x=>x.id===activeSemesterId);const old=i>=0?semesters[i]:{};const entry={...old,id:activeSemesterId,scale,courses:JSON.parse(JSON.stringify(courses))};if(i>=0)semesters[i]=entry;else semesters.push(entry);localStorage.setItem(semesterKey,JSON.stringify(semesters));}}
function load(){try{const x=JSON.parse(localStorage.getItem(key)||'null');if(x&&[4,5,100].includes(+x.scale)&&Array.isArray(x.courses)){scale=+x.scale;courses=x.courses}semesters=JSON.parse(localStorage.getItem(semesterKey)||'[]');if(!Array.isArray(semesters))semesters=[];if(semesters.length){const savedActiveId=x?.activeSemesterId;const active=semesters.find(item=>item.id===savedActiveId)||semesters[0];activeSemesterId=active.id;scale=+active.scale;courses=Array.isArray(active.courses)?active.courses:[];}else{activeSemesterId='sem-'+Date.now();semesters=[{id:activeSemesterId,name:'الفصل الحالي',scale,courses:JSON.parse(JSON.stringify(courses))}];}}catch(e){semesters=[];activeSemesterId='sem-'+Date.now();}}
function esc(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function renderCourses(){$('#scaleSelect').value=scale;$('#courseRows').innerHTML=courses.map((c,i)=>'<tr><td><input class="name" data-i="'+i+'" data-k="name" value="'+esc(c.name||'')+'"></td><td><input class="english" data-i="'+i+'" data-k="name_en" value="'+esc(c.name_en||'')+'" placeholder="Course name"></td><td><input type="number" min="0" max="'+scale+'" step=".01" data-i="'+i+'" data-k="grade" value="'+(c.grade??'')+'"></td><td><input type="number" min=".5" max="30" step=".5" data-i="'+i+'" data-k="weight" value="'+(c.weight??3)+'"></td><td><button class="remove" data-remove="'+i+'">×</button></td></tr>').join('')||'<tr><td colspan="5" class="empty">لا توجد مواد. أضف أول مادة للبدء.</td></tr>';renderWhatIf();}
function renderWhatIf(){$('#whatIfRows').innerHTML=courses.map((c,i)=>'<div class="barrow"><span>'+esc(c.name||('مادة '+(i+1)))+'</span><input class="siminput" type="number" min="0" max="'+scale+'" step=".01" data-sim="'+i+'" value="'+(c.grade??'')+'" placeholder="درجة متوقعة"><span class="muted">'+scale+'</span></div>').join('')||'<div class="empty">أضف المواد أولًا.</div>';}
function addCourse(){if(courses.length>=30){$('#courseError').textContent='الحد الأقصى 30 مادة.';return;}courses.push({name:'',name_en:'',grade:'',weight:3});save();renderCourses();}
async function post(url,data){const r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});const j=await r.json();if(!r.ok)throw Error(j.error||'حدث خطأ');return j;}
function dashboard(r){lastResult=r;$('#statGpa').textContent=r.gpa+'/'+scale;$('#statStatus').textContent=r.status.emoji+' '+r.status.label;$('#statCourses').textContent=r.courses.length;$('#statHours').textContent=r.total_hours;$('#statPercent').textContent=r.percent+'%';$('#scaleLabel').textContent='المقياس: '+scale;$('#ringValue').textContent=r.percent+'%';$('#ring').style.setProperty('--p',r.percent);$('#performanceLabel').textContent=r.status.label;$('#performanceText').textContent='عدد المواد '+r.courses.length+' · الساعات '+r.total_hours;$('#bestCourse').textContent='أعلى مادة: '+r.best_course;$('#courseBars').innerHTML=r.courses.slice().sort((a,b)=>b.grade-a.grade).map(c=>'<div class="barrow"><span>'+esc(c.name)+'</span><div class="track"><div class="fill" style="width:'+Math.max(0,Math.min(100,c.grade/scale*100))+'%"></div></div><b>'+c.grade+'</b></div>').join('');$('#attention').textContent=r.needs_attention.length?'مواد تحتاج مراجعة: '+r.needs_attention.join('، '):'لا توجد مواد دون 60% حسب المقياس المختار.';$('#calcResult').innerHTML='المعدل المحسوب: <strong>'+r.gpa+' / '+scale+'</strong> · '+r.status.label+' · '+r.percent+'%';}
function showPage(id){$$('.page').forEach(p=>p.classList.toggle('active',p.id===id));$$('.nav button').forEach(b=>b.classList.toggle('active',b.dataset.page===id));$('#pageTitle').textContent=({dashboard:'لوحة التحكم',courses:'المواد والدرجات',planner:'مخطط الهدف',whatif:'محاكي ماذا لو؟',semesters:'الفصول والتقارير'})[id];if(id==='whatif')renderWhatIf();if(id==='semesters'){renderSemesters();setTimeout(()=>semesterChart?.resize(),60);}}
$$('.nav button').forEach(b=>b.onclick=()=>showPage(b.dataset.page));$$('[data-goto]').forEach(b=>b.onclick=()=>showPage(b.dataset.goto));
$('#scaleSelect').onchange=e=>{scale=+e.target.value;save();renderCourses();lastResult=null;$('#calcResult').textContent='تغير المقياس. أعد حساب المعدل.';};
$('#addCourse').onclick=addCourse;$('#courseRows').addEventListener('input',e=>{const i=+e.target.dataset.i,k=e.target.dataset.k;if(k&&courses[i]){courses[i][k]=e.target.value;save();renderWhatIf();}});
$('#courseRows').addEventListener('click',e=>{if(e.target.dataset.remove!==undefined){courses.splice(+e.target.dataset.remove,1);save();renderCourses();}});
$('#clearCourses').onclick=()=>{if(confirm('هل تريد حذف جميع المواد؟')){courses=[];lastResult=null;save();renderCourses();$('#calcResult').textContent='تم مسح المواد.';}};
$('#calculateBtn').onclick=async()=>{try{const r=await post('/api/calculate',{scale,courses});$('#courseError').textContent='';dashboard(r);}catch(e){$('#courseError').textContent=e.message;}};
$('#targetBtn').onclick=async()=>{try{const r=await post('/api/target',{scale,current_gpa:$('#currentGpa').value,target_gpa:$('#targetGpa').value,completed_hours:$('#completedHours').value,remaining_hours:$('#remainingHours').value});$('#targetResult').innerHTML=r.already?'لقد وصلت إلى هدفك بالفعل 🎉':r.possible?'تحتاج إلى معدل <strong>'+r.required+' / '+scale+'</strong> في الساعات المتبقية.':'الهدف غير ممكن حسابيًا؛ تحتاج إلى '+r.required+' وهو أعلى من الحد '+scale+'.';}catch(e){$('#targetResult').textContent=e.message;}};
$('#simulateBtn').onclick=async()=>{try{const changes=$$('[data-sim]').filter(x=>x.value!=='').map(x=>({index:+x.dataset.sim,grade:x.value}));const r=await post('/api/what-if',{scale,courses,changes});$('#whatIfResult').innerHTML='المعدل الحالي <strong>'+r.current_gpa+'</strong> ← المتوقع <strong>'+r.projected_gpa+'</strong><br><span class="muted">التغيير: '+(r.difference>0?'+':'')+r.difference+'</span>';}catch(e){$('#whatIfResult').textContent=e.message;}};
$('#exportBtn').onclick=()=>{const rows=[['اسم المادة','English name','الدرجة','الساعات'],...courses.map(c=>[c.name,c.name_en||'',c.grade,c.weight])];const csv='\ufeff'+rows.map(r=>r.map(v=>'"'+String(v??'').replaceAll('"','""')+'"').join(',')).join('\r\n');const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));a.download='gradeflow-courses.csv';a.click();URL.revokeObjectURL(a.href);};
function parseCsvLine(line){const out=[];let value='',quoted=false;for(let i=0;i<line.length;i++){const ch=line[i];if(ch==='"'&&quoted&&line[i+1]==='"'){value+='"';i++;}else if(ch==='"'){quoted=!quoted;}else if(ch===','&&!quoted){out.push(value);value='';}else value+=ch;}out.push(value);return out.map(x=>x.trim());}
$('#importBtn').onclick=()=>$('#importFile').click();$('#importFile').onchange=async e=>{const f=e.target.files[0];if(!f)return;try{const lines=(await f.text()).replace(/^\uFEFF/,'').trim().split(/\r?\n/).slice(1);const parsed=lines.map(line=>{const v=parseCsvLine(line);return v.length>=4?{name:v[0],name_en:v[1],grade:v[2],weight:v[3]}:{name:v[0],name_en:'',grade:v[1],weight:v[2]};}).filter(x=>x.name);if(!parsed.length)throw Error('لم يتم العثور على بيانات صالحة.');courses=parsed.slice(0,30);save();renderCourses();}catch(err){$('#courseError').textContent=err.message;}e.target.value='';};
$('#themeBtn').onclick=()=>{document.body.classList.toggle('dark');localStorage.setItem('gradeflow-theme',document.body.classList.contains('dark')?'dark':'light');};$('#printBtn').onclick=()=>window.print();
load();if(localStorage.getItem('gradeflow-theme')==='dark')document.body.classList.add('dark');if(!courses.length)courses=[{name:'البرمجة',grade:'',weight:3},{name:'قواعد البيانات',grade:'',weight:3},{name:'الرياضيات',grade:'',weight:2}];renderCourses();save();renderSemesters();

function semesterGpa(item){const valid=(item.courses||[]).filter(c=>c.grade!==''&&c.grade!==null&&Number.isFinite(Number(c.grade))&&Number(c.weight)>0);if(!valid.length||valid.length!==(item.courses||[]).length)return null;const hours=valid.reduce((a,c)=>a+Number(c.weight),0);return {gpa:valid.reduce((a,c)=>a+Number(c.grade)*Number(c.weight),0)/hours,hours,count:valid.length};}
function renderSemesters(){const sel=$('#semesterSelect');if(!sel)return;sel.innerHTML=semesters.map(x=>'<option value="'+esc(x.id)+'">'+esc(x.name)+'</option>').join('');sel.value=activeSemesterId;$('#semesterRows').innerHTML=semesters.map(x=>{const r=semesterGpa(x);return '<tr><td>'+esc(x.name)+'</td><td>'+(r?r.gpa.toFixed(2)+' / '+x.scale:'—')+'</td><td>'+(r?r.hours:'—')+'</td><td>'+(r?r.count:0)+'</td></tr>';}).join('')||'<tr><td colspan="4" class="empty">لا توجد فصول محفوظة.</td></tr>';const complete=semesters.map(x=>({semester:x,result:semesterGpa(x)})).filter(x=>x.result);const totalHours=complete.reduce((a,x)=>a+x.result.hours,0);if(totalHours){const pct=complete.reduce((a,x)=>a+(x.result.gpa/x.semester.scale)*100*x.result.hours,0)/totalHours;$('#cumulativeSummary').innerHTML='المعدل التراكمي التقريبي: <strong>'+((pct/100)*scale).toFixed(2)+' / '+scale+'</strong> · '+pct.toFixed(1)+'% · '+totalHours+' ساعة معتمدة عبر '+complete.length+' فصل.';}else $('#cumulativeSummary').textContent='أكمل درجات جميع مواد فصل واحد على الأقل لاحتساب المعدل التراكمي.';if(typeof Chart!=='undefined'){if(semesterChart)semesterChart.destroy();const data=semesters.map(x=>({label:x.name,value:semesterGpa(x)?.gpa??0,scale:x.scale}));semesterChart=new Chart($('#semesterChart'),{type:'bar',data:{labels:data.map(x=>x.label),datasets:[{label:'المعدل الفصلي',data:data.map(x=>x.value),backgroundColor:'#365B50',borderRadius:8}]},options:{responsive:true,maintainAspectRatio:false,scales:{y:{beginAtZero:true,suggestedMax:Math.max(5,...data.map(x=>x.scale))}},plugins:{legend:{display:false}}}});}}
function switchSemester(id){const next=semesters.find(x=>x.id===id);if(!next)return;activeSemesterId=next.id;scale=+next.scale;courses=JSON.parse(JSON.stringify(next.courses||[]));lastResult=null;localStorage.setItem(key,JSON.stringify({scale,courses,activeSemesterId}));renderCourses();renderSemesters();$('#calcResult').textContent='تم فتح '+next.name+'. احسب المعدل لعرض النتائج.';}
$('#semesterSelect').onchange=e=>switchSemester(e.target.value);
$('#createSemesterBtn').onclick=()=>{const name=$('#newSemesterName').value.trim();if(!name){$('#semesterStatus').textContent='اكتب اسم الفصل الجديد أولًا.';return;}save();const item={id:'sem-'+Date.now(),name,scale,courses:[]};semesters.push(item);activeSemesterId=item.id;courses=[];lastResult=null;localStorage.setItem(key,JSON.stringify({scale,courses,activeSemesterId}));localStorage.setItem(semesterKey,JSON.stringify(semesters));$('#newSemesterName').value='';renderCourses();renderSemesters();$('#semesterStatus').textContent='تم إنشاء الفصل '+name+'.';};
function downloadBlob(blob,name){const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
$('#excelBtn').onclick=()=>{if(typeof XLSX==='undefined'){alert('تعذر تحميل مكتبة Excel. تحقق من اتصال الإنترنت.');return;}const summary=semesters.map(x=>{const r=semesterGpa(x);return {'الفصل':x.name,'المعدل':r?Number(r.gpa.toFixed(2)):'','المقياس':x.scale,'الساعات':r?.hours||0,'عدد المواد':r?.count||0};});const detail=courses.map(c=>({'اسم المادة':c.name,'English name':c.name_en||'','الدرجة':c.grade,'الساعات':c.weight}));const wb=XLSX.utils.book_new();XLSX.utils.book_append_sheet(wb,XLSX.utils.json_to_sheet(detail),'مواد الفصل');XLSX.utils.book_append_sheet(wb,XLSX.utils.json_to_sheet(summary),'مقارنة الفصول');XLSX.writeFile(wb,'GradeFlow-Report.xlsx');$('#reportStatus').textContent='تم إنشاء ملف Excel.';};
$('#pdfBtn').onclick=()=>{const r=semesterGpa({courses,scale});const title=semesters.find(x=>x.id===activeSemesterId)?.name||'الفصل الحالي';const rows=courses.map(c=>'<tr><td>'+esc(c.name||'')+'</td><td>'+esc(c.name_en||'')+'</td><td>'+esc(c.grade??'')+'</td><td>'+esc(c.weight??'')+'</td></tr>').join('');const w=window.open('','_blank');if(!w){$('#reportStatus').textContent='اسمح بالنوافذ المنبثقة لإنشاء التقرير.';return;}w.document.write('<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><title>تقرير GradeFlow</title><style>body{font-family:Arial,sans-serif;padding:28px;color:#292D29}h1{color:#292D29}h1{color:#365B50}table{width:100%;border-collapse:collapse;margin-top:24px}th,td{border:1px solid #D8D2C5;padding:10px;text-align:right}th{background:#EAE5D9}.summary{margin-top:18px;padding:12px;background:#F3F0E8}@media print{button{display:none}}</style><h1>GradeFlow - التقرير الأكاديمي</h1><h2>'+esc(title)+'</h2><div class="summary">المعدل: '+(r?r.gpa.toFixed(2)+' / '+scale:'لم يُحسب بعد')+' | الساعات: '+(r?r.hours:0)+' | عدد المواد: '+(r?r.count:0)+'</div><table><thead><tr><th>اسم المادة</th><th>English name</th><th>الدرجة</th><th>الساعات</th></tr></thead><tbody>'+rows+'</tbody></table><p>تم إنشاء التقرير بواسطة GradeFlow.</p><script>window.onload=()=>window.print();<\/script></html>');w.document.close();$('#reportStatus').textContent='تم فتح تقرير الطباعة؛ اختر Save as PDF من نافذة الطباعة.';};
$('#backupBtn').onclick=()=>downloadBlob(new Blob([JSON.stringify({version:1,activeSemesterId,semesters,scale,courses},null,2)],{type:'application/json'}),'GradeFlow-backup.json');
$('#restoreFile').onchange=async e=>{const file=e.target.files[0];if(!file)return;try{const data=JSON.parse(await file.text());if(!Array.isArray(data.semesters)||!data.semesters.every(x=>x&&typeof x.name==='string'&&[4,5,100].includes(+x.scale)&&Array.isArray(x.courses)))throw Error('ملف النسخة الاحتياطية غير صالح.');semesters=data.semesters;activeSemesterId=data.activeSemesterId||semesters[0]?.id;const active=semesters.find(x=>x.id===activeSemesterId)||semesters[0];if(!active)throw Error('لا توجد فصول داخل الملف.');activeSemesterId=active.id;scale=+active.scale;courses=active.courses;localStorage.setItem(semesterKey,JSON.stringify(semesters));localStorage.setItem(key,JSON.stringify({scale,courses,activeSemesterId}));renderCourses();renderSemesters();$('#reportStatus').textContent='تمت استعادة النسخة الاحتياطية بنجاح.';}catch(err){$('#reportStatus').textContent=err.message;}e.target.value='';};


$('#finalGradeBtn').onclick=async()=>{try{const r=await post('/api/final-grade',{coursework_earned:$('#courseworkEarned').value,final_max:$('#finalMax').value,target_total:$('#targetTotal').value});let message;if(r.already){message='لقد حققت الدرجة المستهدفة بالفعل حتى قبل الاختبار النهائي 🎉';}else if(!r.possible){message='الهدف غير ممكن؛ تحتاج إلى '+r.required+' من '+r.final_max+'، أي '+r.required_percent+'% في النهائي.';}else{message='تحتاج إلى <strong>'+r.required+' من '+r.final_max+'</strong> في الاختبار النهائي ('+r.required_percent+'%) لتحقيق الدرجة المستهدفة.';}$('#finalGradeResult').innerHTML=message;}catch(e){$('#finalGradeResult').textContent=e.message;}};

</script></body></html>"""

if __name__ == "__main__":
    app.run(debug=False)
