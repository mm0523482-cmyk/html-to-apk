import gradio as gr, time, requests
from github import Github

def build_apk(tok, html, icon, name, pkg):
    if not tok or not html:
        return "⚠️ يرجى إدخال الرمز ورفع ملف HTML أولاً!", None
    try:
        g = Github(tok.strip())
        repo = g.get_repo("mm0523482-cmyk/html-to-apk")
        html_bytes = open(html.name, "rb").read()
        try:
            old = repo.get_contents("index.html")
            repo.update_file("index.html", f"Update {name}", html_bytes, old.sha)
        except:
            repo.create_file("index.html", f"Create {name}", html_bytes)
        if icon is not None:
            icon_bytes = open(icon.name, "rb").read()
            try:
                old_i = repo.get_contents("icon.png")
                repo.update_file("icon.png", f"Icon {name}", icon_bytes, old_i.sha)
            except:
                repo.create_file("icon.png", f"Icon {name}", icon_bytes)
        wf = repo.get_workflows()[0]
        wf.create_dispatch("main", {"app_name": name, "package_id": pkg})
        time.sleep(12)
        for _ in range(35):
            run = wf.get_runs()[0]
            if run.status == "completed":
                if run.conclusion == "success":
                    art = run.get_artifacts()[0]
                    z = requests.get(art.archive_download_url, headers={"Authorization": f"token {tok.strip()}"}).content
                    out = f"{name.replace(' ', '_')}_APK.zip"
                    open(out, "wb").write(z)
                    return f"✅ تم بناء ({name}) بنجاح! حمّل الملف بالأسفل.", out
                return f"❌ فشل البناء: {run.conclusion}", None
            time.sleep(10)
        return "⏳ استغرق البناء وقتاً طويلاً، راجع تبويب Actions في مستودعك.", None
    except Exception as e:
        return f"❌ خطأ: {str(e)}", None

gr.Interface(
    build_apk,
    [
        gr.Textbox(label="GitHub Token (ghp_...)", type="password"),
        gr.File(label="ملف التطبيق (HTML)", file_types=[".html", ".htm"]),
        gr.File(label="أيقونة التطبيق (اختياري)", file_types=["image"]),
        gr.Textbox(label="اسم التطبيق", value="My App"),
        gr.Textbox(label="معرف الحزمة", value="com.cambalkon.surmetekcamv1")
    ],
    [gr.Textbox(label="حالة البناء"), gr.File(label="تحميل التطبيق (APK ZIP)")],
    title="📱 محوّل HTML إلى APK الذكي"
).launch(share=True)
