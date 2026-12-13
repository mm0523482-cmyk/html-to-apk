import gradio as gr, requests, base64, time

OWNER, REPO = "mm0523482-cmyk", "html-to-apk"

def build(tok, html, name, pkg):
    if not tok or not html:
        return "Missing token or HTML", None
    h = {"Authorization": f"token {tok.strip()}", "Accept": "application/vnd.github.v3+json"}
    b64 = base64.b64encode(open(html.name, "rb").read()).decode()
    s = chr(47)
    uf = f"https:{s}{s}github.com{s}repos{s}{OWNER}{s}{REPO}{s}contents{s}index.html"
    r1 = requests.get(uf, headers=h)
    if r1.status_code != 200:
        return f"Error: {r1.text}", None
    requests.put(uf, json={"message": name, "content": b64, "sha": r1.json()["sha"]}, headers=h)
    uw = f"https:{s}{s}github.com{s}repos{s}{OWNER}{s}{REPO}{s}actions{s}workflows"
    wf_id = requests.get(uw, headers=h).json()["workflows"][0]["id"]
    requests.post(f"{uw}{s}{wf_id}{s}dispatches", json={"ref": "main", "inputs": {"app_name": name, "package_id": pkg}}, headers=h)
    time.sleep(10)
    ur = f"https:{s}{s}github.com{s}repos{s}{OWNER}{s}{REPO}{s}actions{s}runs"
    for _ in range(30):
        runs = requests.get(ur, headers=h).json().get("workflow_runs", [])
        if runs and runs[0]["status"] == "completed":
            if runs[0]["conclusion"] == "success":
                arts = requests.get(runs[0]["artifacts_url"], headers=h).json()["artifacts"]
                out = f"{name.replace(' ', '_')}_APK.zip"
                open(out, "wb").write(requests.get(arts[0]["archive_download_url"], headers=h).content)
                return "Success! Download your APK ZIP below:", out
            return f"Failed: {runs[0]['conclusion']}", None
        time.sleep(10)
    return "Timeout", None

gr.Interface(
    build,
    [gr.Textbox(label="GitHub Token", type="password"), gr.File(label="index.html"), gr.Textbox(label="App Name", value="My App"), gr.Textbox(label="Package ID", value="com.myapp.app")],
    [gr.Textbox(label="Status"), gr.File(label="APK ZIP")],
    title="HTML to APK Builder"
).launch(share=True)
