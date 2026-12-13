import gradio as gr, requests, base64, time

OWNER, REPO = "mm0523482-cmyk", "html-to-apk"

def upload_file(url, content_b64, message, headers):
    r_get = requests.get(url, headers=headers)
    data = {"message": message, "content": content_b64}
    if r_get.status_code == 200:
        data["sha"] = r_get.json()["sha"]
    return requests.put(url, json=data, headers=headers)

def build(tok, html, icon, name, pkg):
    if not tok or not html:
        return "⚠️ يرجى إدخال رمز GitHub Token ورفع ملف HTML أولاً!", None
    
    clean_tok = tok.strip()
    if not clean_tok.startswith(("ghp_", "github_pat_")):
        return "❌ صيغة الرمز غير صحيحة! يجب أن يبدأ الرمز بـ ghp_ (تأكد أنك نسخت الرمز وليس رابطاً أو نصاً آخر).", None

    h = {"Authorization": f"token {clean_tok}", "Accept": "application/vnd.github.v3+json"}
    s = chr(47)
    base_api = f"https:{s}{s}github.com{s}repos{s}{OWNER}{s}{REPO}"

    # 1. رفع ملف HTML باسم index.html
    html_b64 = base64.b64encode(open(html.name, "rb").read()).decode()
    r_html = upload_file(f"{base_api}{s}contents{s}index.html", html_b64, f"Update HTML for {name}", h)
    if r_html.status_code not in [200, 201]:
        return f"❌ فشل رفع ملف HTML (تأكد من صلاحية الرمز): كود الخطأ {r_html.status_code}", None

    # 2. رفع الأيقونة باسم icon.png إذا تم اختيارها
    if icon is not None:
        icon_b64 = base64.b64encode(open(icon.name, "rb").read()).decode()
        r_icon = upload_file(f"{base_api}{s}contents{s}icon.png", icon_b64, f"Update icon for {name}", h)
        if r_icon.status_code not in [200, 201]:
            return f"❌ فشل رفع الأيقونة: كود الخطأ {r_icon.status_code}", None

    # 3. تشغيل عملية البناء (Workflow)
    uw = f"{base_api}{s}actions{s}workflows"
    r_wf = requests.get(uw, headers=h)
    if r_wf.status_code != 200 or not r_wf.json().get("workflows"):
        return "❌ لم يتم العثور على ملف Workflow أو الرمز يفتقر لصلاحية workflow.", None
    
    wf_id = r_wf.json()["workflows"][0]["id"]
    r_disp = requests.post(f"{uw}{s}{wf_id}{s}dispatches", json={"ref": "main", "inputs": {"app_name": name, "package_id": pkg}}, headers=h)
    if r_disp.status_code != 204:
        return f"❌ فشل بدء البناء: كود الخطأ {r_disp.status_code}", None

    # 4. انتظار اكتمال البناء وجلب ملف APK
    time.sleep(12)
    ur = f"{base_api}{s}actions{s}runs"
    for _ in range(35):
        runs = requests.get(ur, headers=h).json().get("workflow_runs", [])
        if runs and runs[0]["status"] == "completed":
            if runs[0]["conclusion"] == "success":
                arts = requests.get(runs[0]["artifacts_url"], headers=h).json().get("artifacts", [])
                if arts:
                    out = f"{name.replace(' ', '_')}_APK.zip"
                    open(out, "wb").write(requests.get(arts[0]["archive_download_url"], headers=h).content)
                    return f"✅ تم بناء تطبيق ({name}) مع الأيقونة بنجاح! حمّل الملف المضغوط بالأسفل.", out
            return f"❌ فشل البناء في GitHub Actions. الحالة: {runs[0]['conclusion']}", None
        time.sleep(10)
    return "⏳ استغرق البناء وقتاً أطول من المعتاد، يمكنك تحميله من تبويب Actions في مستودعك.", None

gr.Interface(
    build,
    [
        gr.Textbox(label="GitHub Token (ghp_...)", type="password"),
        gr.File(label="ملف التطبيق (HTML)", file_types=[".html", ".htm"]),
        gr.File(label="أيقونة التطبيق (اختياري - PNG/JPG)", file_types=["image"]),
        gr.Textbox(label="اسم التطبيق (App Name)", value="My App"),
        gr.Textbox(label="معرف الحزمة (Package ID)", value="com.myapp.app")
    ],
    [
        gr.Textbox(label="حالة البناء"),
        gr.File(label="تحميل التطبيق (APK ZIP)")
    ],
    title="📱 محوّل HTML إلى APK الذكي (مع دعم الأيقونة)"
).launch(share=True)
