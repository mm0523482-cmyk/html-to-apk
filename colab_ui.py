import gradio as gr, requests, base64, time

OWNER, REPO = "mm0523482-cmyk", "html-to-apk"

def force_upload(url, content_b64, message, headers):
    r_get = requests.get(url, headers=headers)
    if r_get.status_code == 200:
        sha = r_get.json().get("sha")
        requests.delete(url, json={"message": "clean old file", "sha": sha}, headers=headers)
        time.sleep(1)
    return requests.put(url, json={"message": message, "content": content_b64}, headers=headers)

def build(tok, html, icon, name, pkg):
    if not tok or not html:
        return "⚠️ يرجى إدخال رمز GitHub Token ورفع ملف HTML أولاً!", None
    
    clean_tok = tok.strip()
    h = {"Authorization": f"token {clean_tok}", "Accept": "application/vnd.github.v3+json"}
    s = chr(47)
    base_api = f"https:{s}{s}github.com{s}repos{s}{OWNER}{s}{REPO}"

    # 1. رفع ملف HTML
    html_b64 = base64.b64encode(open(html.name, "rb").read()).decode()
    r_html = force_upload(f"{base_api}{s}contents{s}index.html", html_b64, f"Upload HTML for {name}", h)
    if r_html.status_code not in [200, 201]:
        return f"❌ فشل رفع ملف HTML: {r_html.status_code} - {r_html.json().get('message', '')}", None

    # 2. رفع الأيقونة إذا وجدت
    if icon is not None:
        icon_b64 = base64.b64encode(open(icon.name, "rb").read()).decode()
        r_icon = force_upload(f"{base_api}{s}contents{s}icon.png", icon_b64, f"Upload icon for {name}", h)
        if r_icon.status_code not in [200, 201]:
            return f"❌ فشل رفع الأيقونة: {r_icon.status_code}", None

    # 3. تشغيل البناء
    uw = f"{base_api}{s}actions{s}workflows"
    r_wf = requests.get(uw, headers=h)
    workflows = r_wf.json().get("workflows", [])
    if not workflows:
        return "❌ لم يتم العثور على ملف Workflow.", None
    
    wf_id = workflows[0]["id"]
    r_disp = requests.post(f"{uw}{s}{wf_id}{s}dispatches", json={"ref": "main", "inputs": {"app_name": name, "package_id": pkg}}, headers=h)
    if r_disp.status_code != 204:
        return f"❌ فشل بدء البناء: {r_disp.status_code} - {r_disp.json().get('message', '')}", None

    # 4. انتظار النتيجة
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
                    return f"✅ تم بناء تطبيق ({name}) بنجاح! حمّل الملف المضغوط بالأسفل.", out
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
