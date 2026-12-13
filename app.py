from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)
SCALES = {4, 5, 100}
MAX_COURSES = 20

def status(percent):
    levels = [
        (90, "ممتاز", "🏆", "#10b981"),
        (80, "جيد جدًا", "🌟", "#22c55e"),
        (70, "جيد", "👍", "#f59e0b"),
        (60, "مقبول", "💪", "#f97316"),
        (0, "يحتاج تحسين", "📚", "#ef4444"),
    ]
    for threshold, label, emoji, color in levels:
        if percent >= threshold:
            return {"label": label, "emoji": emoji, "color": color}

def calculate(scale, courses):
    if scale not in SCALES:
        raise ValueError("مقياس المعدل غير مدعوم.")
    if not isinstance(courses, list) or not 1 <= len(courses) <= MAX_COURSES:
        raise ValueError(f"أدخل من مادة واحدة إلى {MAX_COURSES} مادة.")
    total_points = total_hours = 0.0
    clean = []
    for item in courses:
        name = str(item.get("name", "")).strip()[:50] or "مادة بدون اسم"
        grade, hours = float(item["grade"]), float(item["weight"])
        if not 0 <= grade <= scale:
            raise ValueError(f"درجة {name} يجب أن تكون بين 0 و {scale}.")
        if not 0 < hours <= 30:
            raise ValueError("ساعات المادة يجب أن تكون أكبر من صفر ولا تتجاوز 30.")
        total_points += grade * hours
        total_hours += hours
        clean.append({"name": name, "grade": grade, "weight": hours})
    gpa = total_points / total_hours
    percent = gpa / scale * 100
    return {"gpa": round(gpa, 2), "scale": scale, "percent": round(percent, 1),
            "total_hours": total_hours, "courses": clean, "status": status(percent)}

@app.get("/")
def home():
    return render_template_string(PAGE)

@app.post("/api/calculate")
def api_calculate():
    data = request.get_json(silent=True) or {}
    try:
        return jsonify(calculate(int(data.get("scale")), data.get("courses")))
    except (ValueError, TypeError, KeyError) as exc:
        return jsonify(error=str(exc) or "تحقق من البيانات المدخلة."), 400

@app.post("/api/cumulative")
def api_cumulative():
    data = request.get_json(silent=True) or {}
    try:
        scale = int(data["scale"])
        old_gpa, old_hours = float(data["previous_gpa"]), float(data["previous_hours"])
        term_gpa, term_hours = float(data["semester_gpa"]), float(data["semester_hours"])
        if scale not in SCALES or not (0 <= old_gpa <= scale and 0 <= term_gpa <= scale):
            raise ValueError()
        if old_hours < 0 or term_hours <= 0:
            raise ValueError()
        total = old_hours + term_hours
        result = (old_gpa * old_hours + term_gpa * term_hours) / total
        return jsonify(gpa=round(result, 2), hours=total, percent=round(result / scale * 100, 1))
    except (ValueError, TypeError, KeyError):
        return jsonify(error="أدخل مقياسًا ومعدلات وساعات صحيحة."), 400

@app.post("/api/target")
def api_target():
    data = request.get_json(silent=True) or {}
    try:
        scale = int(data["scale"])
        current, done = float(data["current_gpa"]), float(data["completed_hours"])
        target, remaining = float(data["target_gpa"]), float(data["remaining_hours"])
        if scale not in SCALES or not (0 <= current <= scale and 0 <= target <= scale):
            raise ValueError()
        if done <= 0 or remaining <= 0:
            raise ValueError()
        required = (target * (done + remaining) - current * done) / remaining
        return jsonify(required=round(required, 2), possible=required <= scale, already=required <= 0)
    except (ValueError, TypeError, KeyError):
        return jsonify(error="تحقق من المعدلات والساعات المدخلة."), 400

PAGE = """
<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>حاسبة المعدل الأكاديمي</title>
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap" rel="stylesheet">
<style>
:root{--bg:#eef2ff;--card:#fff;--ink:#1e1b4b;--muted:#64748b;--accent:#6366f1}
*{box-sizing:border-box}body{margin:0;padding:28px 14px;background:linear-gradient(135deg,var(--bg),#fdf2f8,#ecfeff);font-family:Cairo,sans-serif;color:var(--ink)}
body.dark{--bg:#111827;--card:#1f2937;--ink:#f9fafb;--muted:#cbd5e1;background:#111827}
main{max-width:850px;margin:auto}header{text-align:center;margin-bottom:22px}h1{color:var(--accent)}
.card{background:var(--card);padding:22px;border-radius:20px;margin:16px 0;box-shadow:0 12px 35px #6366f122}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}input,button{font:inherit;padding:11px;border-radius:12px;border:1px solid #cbd5e1}
input{width:100%;background:var(--card);color:var(--ink)}button{cursor:pointer;background:var(--accent);color:white;border:0;margin:4px}
.course{display:grid;grid-template-columns:2fr 1fr 1fr auto;gap:8px;margin:8px 0}
.actions{display:flex;flex-wrap:wrap;gap:5px}.muted{color:var(--muted)}#result{font-size:20px;font-weight:bold}
@media(max-width:600px){.course{grid-template-columns:1fr 1fr}.course input:first-child{grid-column:span 2}.grid{grid-template-columns:1fr}}
</style></head><body><main>
<header><div style="font-size:42px">🎓</div><h1>حاسبة المعدل الأكاديمي</h1><p class="muted">احسب معدلك، تابع تقدمك، وخطط لهدفك الدراسي</p>
<button id="theme">🌙 الوضع الليلي</button></header>
<section class="card"><h2>المواد والدرجات</h2><div class="grid">
<button data-scale="4">من 4</button><button data-scale="5">من 5</button><button data-scale="100">من 100</button></div>
<div id="courses"></div><div class="actions"><button id="add">＋ إضافة مادة</button><button id="save">حفظ المواد</button><button id="load">استعادة المواد</button><button id="export">تصدير CSV</button></div>
<button id="calc">احسب المعدل</button><p id="error" style="color:#dc2626"></p><div id="result"></div></section>
<section class="card"><h2>حساب المعدل التراكمي</h2><div class="grid">
<input id="oldGpa" type="number" placeholder="المعدل السابق"><input id="oldHours" type="number" placeholder="الساعات السابقة">
<input id="termGpa" type="number" placeholder="معدل الفصل"><input id="termHours" type="number" placeholder="ساعات الفصل"></div>
<button id="cumulative">احسب التراكمي</button><p id="cumResult"></p></section>
<section class="card"><h2>مخطط الهدف الأكاديمي</h2><div class="grid">
<input id="current" type="number" placeholder="معدلك الحالي"><input id="done" type="number" placeholder="الساعات المنجزة">
<input id="target" type="number" placeholder="المعدل المستهدف"><input id="remaining" type="number" placeholder="الساعات المتبقية"></div>
<button id="goal">احسب المعدل المطلوب</button><p id="goalResult"></p></section>
<section class="card"><h2>سجل آخر 10 حسابات</h2><div id="history" class="muted"></div><button id="clear">مسح السجل</button></section>
</main><script>
let scale=5;const list=document.querySelector('#courses');
function addRow(n='',g='',w=''){if(list.children.length>=20)return;const d=document.createElement('div');d.className='course';
d.innerHTML='<input class="name" placeholder="اسم المادة"><input class="grade" type="number" placeholder="الدرجة" min="0"><input class="weight" type="number" placeholder="الساعات" min=".5"><button class="remove">×</button>';
d.querySelector('.name').value=n;d.querySelector('.grade').value=g;d.querySelector('.weight').value=w;
d.querySelector('.remove').onclick=()=>d.remove();list.append(d)}
function rows(){return [...list.children].map(x=>({name:x.querySelector('.name').value,grade:x.querySelector('.grade').value,weight:x.querySelector('.weight').value}))}
function history(){const h=JSON.parse(localStorage.getItem('gpa-history')||'[]');document.querySelector('#history').innerHTML=h.map(x=>x.date+' — '+x.gpa+'/'+x.scale).join('<br>')||'لا يوجد سجل بعد'}
async function post(url,data){const r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});const j=await r.json();if(!r.ok)throw Error(j.error);return j}
document.querySelectorAll('[data-scale]').forEach(b=>b.onclick=()=>{scale=+b.dataset.scale;document.querySelectorAll('.grade').forEach(x=>x.max=scale);document.querySelectorAll('[data-scale]').forEach(x=>x.style.opacity=x===b?'1':'.65')});
document.querySelector('#add').onclick=()=>addRow();
document.querySelector('#calc').onclick=async()=>{try{const r=await post('/api/calculate',{scale,courses:rows()});document.querySelector('#error').textContent='';
document.querySelector('#result').textContent='المعدل: '+r.gpa+'/'+scale+' — '+r.status.label+' — النسبة '+r.percent+'%';
const h=JSON.parse(localStorage.getItem('gpa-history')||'[]');h.unshift({gpa:r.gpa,scale,date:new Date().toLocaleString('ar-SA')});localStorage.setItem('gpa-history',JSON.stringify(h.slice(0,10)));history()
}catch(e){document.querySelector('#error').textContent=e.message}};
document.querySelector('#save').onclick=()=>{localStorage.setItem('gpa-courses',JSON.stringify({scale,courses:rows()}));alert('تم حفظ المواد على هذا الجهاز')};
document.querySelector('#load').onclick=()=>{const x=JSON.parse(localStorage.getItem('gpa-courses')||'null');if(!x)return alert('لا توجد بيانات محفوظة');scale=x.scale;list.innerHTML='';x.courses.forEach(c=>addRow(c.name,c.grade,c.weight))};
document.querySelector('#export').onclick=()=>{const csv=['اسم المادة,الدرجة,الساعات',...rows().map(x=>[x.name,x.grade,x.weight].map(v=>'"'+String(v).replaceAll('"','""')+'"').join(','))].join('\n');const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\ufeff'+csv],{type:'text/csv;charset=utf-8'}));a.download='gpa-courses.csv';a.click();URL.revokeObjectURL(a.href)};
document.querySelector('#theme').onclick=()=>{document.body.classList.toggle('dark');localStorage.setItem('gpa-theme',document.body.classList.contains('dark')?'dark':'light')};
document.querySelector('#cumulative').onclick=async()=>{try{const r=await post('/api/cumulative',{scale,previous_gpa:oldGpa.value,previous_hours:oldHours.value,semester_gpa:termGpa.value,semester_hours:termHours.value});cumResult.textContent='المعدل التراكمي: '+r.gpa+'/'+scale+' — مجموع الساعات: '+r.hours}catch(e){cumResult.textContent=e.message}};
document.querySelector('#goal').onclick=async()=>{try{const r=await post('/api/target',{scale,current_gpa:current.value,completed_hours:done.value,target_gpa:target.value,remaining_hours:remaining.value});goalResult.textContent=r.already?'وصلت إلى هدفك بالفعل':r.possible?'المعدل المطلوب: '+r.required+'/'+scale:'الهدف غير ممكن ضمن الساعات المتبقية'}catch(e){goalResult.textContent=e.message}};
document.querySelector('#clear').onclick=()=>{localStorage.removeItem('gpa-history');history()};
if(localStorage.getItem('gpa-theme')==='dark')document.body.classList.add('dark');addRow('البرمجة','','3');addRow('الرياضيات','','3');history();
</script></body></html>
"""

if __name__ == "__main__":
    app.run(debug=False)
